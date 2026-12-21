/* SPDX-License-Identifier: GPL-3.0-only */
#define _POSIX_C_SOURCE 200809L
#include "nfs.h"
#include <string.h>

#define CHECK(x)                                                                                   \
    do {                                                                                           \
        if (!(x)) {                                                                                \
            fprintf(stderr, "failed: %s\n", #x);                                                   \
            return 1;                                                                              \
        }                                                                                          \
    } while (0)
#define ROOT                                                                                       \
    "7 1 0:18 / / rw,noatime shared:2 - nfs nas:/root rw,vers=3,rsize=4096,hard,proto=tcp\n"
#define MODELDIR "17 7 0:19 / /mnt/pups ro,noatime - nfs nas:/pups "
#define MODEL MODELDIR "ro,vers=3,rsize=1048576,hard,proto=tcp\n"
#define COUNTERS "\tbytes:\t10 11 12 13 131072 15 16 17\n\t   READ: 32 32 0 42 133120 2 3 4 0\n"
#define ROOTSTATS                                                                                  \
    "device nas:/root mounted on / with fstype nfs statvers=1.1\n"                                 \
    "\topts:\trw,vers=3,rsize=4096,wsize=4096,hard,proto=tcp\n" COUNTERS
#define MODELSTATS                                                                                 \
    "device nas:/pups mounted on /mnt/pups with fstype nfs statvers=1.1\n"                         \
    "\topts:\tro,vers=3,rsize=1048576,wsize=4096,hard,proto=tcp\n"

static int parse(const char *info, const char *stats, unsigned id, enum loyal_nfs_profile profile,
                 struct loyal_nfs_sample *sample) {
    FILE *i = fmemopen((void *)info, strlen(info), "r");
    FILE *s = fmemopen((void *)stats, strlen(stats), "r");
    int rc = loyal_nfs_parse(i, s, id, profile, sample);
    if (i)
        fclose(i);
    if (s)
        fclose(s);
    return rc;
}

int main(void) {
    struct loyal_nfs_sample root = {0}, model = {0}, after, delta;
    const char *stats = ROOTSTATS MODELSTATS COUNTERS;
    CHECK(!parse(ROOT MODEL, stats, 7, LOYAL_NFS_ROOT, &root));
    CHECK(root.rsize == 4096 && root.server_read_bytes == 131072 && root.read_ops == 32);
    CHECK(!parse(ROOT MODEL, stats, 17, LOYAL_NFS_MODEL, &model));
    CHECK(model.rsize == 1048576 && model.read_replies_bytes == 133120);
    CHECK(parse(ROOT MODEL, stats, 7, LOYAL_NFS_MODEL, &delta));
    CHECK(parse(ROOT MODEL, stats, 17, LOYAL_NFS_ROOT, &delta));
    CHECK(parse(ROOT MODEL, stats, 18, LOYAL_NFS_MODEL, &delta));
    CHECK(parse(ROOT MODEL, MODELSTATS, 17, LOYAL_NFS_MODEL, &delta));
    CHECK(parse(ROOT MODEL, MODELSTATS COUNTERS MODELSTATS COUNTERS, 17, LOYAL_NFS_MODEL, &delta));
    CHECK(parse(ROOT MODEL,
                "device nas:/pups mounted on /mnt/pups with fstype nfs statvers=1.1\n"
                "opts: ro,vers=3,rsize=4096,hard,proto=tcp\n" COUNTERS,
                17, LOYAL_NFS_MODEL, &delta));
    CHECK(!parse(ROOT MODELDIR "rw,vers=3,rsize=1048576,hard,proto=tcp\n", stats, 17,
                 LOYAL_NFS_MODEL, &delta));
    CHECK(parse(
        ROOT
        "17 7 0:19 / /mnt/pups rw,noatime - nfs nas:/pups ro,vers=3,rsize=1048576,hard,proto=tcp\n",
        stats, 17, LOYAL_NFS_MODEL, &delta));
    CHECK(parse(ROOT MODELDIR "ro,vers=3,rsize=4096,hard,proto=tcp\n", stats, 17, LOYAL_NFS_MODEL,
                &delta));
    CHECK(parse(ROOT MODELDIR "ro,vers=3,rsize=1048576,soft,proto=tcp\n", stats, 17,
                LOYAL_NFS_MODEL, &delta));
    CHECK(parse(ROOT MODELDIR "ro,vers=3,rsize=1048576,hard,proto=tcp,nosharecache\n", stats, 17,
                LOYAL_NFS_MODEL, &delta));
    CHECK(parse(ROOT "17 7 0:18 /files /mnt/pups ro,noatime - nfs nas:/pups "
                     "ro,vers=3,rsize=1048576,hard,proto=tcp\n",
                stats, 17, LOYAL_NFS_MODEL, &delta));
    CHECK(parse(ROOT "17 7 0:19 / /mnt/pups ro,noatime - nfs other:/pups "
                     "ro,vers=3,rsize=1048576,hard,proto=tcp\n",
                stats, 17, LOYAL_NFS_MODEL, &delta));
    CHECK(loyal_nfs_delta(&root, &model, &delta));
    after = model;
    after.read_ops += 1;
    after.server_read_bytes += 1048576;
    after.read_replies_bytes += 1048704;
    CHECK(!loyal_nfs_delta(&model, &after, &delta));
    CHECK(delta.read_ops == 1 && delta.server_read_bytes == 1048576 &&
          delta.read_replies_bytes == 1048704);
    CHECK(loyal_nfs_delta(&after, &model, &delta));
    after.rsize = 4096;
    CHECK(loyal_nfs_delta(&model, &after, &delta));
    CHECK(loyal_nfs_sample_fd(-1, LOYAL_NFS_ROOT, &model));
    puts("NFS profiles and deltas passed");
    return 0;
}
