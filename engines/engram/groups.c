/* SPDX-License-Identifier: GPL-3.0-only */
#include "groups.h"
#include "hash.h"
#include <stdlib.h>
#include <string.h>

enum { PAGE = 4096, MAX_KEYS = 1048576, VOCAB = 248320, RESET = 248044 };
struct engram_groups {
    void *ctx;
    int (*guard)(void *);
    int (*read_pages)(void *, const uint32_t *, size_t, void *);
    uint32_t count, pages, width, stride;
    unsigned char index[];
};

/* Original Pups engram.bin and canonical Qwen main.bq4, respectively.
 * Including that identifier prevents accidentally using one model's root
 * with the other model. Trust still requires an external root pin. */
static const unsigned char pins[2][32] = {
    {0x26, 0x53, 0x6e, 0x3c, 0xbf, 0x20, 0xa7, 0x09, 0x59, 0x7c, 0x90,
     0x1d, 0x88, 0xdf, 0xd0, 0x9e, 0xda, 0x4f, 0xa8, 0x45, 0x24, 0x70,
     0x6e, 0x65, 0x23, 0x26, 0x9c, 0x45, 0x9b, 0x87, 0x43, 0x88},
    {0xac, 0x91, 0x30, 0xca, 0x2e, 0x79, 0x04, 0xb6, 0xaa, 0x3d, 0x09,
     0x37, 0x77, 0xe0, 0x73, 0xcf, 0xcf, 0x70, 0x94, 0x3c, 0x60, 0x15,
     0x44, 0xe4, 0xa0, 0x48, 0xfe, 0xaa, 0x66, 0x4d, 0x80, 0x6e}};

static uint64_t key_at(const struct engram_groups *g, uint32_t i) {
    const unsigned char *p = g->index + 8 * i;
    uint64_t v = 0;
    for (unsigned j = 0; j < 8; ++j)
        v |= (uint64_t)p[j] << (8 * j);
    return v;
}

struct engram_groups *groups_create(enum engram_format format, const void *index,
                                    size_t index_bytes, uint32_t count, size_t bank_bytes,
                                    const unsigned char root[32], void *ctx, int (*guard)(void *),
                                    int (*read_pages)(void *, const uint32_t *, size_t, void *)) {
    if ((format != ENGRAM_PUPS && format != ENGRAM_QWEN) || !index || !count || count > MAX_KEYS ||
        !ctx || !guard || !read_pages || !root || guard(ctx))
        return NULL;
    unsigned stride = format == ENGRAM_PUPS ? 256 : 704;
    unsigned width = PAGE / stride, pages = (count + width - 1) / width;
    if (bank_bytes != pages * PAGE || index_bytes != count * 8 + pages * 32)
        return NULL;
    struct engram_groups *g = malloc(sizeof *g + index_bytes);
    if (!g)
        return NULL;
    *g = (struct engram_groups){ctx, guard, read_pages, count, pages, width, stride};
    memcpy(g->index, index, index_bytes);
    unsigned char actual[32];
    bnr_sha256 hash;
    bnr_sha256_init(&hash);
    bnr_sha256_update(&hash, pins[format], 32);
    bnr_sha256_update(&hash, g->index, index_bytes);
    bnr_sha256_final(&hash, actual);
    if (memcmp(root, actual, 32))
        goto fail;
    for (unsigned i = 0; i < count; ++i) {
        uint64_t k = key_at(g, i);
        unsigned y = (k >> 18) & 262143, z = k & 262143;
        if ((k >> 36) >= VOCAB || y >= VOCAB || z > VOCAB || (y == RESET && z && z != RESET + 1) ||
            (i && k <= key_at(g, i - 1)))
            goto fail;
    }
    if (!guard(ctx))
        return g;
fail:
    free(g);
    return NULL;
}
void groups_destroy(struct engram_groups *g) {
    free(g);
}
size_t groups_bytes(const struct engram_groups *g) {
    return g ? sizeof *g + g->count * 8 + g->pages * 32 : 0;
}
int groups_guard(const struct engram_groups *g) {
    return g && g->guard(g->ctx);
}

int groups_lookup(const struct engram_groups *g, struct loyal_history h, uint32_t tok,
                  unsigned half, uint32_t *page, uint16_t *offset) {
    if (!g)
        return 0;
    uint64_t key = ((uint64_t)tok << 36) | ((uint64_t)h.prev << 18) | (half ? h.older + 1u : 0);
    uint32_t lo = 0, hi = g->count;
    while (lo < hi) {
        uint32_t m = lo + (hi - lo) / 2;
        uint64_t k = key_at(g, m);
        if (key == k) {
            *page = m / g->width;
            *offset = (uint16_t)((m % g->width) * g->stride);
            return 1;
        }
        if (k < key)
            lo = m + 1;
        else
            hi = m;
    }
    return 0;
}

int groups_read(const struct engram_groups *g, const uint32_t *pages, size_t n, void *dst) {
    if (!g || !dst || !pages || !n || n > 8 || groups_guard(g))
        return -1;
    for (size_t i = 0; i < n; ++i)
        if (pages[i] >= g->pages || (i && pages[i] <= pages[i - 1]))
            return -1;
    if (g->read_pages(g->ctx, pages, n, dst) || groups_guard(g))
        return -1;
    for (size_t i = 0; i < n; ++i) {
        unsigned char actual[32];
        bnr_sha256 hash;
        bnr_sha256_init(&hash);
        bnr_sha256_update(&hash, (const unsigned char *)dst + i * PAGE, PAGE);
        bnr_sha256_final(&hash, actual);
        if (memcmp(actual, g->index + g->count * 8 + pages[i] * 32, 32))
            return -1;
    }
    return 0;
}
