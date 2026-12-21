/* SPDX-License-Identifier: GPL-3.0-only
 * Replay real token IDs with deterministic synthetic input rows. */
#define _POSIX_C_SOURCE 200809L
#include "input_rows.h"
#include <inttypes.h>
#include <stdio.h>

static struct loyal_input_rows cache;
static uint8_t hashes[248320][32];

int main(void) {
    FILE *f = tmpfile();
    uint32_t ids[16384];
    size_t n = fread(ids, sizeof(*ids), 16384, stdin);
    if (!f || !n || ferror(stdin)) return 1;
    int fd = fileno(f);
    for (size_t t = 0; t < n; ++t) {
        uint32_t id = ids[t];
        if (id >= 248320) return 2;
        uint8_t row[2080] = {0};
        memcpy(row, &id, sizeof(id));
        if (pwrite(fd, row, sizeof(row), (off_t)id * 2080) != sizeof(row)) return 3;
        bnr_sha256 hash;
        bnr_sha256_init(&hash);
        bnr_sha256_update(&hash, row, sizeof(row));
        bnr_sha256_final(&hash, hashes[id]);
    }
    for (size_t t = 0; t < n; ++t) {
        uint8_t row[2080];
        if (loyal_input_row(&cache, fd, &hashes[0][0], ids[t], row)) return 4;
        if (memcmp(row, &ids[t], sizeof(ids[t]))) return 5;
    }
    printf("%" PRIu64 "\n", cache.reads);
    return fclose(f) != 0;
}
