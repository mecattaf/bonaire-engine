/* SPDX-License-Identifier: GPL-3.0-only
 * Exercise the optional cache API at recorded capacities with identity
 * payloads only. The separate native fixture tests unmodified byte copies.
 */
#include "cache.h"
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define CHECK(x) do { if (!(x)) { fprintf(stderr, "line %d: %s\n", __LINE__, #x); exit(1); } } while (0)
static void *copy_tag(void *dst, const void *src, size_t n) {
    return memcpy(dst, src, n == LOYAL_SLOT_BYTES ? sizeof(uint32_t) : n);
}
#define memcpy copy_tag
#include "cache.c"
#undef memcpy

static uint64_t batches, verified;
static int one(void *ctx, uint32_t key, void *dst) {
    (void)ctx;
    ++key;
    memcpy(dst, &key, sizeof(key));
    return 0;
}
static int many(void *ctx, const uint32_t *ids, size_t n, void *dst) {
    ++batches;
    for (size_t j = 0; j < n; ++j)
        one(ctx, ids[j], (unsigned char *)dst + j * LOYAL_SLOT_BYTES);
    return 0;
}

static unsigned number(const char *v) {
    char *end;
    unsigned long n = strtoul(v, &end, 10);
    CHECK(*v && !*end && n <= 16384);
    return (unsigned)n;
}

int main(int argc, char **argv) {
    CHECK(argc == 6);
    unsigned width = number(argv[1]), slots = number(argv[2]), prompt = number(argv[3]);
    unsigned decode = number(argv[4]), ramp = number(argv[5]);
    CHECK(width >= 2 && width <= 32 && slots <= 1958 && slots >= 8 * (width + 1));
    CHECK(prompt && prompt + decode <= 16384 && ramp <= 1);
    struct loyal_mapping parts[8];
    unsigned count = 0;
    for (unsigned j = 0; j < slots; j += 256) {
        size_t n = slots - j > 256 ? 256 : slots - j;
        parts[count++] = (struct loyal_mapping){calloc(n, LOYAL_SLOT_BYTES), n};
    }
    void *host = calloc(3400, LOYAL_SLOT_BYTES);
    struct loyal_tile *tile = loyal_tile_create(parts, count, host, (size_t)3400 * LOYAL_SLOT_BYTES,
                                                one, many, NULL, width);
    CHECK(tile);
    for (unsigned pos = 0; pos < prompt + decode;) {
        unsigned n = pos < prompt ? prompt - pos : 1;
        if (n > width) n = width;
        if (pos == 0 && ramp && n > 8) n = 8;
        if (pos < 2051 && pos + n > 2051) n = 2051 - pos;
        unsigned char tokens[32][40][8];
        CHECK(fread(tokens, sizeof(tokens[0]), n, stdin) == n);
        for (unsigned layer = 0; layer < 40; ++layer) {
            uint32_t ids[256];
            struct loyal_offsets out[32];
            uint64_t ticket;
            for (unsigned j = 0; j < n * 8; ++j) ids[j] = tokens[j / 8][layer][j % 8];
            CHECK(!loyal_tile_stage(tile, layer, n, ids, out, &ticket));
            for (unsigned j = 0; j < n * 8; ++j) {
                uint32_t tag, off = out[j / 8].gate_up[j % 8][0], slot = off / LOYAL_SLOT_BYTES;
                CHECK(slot < slots && !(off % LOYAL_SLOT_BYTES));
                CHECK(out[j / 8].down[j % 8][0] == off + 567040);
                unsigned char *base = parts[slot / 256].base;
                memcpy(&tag, base + (slot % 256) * LOYAL_SLOT_BYTES, sizeof(tag));
                CHECK(tag == layer * 256 + ids[j] + 1);
                ++verified;
            }
            CHECK(!loyal_tile_retire(tile, ticket, LOYAL_TILE_SUCCESS));
        }
        pos += n;
        if (pos == prompt || pos == prompt + decode) {
            struct loyal_tile_stats s;
            CHECK(!loyal_tile_stats(tile, &s) && !s.pending && !s.poisoned);
            CHECK(s.permanent + s.transient == slots && s.transient == (pos == prompt ? width * 8 : 8));
            CHECK(s.traffic.routes == 40 * pos && verified == 320 * pos);
            printf("%" PRIu64 " %" PRIu64 " %" PRIu64 " %" PRIu64 " %" PRIu64 "\n",
                   s.traffic.file, s.traffic.gpu_reads, s.traffic.gpu_writes, batches, verified);
            if (pos == prompt) CHECK(!loyal_tile_begin_decode(tile));
        }
    }
    CHECK(getchar() == EOF && !ferror(stdin));
    CHECK(!loyal_tile_destroy(tile));
    for (unsigned i = 0; i < count; ++i) free(parts[i].base);
    free(host);
    return 0;
}
