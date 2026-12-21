/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef BONAIRE_LOYAL_NFS_H
#define BONAIRE_LOYAL_NFS_H

#include <stdint.h>
#include <stdio.h>

enum loyal_nfs_profile { LOYAL_NFS_ROOT, LOYAL_NFS_MODEL };
struct loyal_nfs_sample {
    unsigned mount_id, rsize;
    uint64_t server_read_bytes, read_ops, read_replies_bytes;
};

/* Read-only Linux NFSv3 evidence for the mount of an already open file.
 * Counters are mount-wide, not per-process. Paths are not emitted. */
int loyal_nfs_sample_fd(int fd, enum loyal_nfs_profile profile, struct loyal_nfs_sample *sample);
int loyal_nfs_delta(const struct loyal_nfs_sample *before, const struct loyal_nfs_sample *after,
                    struct loyal_nfs_sample *delta);
int loyal_nfs_parse(FILE *info, FILE *stats, unsigned mount_id, enum loyal_nfs_profile profile,
                    struct loyal_nfs_sample *sample);
#endif
