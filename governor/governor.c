/* SPDX-License-Identifier: GPL-3.0-only
 * Policy re-expressed from final PS4 handoff and report 10 section 10.
 * It never writes fan controls or invokes service-management operations.
 */
#define _POSIX_C_SOURCE 200809L
#include "governor.h"
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>

static bnr_governor_action action(unsigned level) {
    return (bnr_governor_action){level, level >= 1 ? 16 : 64, level == 2 ? 10 : 0, level < 3};
}
void bnr_governor_init(bnr_governor *g, double setpoint_c) {
    memset(g, 0, sizeof(*g));
    g->setpoint_c = setpoint_c;
    g->last_warm = g->last_hot = -1;
    g->missing_since[0] = g->missing_since[1] = -1;
}
bnr_governor_action bnr_governor_step(bnr_governor *g, const bnr_telemetry *t) {
    if (!isfinite(t->now) || (g->initialized && t->now < g->last_at) || !isfinite(g->setpoint_c) ||
        g->setpoint_c < 40 || g->setpoint_c > 85) {
        g->level = 4;
        return action(4);
    }
    if (!g->initialized) {
        g->started_at = t->now;
        g->initialized = true;
    }
    g->last_at = t->now;
    /* A guessed/stale operator target must never authorize GPU submissions.
     * The kernel exposes the firmware fan target in millidegrees at
     * ps4_fan/temp1_crit. We only read it, and require the recorded target.
     * A change needs a new attended qualification, so latch the refusal. */
    if (!t->fan_setpoint_valid || !isfinite(t->fan_setpoint_c) ||
        t->fan_setpoint_c < 20 || t->fan_setpoint_c > 85 ||
        fabs(t->fan_setpoint_c - g->setpoint_c) > 0.001) {
        g->level = 4;
        return action(4);
    }
    bool valid[2] = {t->ps4_valid && isfinite(t->ps4_c) && t->ps4_c >= -10 && t->ps4_c <= 125,
                     t->k10_valid && isfinite(t->k10_c) && t->k10_c >= -10 && t->k10_c <= 125};
    double temps[2] = {t->ps4_c + g->ps4_offset_c, t->k10_c + g->k10_offset_c};
    double hot = -INFINITY;
    bool lost = false;
    for (int i = 0; i < 2; ++i) {
        /* Calibration must not turn a valid raw reading into an absent or
         * implausible temperature while the other sensor authorizes work. */
        valid[i] = valid[i] && isfinite(temps[i]) && temps[i] >= -10 && temps[i] <= 125;
        if (valid[i]) {
            g->missing_since[i] = -1;
            if (temps[i] > hot)
                hot = temps[i];
        } else {
            if (g->missing_since[i] < 0)
                g->missing_since[i] = t->now;
            if (t->now - g->missing_since[i] >= 30)
                lost = true;
        }
    }
    if (t->gpu_reset)
        g->reset_latched = true;
    if (g->level == 4)
        return action(4);
    if (g->reset_latched || lost || hot >= g->setpoint_c + 5) {
        g->level = 3;
        return action(3);
    }
    /* Until both sensors have a first valid sample, no unattended work. */
    if (!valid[0] || !valid[1])
        return action(g->level < 3 ? 3 : g->level);
    if (g->level == 3) {
        if (hot >= g->setpoint_c - 8)
            return action(3);
        g->level = 0;
        g->last_hot = g->last_warm = -1;
    }
    bool rising = false;
    if (t->now - g->started_at >= 600) {
        double prior_time = -INFINITY, prior_temp = 0;
        for (unsigned i = 0; i < g->history_count; ++i) {
            if (g->history_at[i] <= t->now - 60 && g->history_at[i] > prior_time) {
                prior_time = g->history_at[i];
                prior_temp = g->history_c[i];
            }
        }
        rising = isfinite(prior_time) && (hot - prior_temp) * 60 / (t->now - prior_time) > 1;
    }
    unsigned n = g->history_next;
    g->history_at[n] = t->now;
    g->history_c[n] = hot;
    g->history_next = (n + 1) % 601;
    if (g->history_count < 601)
        ++g->history_count;
    if (hot >= g->setpoint_c + 2) {
        if (g->last_hot < 0)
            g->last_hot = t->now;
    } else
        g->last_hot = -1;
    if (hot >= g->setpoint_c - 3) {
        if (g->last_warm < 0)
            g->last_warm = t->now;
    } else
        g->last_warm = -1;
    if (g->last_hot >= 0 && t->now - g->last_hot >= 60)
        g->level = 2;
    else if ((g->last_warm >= 0 && t->now - g->last_warm >= 60) || rising)
        g->level = 1;
    else if (hot < g->setpoint_c - 3)
        g->level = 0;
    return action(g->level);
}
uint64_t bnr_monotonic_ns(void) {
    struct timespec ts;
    if (clock_gettime(CLOCK_MONOTONIC, &ts))
        return 0;
    return (uint64_t)ts.tv_sec * UINT64_C(1000000000) + ts.tv_nsec;
}
static int text_read(const char *path, char *out, size_t capacity) {
    FILE *f = fopen(path, "r");
    if (!f)
        return -1;
    int ok = fgets(out, (int)capacity, f) != NULL;
    fclose(f);
    if (!ok)
        return -1;
    out[strcspn(out, "\r\n")] = 0;
    return 0;
}
int bnr_boot_id(const char *proc_root, char *out, size_t capacity) {
    char path[1024];
    if (snprintf(path, sizeof(path), "%s/sys/kernel/random/boot_id", proc_root) >=
        (int)sizeof(path))
        return -1;
    return text_read(path, out, capacity);
}
static bool read_u64(const char *path, uint64_t *value) {
    char buf[256], *end;
    if (text_read(path, buf, sizeof(buf)))
        return false;
    errno = 0;
    unsigned long long v = strtoull(buf, &end, 10);
    if (errno || end == buf || *end || buf[0] == '-')
        return false;
    *value = v;
    return true;
}
int bnr_telemetry_read(const char *sys_root, const char *proc_root, bnr_telemetry *t) {
    memset(t, 0, sizeof(*t));
    t->now = (double)bnr_monotonic_ns() / 1e9;
    t->ps4_c = t->k10_c = t->fan_setpoint_c = NAN;
    char dirpath[1024], path[1200], name[128];
    int written = snprintf(dirpath, sizeof(dirpath), "%s/class/hwmon", sys_root);
    if (written < 0 || (size_t)written >= sizeof(dirpath))
        return -1;
    DIR *d = opendir(dirpath);
    if (d) {
        struct dirent *de;
        while ((de = readdir(d))) {
            if (de->d_name[0] == '.')
                continue;
            written = snprintf(path, sizeof(path), "%s/%s/name", dirpath, de->d_name);
            if (written < 0 || (size_t)written >= sizeof(path))
                continue;
            if (text_read(path, name, sizeof(name)))
                continue;
            bool ps4 = !strcmp(name, "ps4_fan");
            bool k10 = !strcmp(name, "k10temp");
            if (!ps4 && !k10)
                continue;
            written = snprintf(path, sizeof(path), "%s/%s/temp1_input", dirpath, de->d_name);
            if (written < 0 || (size_t)written >= sizeof(path))
                continue;
            uint64_t milli;
            if (!read_u64(path, &milli) || milli > 125000)
                continue;
            if (ps4) {
                t->ps4_c = milli / 1000.0;
                t->ps4_valid = true;
                written = snprintf(path, sizeof(path), "%s/%s/temp1_crit", dirpath, de->d_name);
                if (written >= 0 && (size_t)written < sizeof(path) &&
                    read_u64(path, &milli) && milli >= 20000 && milli <= 85000 &&
                    milli % 1000 == 0) {
                    t->fan_setpoint_c = milli / 1000.0;
                    t->fan_setpoint_valid = true;
                }
            } else {
                t->k10_c = milli / 1000.0;
                t->k10_valid = true;
            }
        }
        closedir(d);
    }
    snprintf(path, sizeof(path), "%s/meminfo", proc_root);
    FILE *f = fopen(path, "r");
    if (f) {
        char line[256];
        unsigned long long kb;
        while (fgets(line, sizeof(line), f))
            if (sscanf(line, "MemAvailable: %llu kB", &kb) == 1)
                t->mem_available = kb * 1024;
        fclose(f);
    }
    /* Resolve the render node via its DRM class entry; card0 is not assumed. */
    snprintf(path, sizeof(path), "%s/class/drm/renderD128/device/mem_info_gtt_used", sys_root);
    read_u64(path, &t->gtt_used);
    snprintf(path, sizeof(path), "%s/class/drm/renderD128/device/mem_info_vram_used", sys_root);
    read_u64(path, &t->vram_used);
    snprintf(path, sizeof(path), "%s/fs/cgroup/cgroup.stat", sys_root);
    f = fopen(path, "r");
    if (f) {
        char line[256];
        unsigned long long count;
        while (fgets(line, sizeof(line), f))
            if (sscanf(line, "nr_dying_descendants %llu", &count) == 1)
                t->dying_cgroups = count;
        fclose(f);
    }
    return t->ps4_valid && t->k10_valid && t->fan_setpoint_valid ? 0 : -1;
}
static int valid_boot(const char *s) {
    size_t n = strlen(s);
    if (!n || n >= BNR_GOV_BOOT_MAX)
        return 0;
    for (size_t i = 0; i < n; ++i)
        if (!((s[i] >= '0' && s[i] <= '9') || (s[i] >= 'a' && s[i] <= 'f') || s[i] == '-'))
            return 0;
    return 1;
}
int bnr_lease_write(const char *path, const bnr_lease *lease) {
    if (!valid_boot(lease->boot_id) || lease->level > 4)
        return -1;
    char tmp[1200];
    if (snprintf(tmp, sizeof(tmp), "%s.XXXXXX", path) >= (int)sizeof(tmp))
        return -1;
    int fd = mkstemp(tmp);
    if (fd < 0)
        return -1;
    FILE *f = fdopen(fd, "w");
    if (!f) {
        close(fd);
        unlink(tmp);
        return -1;
    }
    int failed =
        fprintf(f, "BNRLEASE1 %s %" PRIu64 " %u %u %u\n", lease->boot_id, lease->monotonic_ns,
                lease->level, lease->prefill_chunk_limit, lease->idle_gap_ms) < 0;
    if (fflush(f) || fsync(fd))
        failed = 1;
    if (fclose(f))
        failed = 1;
    if (failed || rename(tmp, path)) {
        unlink(tmp);
        return -1;
    }
    return 0;
}
int bnr_lease_read(const char *path, bnr_lease *lease) {
    int fd = open(path, O_RDONLY | O_CLOEXEC | O_NOFOLLOW);
    if (fd < 0)
        return -1;
    struct stat st;
    if (fstat(fd, &st) || !S_ISREG(st.st_mode) || st.st_size > 256) {
        close(fd);
        return -1;
    }
    FILE *f = fdopen(fd, "r");
    if (!f) {
        close(fd);
        return -1;
    }
    char line[257], extra;
    int got = fgets(line, sizeof(line), f) != NULL;
    int trailing = fgetc(f);
    fclose(f);
    if (!got || trailing != EOF)
        return -1;
    memset(lease, 0, sizeof(*lease));
    int n =
        sscanf(line, "BNRLEASE1 %63s %" SCNu64 " %u %u %u %c", lease->boot_id, &lease->monotonic_ns,
               &lease->level, &lease->prefill_chunk_limit, &lease->idle_gap_ms, &extra);
    return n == 5 && valid_boot(lease->boot_id) && lease->level <= 4 ? 0 : -1;
}
int bnr_lease_validate(const bnr_lease *lease, const char *boot_id, uint64_t now_ns,
                       uint64_t max_age_ns) {
    if (!valid_boot(boot_id) || strcmp(lease->boot_id, boot_id) || !max_age_ns ||
        !lease->monotonic_ns || lease->monotonic_ns > now_ns ||
        now_ns - lease->monotonic_ns > max_age_ns || lease->level >= 3 ||
        !lease->prefill_chunk_limit)
        return 40;
    return 0;
}
