/* SPDX-License-Identifier: GPL-3.0-only */
#define _POSIX_C_SOURCE 200809L
#include "nfs.h"
#include <inttypes.h>
#include <stdlib.h>
#include <string.h>

/* Parse the kernel's mount ID, not a path prefix. In particular a bind mount
 * or symlink into the writable root must not pass as a model filesystem. */
struct mount {
    unsigned id, major, minor, rsize;
    char target[512], source[512];
    int ro, noatime, nfs3;
};

static int option(const char *options, const char *value) {
    size_t n = strlen(value);
    while (*options) {
        size_t len = strcspn(options, ", \n");
        if (len == n && !memcmp(options, value, len))
            return 1;
        if (options[len] != ',')
            break;
        options += len + 1;
    }
    return 0;
}

static int read_size(const char *p, unsigned *out) {
    const char *size = strstr(p, ",rsize=");
    char tail = 0;
    if (!size || strstr(size + 1, ",rsize=") || sscanf(size, ",rsize=%u%c", out, &tail) != 2 ||
        (tail != ',' && tail != '\n') || !*out || *out > 1048576)
        return -1;
    return 0;
}

static int read_info(FILE *info, unsigned id, enum loyal_nfs_profile profile, struct mount *file) {
    struct mount root = {0};
    char *line = NULL;
    size_t cap = 0;
    int result = -1;
    while (getline(&line, &cap, info) != -1) {
        struct mount m = {0};
        char vfs[256], fs[32], super[2048];
        const char *sep = strstr(line, " - ");
        if (!sep || sscanf(line, "%u %*u %u:%u %*s %511s %255s", &m.id, &m.major, &m.minor,
                           m.target, vfs) != 5)
            goto done;
        int is_root = !strcmp(m.target, "/");
        if (!is_root && m.id != id)
            continue;
        if (sscanf(sep + 3, "%31s %511s %2047s", fs, m.source, super) != 3 || strcmp(fs, "nfs") ||
            !option(super, "vers=3") || !option(super, "proto=tcp") || !option(super, "hard") ||
            option(super, "nosharecache") || read_size(super, &m.rsize))
            goto done;
        m.noatime = option(vfs, "noatime");
        /* Linux NFS sharecache strips SB_RDONLY. VFS ro is the actual
         * per-mount protection. Export policy must be checked on the NAS. */
        m.ro = option(vfs, "ro") && !option(vfs, "rw");
        m.nfs3 = 1;
        if (is_root) {
            if (root.id)
                goto done;
            root = m;
        }
        if (m.id == id) {
            if (file->id)
                goto done;
            *file = m;
        }
    }
    if (ferror(info) || !root.nfs3 || !file->nfs3)
        goto done;
    if (profile == LOYAL_NFS_ROOT) {
        if (root.id != file->id)
            goto done;
    } else {
        const char *a = strchr(file->source, ':');
        const char *b = strchr(root.source, ':');
        if (!file->ro || !file->noatime || root.id == file->id ||
            (root.major == file->major && root.minor == file->minor) || !a || !b ||
            a - file->source != b - root.source ||
            memcmp(file->source, root.source, (size_t)(a - file->source)) ||
            !strcmp(file->source, root.source))
            goto done;
    }
    result = 0;
done:
    free(line);
    return result;
}

int loyal_nfs_parse(FILE *info, FILE *stats, unsigned id, enum loyal_nfs_profile profile,
                    struct loyal_nfs_sample *sample) {
    struct mount file = {0};
    if (!info || !stats || !sample || !id ||
        (profile != LOYAL_NFS_ROOT && profile != LOYAL_NFS_MODEL) ||
        read_info(info, id, profile, &file))
        return -1;
    struct loyal_nfs_sample m = {.mount_id = id};
    int active = 0, matched = 0, options = 0, bytes = 0, reads = 0;
    char *line = NULL;
    size_t cap = 0;
    int result = -1;
    while (getline(&line, &cap, stats) != -1) {
        if (!strncmp(line, "device ", 7)) {
            char source[512], target[512], fs[32];
            active = sscanf(line, "device %511s mounted on %511s with fstype %31s", source, target,
                            fs) == 3 &&
                     !strcmp(fs, "nfs") && !strcmp(file.target, target) &&
                     !strcmp(file.source, source);
            if (active && ++matched != 1)
                goto done;
            continue;
        }
        if (!active)
            continue;
        const char *p = line + strspn(line, " \t");
        if (!strncmp(p, "opts:", 5)) {
            p += 5;
            p += strspn(p, " \t");
            if (++options != 1 || !option(p, "vers=3") || !option(p, "proto=tcp") ||
                !option(p, "hard"))
                goto done;
            if (read_size(p, &m.rsize) || m.rsize != file.rsize ||
                (profile == LOYAL_NFS_MODEL && m.rsize != 1048576))
                goto done;
        } else if (!strncmp(p, "bytes:", 6)) {
            if (++bytes != 1 ||
                sscanf(p, "bytes: %*s %*s %*s %*s %" SCNu64, &m.server_read_bytes) != 1)
                goto done;
        } else if (!strncmp(p, "READ:", 5)) {
            if (++reads != 1 || sscanf(p, "READ: %" SCNu64 " %*s %*s %*s %" SCNu64, &m.read_ops,
                                       &m.read_replies_bytes) != 2)
                goto done;
        }
    }
    if (!ferror(stats) && matched && options && bytes && reads) {
        *sample = m;
        result = 0;
    }
done:
    free(line);
    return result;
}

int loyal_nfs_sample_fd(int fd, enum loyal_nfs_profile profile, struct loyal_nfs_sample *sample) {
    if (fd < 0)
        return -1;
    char path[64], line[256];
    snprintf(path, sizeof(path), "/proc/self/fdinfo/%d", fd);
    FILE *fdinfo = fopen(path, "r");
    if (!fdinfo)
        return -1;
    unsigned id = 0;
    while (fgets(line, sizeof(line), fdinfo))
        if (sscanf(line, "mnt_id: %u", &id) == 1)
            break;
    fclose(fdinfo);
    FILE *info = fopen("/proc/self/mountinfo", "r");
    FILE *stats = fopen("/proc/self/mountstats", "r");
    int rc = loyal_nfs_parse(info, stats, id, profile, sample);
    if (info)
        fclose(info);
    if (stats)
        fclose(stats);
    return rc;
}

int loyal_nfs_delta(const struct loyal_nfs_sample *a, const struct loyal_nfs_sample *b,
                    struct loyal_nfs_sample *d) {
    if (!a || !b || !d || !a->mount_id || a->mount_id != b->mount_id || a->rsize != b->rsize ||
        b->server_read_bytes < a->server_read_bytes || b->read_ops < a->read_ops ||
        b->read_replies_bytes < a->read_replies_bytes)
        return -1;
    *d = (struct loyal_nfs_sample){
        b->mount_id, b->rsize, b->server_read_bytes - a->server_read_bytes,
        b->read_ops - a->read_ops, b->read_replies_bytes - a->read_replies_bytes};
    return 0;
}
