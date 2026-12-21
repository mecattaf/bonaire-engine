/* SPDX-License-Identifier: GPL-3.0-only
 * Isolated metadata test. Preserve all allocation and offset arithmetic.
 * Store a four-byte identity tag in place of each 850,688-byte payload.
 */
#include <stdio.h>
#include <string.h>
#include <inttypes.h>
#include "cache.h"

static void *tag_copy(void *dst, const void *src, size_t n) {
    return memcpy(dst, src, n == LOYAL_SLOT_BYTES ? sizeof(uint32_t) : n);
}

#define memcpy tag_copy
#include "cache.c"
#undef memcpy

static int one(void *ctx, uint32_t key, void *dst) {
    (void)ctx;
    ++key;
    memcpy(dst, &key, sizeof(key));
    return 0;
}

static int many(void *ctx, const uint32_t *ids, size_t n, void *dst) {
    for (size_t i = 0; i < n; ++i)
        one(ctx, ids[i], (unsigned char *)dst + i * LOYAL_SLOT_BYTES);
    return 0;
}

int main(int argc, char **argv) {
    if (argc != 2) return 1;
    size_t slots = strtoul(argv[1], NULL, 10);
    if (slots != 3400 && slots != 3625) return 1;
    unsigned char *gpu = calloc(1958, LOYAL_SLOT_BYTES);
    unsigned char *host = calloc(slots, LOYAL_SLOT_BYTES);
    struct loyal_mapping part = {gpu, 1958};
    struct loyal_cache *c = loyal_cache_create_spans(&part, 1, host, slots * LOYAL_SLOT_BYTES,
                                                      one, many, NULL);
    if (!c || loyal_cache_age32(c)) return 2;
    uint32_t ids[8], gu[8][4], down[8][4];
    unsigned layer = 0;
    size_t n;
    while ((n = fread(ids, sizeof(*ids), 8, stdin))) {
        if (n != 8 || loyal_cache_route(c, layer, ids, gu, down)) return 3;
        for (unsigned j = 0; j < 8; ++j) {
            uint32_t key;
            if (gu[j][0] % LOYAL_SLOT_BYTES || gu[j][0] / LOYAL_SLOT_BYTES >= 1958 ||
                down[j][0] != gu[j][0] + 567040) return 4;
            memcpy(&key, gpu + gu[j][0], sizeof(key));
            if (key != layer * 256 + ids[j] + 1) return 5;
        }
        layer = (layer + 1) % 40;
    }
    if (!feof(stdin) || layer) return 6;
    const struct loyal_transfers *t = loyal_cache_transfers(c);
    printf("%" PRIu64 " %" PRIu64 " %" PRIu64 " %" PRIu64 " %" PRIu64 " %" PRIu64 "\n",
           t->routes, t->file, t->gpu_hit, t->host_hit, t->gpu_reads, t->gpu_writes);
    loyal_cache_destroy(c);
    free(host);
    free(gpu);
    return 0;
}
