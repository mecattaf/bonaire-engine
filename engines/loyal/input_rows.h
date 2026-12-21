/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef BONAIRE_LOYAL_INPUT_ROWS_H
#define BONAIRE_LOYAL_INPUT_ROWS_H
#include "hash.h"
#include <stdint.h>
#include <string.h>
#include <unistd.h>

/* Zero-initialize per handle. The owner pins an authenticated digest
 * table before the first call. Hash hits too. Never publish a partial row. */
struct loyal_input_rows {
    uint32_t tag[384];
    uint8_t rows[384][2080];
    uint64_t reads;
};
static inline int loyal_input_row(struct loyal_input_rows *cache, int fd, const uint8_t *hashes,
                                  uint32_t id, uint8_t out[2080]) {
    if (!cache || !hashes || !out || id >= 248320) return -1;
    unsigned slot = id % 384;
    uint8_t *p = cache->rows[slot];
    if (cache->tag[slot] != id + 1) {
        cache->tag[slot] = 0;
        ++cache->reads;
        if (pread(fd, p, 2080, (off_t)id * 2080) != 2080) return -1;
    }
    bnr_sha256 hash;
    uint8_t digest[32];
    bnr_sha256_init(&hash);
    bnr_sha256_update(&hash, p, 2080);
    bnr_sha256_final(&hash, digest);
    if (memcmp(hashes + id * 32, digest, 32)) {
        cache->tag[slot] = 0;
        return -1;
    }
    cache->tag[slot] = id + 1;
    memcpy(out, p, 2080);
    return 0;
}
#endif
