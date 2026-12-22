/* SPDX-License-Identifier: GPL-3.0-only
 * CPU-only synthetic slots. No device, shader, fence or file operations.
 */
#include "age_tile.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define CHECK(x) do { if (!(x)) { fprintf(stderr, "line %d: %s\n", __LINE__, #x); exit(1); } } while (0)
static struct loyal_mapping parts[3] = {{NULL, 5}, {NULL, 17}, {NULL, 18}};
static unsigned char *host, *expected;
static unsigned calls, fail_at;

static void fill(uint32_t key, void *dst) {
    memset(dst, (key * 173 + key / 256) & 255, LOYAL_SLOT_BYTES);
    memcpy(dst, &key, sizeof(key));
}

static int single(void *ctx, uint32_t key, void *dst) {
    (void)ctx; (void)key; (void)dst;
    CHECK(0);
    return -1;
}

static int many(void *ctx, const uint32_t *ids, size_t count, void *dst) {
    (void)ctx;
    CHECK(count && count <= 8);
    if (++calls == fail_at) {
        memset(dst, 0xee, 4096);
        return -1;
    }
    for (size_t j = 0; j < count; ++j)
        fill(ids[j], (unsigned char *)dst + j * LOYAL_SLOT_BYTES);
    return 0;
}

static struct loyal_tile *make(unsigned width) {
    return loyal_tile_create(parts, 3, host, 24 * LOYAL_SLOT_BYTES, single, many, NULL, width);
}

static unsigned char *resolve(unsigned offset) {
    CHECK(offset % LOYAL_SLOT_BYTES == 0);
    unsigned slot = offset / LOYAL_SLOT_BYTES;
    for (int j = 0; j < 3; ++j) {
        if (slot < parts[j].slots)
            return (unsigned char *)parts[j].base + slot * LOYAL_SLOT_BYTES;
        slot -= parts[j].slots;
    }
    CHECK(0);
    return NULL;
}

static void transition(void) {
    struct loyal_tile *t = make(4);
    struct loyal_tile_stats stats;
    struct loyal_offsets out[4];
    uint32_t ids[32];
    uint64_t ticket;
    CHECK(t && loyal_tile_begin_decode(t));
    for (unsigned decode = 0; decode < 2; ++decode) {
        unsigned rows = decode ? 1 : 4;
        if (decode) {
            CHECK(!loyal_tile_begin_decode(t) && loyal_tile_begin_decode(t));
            CHECK(loyal_tile_stage(t, 0, 2, ids, out, &ticket));
        }
        CHECK(!loyal_tile_stats(t, &stats) && stats.decode == (int)decode);
        CHECK(stats.transient == rows * 8 && stats.permanent + stats.transient == 40);
        for (unsigned layer = 0; layer < 40; ++layer) {
            for (unsigned i = 0; i < 32; ++i) ids[i] = layer < 2 ? i % 8 : i;
            if (layer && !decode) CHECK(loyal_tile_stage(t, layer, 3, ids, out, &ticket));
            CHECK(!loyal_tile_stage(t, layer, rows, ids, out, &ticket));
            CHECK(loyal_tile_retire(t, ticket - 1, LOYAL_TILE_SUCCESS));
            CHECK(loyal_tile_stage(t, layer, rows, ids, out, &ticket));
            CHECK(loyal_tile_begin_decode(t) && loyal_tile_destroy(t));
            for (unsigned i = 0; i < rows * 8; ++i) {
                unsigned off = out[i / 8].gate_up[i % 8][0];
                CHECK(out[i / 8].down[i % 8][0] == off + 567040);
                fill(layer * 256 + ids[i], expected);
                CHECK(!memcmp(resolve(off), expected, LOYAL_SLOT_BYTES));
                /* On the first decode pass, layer one becomes resident
                 * in the newly released suffix, across a physical split. */
                if (decode && layer == 1) CHECK(off / LOYAL_SLOT_BYTES == 16 + i);
            }
            if (!decode && layer == 1) {
                CHECK(!loyal_tile_stats(t, &stats) && stats.pending);
                CHECK(stats.traffic.file == 16 && stats.traffic.gpu_writes == 24);
            }
            CHECK(!loyal_tile_retire(t, ticket, LOYAL_TILE_SUCCESS));
            CHECK(loyal_tile_retire(t, ticket, LOYAL_TILE_SUCCESS));
            if (!decode && layer < 39) CHECK(loyal_tile_begin_decode(t));
        }
    }
    CHECK(!loyal_tile_destroy(t));
}

static void failures(void) {
    CHECK(!make(1) && !make(5) && !make(33));
    CHECK(!loyal_tile_create(parts, 3, host, 24 * LOYAL_SLOT_BYTES, single, NULL, NULL, 4));
    struct loyal_tile *t = make(4);
    struct loyal_tile_stats stats;
    uint32_t ids[32];
    for (unsigned j = 0; j < 32; ++j) ids[j] = j;
    struct loyal_offsets out[4] = {0};
    uint64_t ticket = 0;
    ids[31] = 30;
    CHECK(t && loyal_tile_stage(t, 0, 4, ids, out, &ticket));
    CHECK(!loyal_tile_stats(t, &stats) && !stats.traffic.routes);
    ids[31] = 31;
    fail_at = calls + 2;
    CHECK(loyal_tile_stage(t, 0, 4, ids, out, &ticket));
    CHECK(!ticket && !out[0].gate_up[0][2]);
    CHECK(!loyal_tile_stats(t, &stats) && stats.poisoned && !stats.pending);
    CHECK(loyal_tile_stage(t, 0, 4, ids, out, &ticket));
    CHECK(!loyal_tile_destroy(t));
    fail_at = 0;
    for (int held = 0; held <= 1; ++held) {
        t = make(4);
        CHECK(t && !loyal_tile_stage(t, 0, 4, ids, out, &ticket));
        if (held) {
            CHECK(loyal_tile_retire(t, ticket, LOYAL_TILE_RETAINED));
            CHECK(!loyal_tile_stats(t, &stats) && stats.poisoned && stats.pending);
            CHECK(loyal_tile_destroy(t));
        }
        CHECK(loyal_tile_retire(t, ticket, held ? LOYAL_TILE_SUCCESS : LOYAL_TILE_FAILED));
        CHECK(!loyal_tile_stats(t, &stats) && stats.poisoned && !stats.pending);
        CHECK(loyal_tile_begin_decode(t) && loyal_tile_stage(t, 1, 4, ids, out, &ticket));
        CHECK(!loyal_tile_destroy(t));
    }
}

int main(void) {
    for (int j = 0; j < 3; ++j) {
        parts[j].base = malloc(parts[j].slots * LOYAL_SLOT_BYTES);
        CHECK(parts[j].base);
    }
    host = malloc(24 * LOYAL_SLOT_BYTES);
    expected = malloc(LOYAL_SLOT_BYTES);
    CHECK(host && expected);
    transition();
    failures();
    free(expected);
    free(host);
    for (int j = 0; j < 3; ++j) free(parts[j].base);
    puts("full-payload slot and retirement checks passed");
    return 0;
}
