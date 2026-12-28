/* SPDX-License-Identifier: GPL-3.0-only */
#include "groups.h"
#define GROUP_PAGE UINT32_C(0x80000000)
#include <stdlib.h>
#include <string.h>

enum {
    SETS = 256,
    WAYS = 4,
    HEADS = 16,
    ROWS = 1250028,
    GROUP = 148,
    PAGES = 8447,
    MAX_TOKENS = 64,
    PAGE = 4096,
    DEPTH = 8,
    BOUNDARY = 248044
};
/* The authenticated, canonical main.bq4 first tensor is offset by the
 * 16-byte package prefix relative to the authenticated GGUF. */
#define TABLE_AT UINT64_C(436604208)

struct fragment {
    uint32_t page, dst;
    uint16_t at, count;
};
struct engram {
    enum engram_format format;
    struct engram_groups *groups;
    size_t packet;
    void *ctx;
    int (*guard)(void *);
    int (*read_pages)(void *, const uint32_t *, size_t, void *);
    uint64_t tags[SETS * WAYS];
    uint8_t next[SETS];
    struct engram_stats stats;
    struct fragment jobs[2 * MAX_TOKENS * HEADS];
    unsigned char *pages, *cache;
};
struct engram *engram_create(enum engram_format format, void *ctx, int (*guard)(void *),
                             int (*read_pages)(void *, const uint32_t *, size_t, void *),
                             int cache) {
    if (!ctx || !guard || !read_pages || (format != ENGRAM_PUPS && format != ENGRAM_QWEN) ||
        guard(ctx))
        return NULL;
    struct engram *e = calloc(1, sizeof *e);
    if (!e)
        return NULL;
    e->format = format;
    e->packet = format == ENGRAM_PUPS ? 512 : 1408;
    e->ctx = ctx;
    e->guard = guard;
    e->read_pages = read_pages;
    e->pages = aligned_alloc(PAGE, DEPTH * PAGE);
    if (cache)
        e->cache = malloc(SETS * WAYS * (e->packet / 2));
    if (!e->pages || (cache && !e->cache)) {
        engram_destroy(e);
        return NULL;
    }
    return e;
}
void engram_destroy(struct engram *e) {
    if (e) {
        groups_destroy(e->groups);
        free(e->cache);
        free(e->pages);
        free(e);
    }
}
size_t engram_bytes(const struct engram *e) {
    return e ? sizeof *e + groups_bytes(e->groups) + DEPTH * PAGE +
                   (e->cache ? SETS * WAYS * (e->packet / 2) : 0)
             : 0;
}
int engram_attach_groups(struct engram *e, const void *index, size_t index_bytes, uint32_t count,
                         size_t bank_bytes, const unsigned char root[32], void *ctx,
                         int (*guard)(void *),
                         int (*read_pages)(void *, const uint32_t *, size_t, void *)) {
    if (!e || e->groups || e->stats.tokens || e->guard(e->ctx))
        return -1;
    e->groups = groups_create(e->format, index, index_bytes, count, bank_bytes, root, ctx, guard,
                              read_pages);
    return e->groups ? 0 : -1;
}
int engram_stats(const struct engram *e, struct engram_stats *dst) {
    if (!e || !dst)
        return -1;
    *dst = e->stats;
    return 0;
}
/* Current and previous determine eight head rows. Only the second eight
 * also depend on older. All IDs have 18 bits. Bit 54 marks a triple.
 * The tag, not the hash, must match. Zero is reserved for empty. */
static uint64_t tag(struct loyal_history h, uint32_t x, unsigned half) {
    uint64_t key = x | ((uint64_t)h.prev << 18);
    if (half)
        key |= ((uint64_t)h.older << 36) | (UINT64_C(1) << 54);
    return key + 1;
}
static unsigned bucket(uint64_t key) {
    return (unsigned)((key * UINT64_C(11400714819323198485)) >> 56);
}
static unsigned char *find(struct engram *e, uint64_t key) {
    if (!e->cache)
        return NULL;
    unsigned start = bucket(key) * WAYS;
    for (unsigned i = start; i < start + WAYS; ++i)
        if (e->tags[i] == key)
            return e->cache + i * (e->packet / 2);
    return NULL;
}
static void store(struct engram *e, uint64_t key, const unsigned char *data) {
    if (!e->cache || find(e, key))
        return;
    unsigned b = bucket(key), n = b * WAYS + e->next[b];
    memcpy(e->cache + n * (e->packet / 2), data, e->packet / 2);
    e->tags[n] = key;
    e->next[b] = (e->next[b] + 1) % WAYS;
}
static int cmp(const void *p, const void *q) {
    const struct fragment *a = p, *b = q;
    return (a->page > b->page) - (a->page < b->page);
}
static unsigned pups(struct fragment *j, uint32_t row, uint32_t off, unsigned char *dst) {
    const unsigned r = row % ROWS, local = r % GROUP, phase = r * 128 % 5;
    const unsigned page = row / ROWS * PAGES + r / GROUP;
    const unsigned at = ((r - local) * 128 % 5 + local * 128) / 5;
    j[0] = (struct fragment){page, off, at, (phase + 128 + 4) / 5};
    j[1] = (struct fragment){page, off + 28, PAGE - 2 * GROUP + 2 * local, 2};
    dst[off + 27] = (unsigned char)phase;
    return 2;
}
static unsigned qwen(struct fragment *j, uint32_t row, uint32_t off) {
    uint64_t start = TABLE_AT + (uint64_t)row * 88;
    unsigned page = (unsigned)(start / PAGE), at = start % PAGE;
    unsigned first = at + 88 <= PAGE ? 88 : PAGE - at;
    j[0] = (struct fragment){page, off, at, first};
    if (first == 88)
        return 1;
    j[1] = (struct fragment){page + 1, off + first, 0, 88 - first};
    return 2;
}
int engram_fetch(struct engram *e, struct loyal_history *history, const uint32_t *tokens,
                 size_t count, unsigned char *dst, size_t capacity) {
    if (!e || !history || !tokens || !dst || !count || count > MAX_TOKENS ||
        capacity < count * e->packet || e->guard(e->ctx) || groups_guard(e->groups))
        return -1;
    const size_t size = count * e->packet;
    memset(dst, 0, size);
    struct loyal_history h = *history;
    struct engram_stats delta = {0};
    uint64_t keys[2 * MAX_TOKENS];
    size_t n = 0;
    for (unsigned i = 0; i < count; ++i) {
        struct loyal_history before = h;
        uint32_t ids[16];
        if (loyal_ngram_ids(&h, tokens[i], ids))
            goto fail;
        for (unsigned half = 0; half < 2; ++half) {
            uint64_t key = tag(before, tokens[i], half);
            keys[2 * i + half] = key;
            const unsigned char *hit = find(e, key);
            unsigned base = (unsigned)(i * e->packet + half * (e->packet / 2));
            if (hit) {
                memcpy(dst + base, hit, e->packet / 2);
                if (half)
                    ++delta.triple_hits;
                else
                    ++delta.pair_hits;
                continue;
            }
            uint32_t page;
            uint16_t at;
            if (groups_lookup(e->groups, before, tokens[i], half, &page, &at)) {
                e->jobs[n++] =
                    (struct fragment){GROUP_PAGE | page, base, at, (uint16_t)(e->packet / 2)};
                ++delta.spans;
                continue;
            }
            for (unsigned k = 0; k < 8; ++k) {
                const uint32_t row = ids[8 * half + k];
                if (row >= 128u * ROWS)
                    goto fail;
                if (e->format == ENGRAM_PUPS)
                    n += pups(e->jobs + n, row, base + k * 32, dst);
                else {
                    unsigned parts = qwen(e->jobs + n, row, base + k * 88);
                    n += parts;
                    if (parts == 2)
                        ++delta.joins;
                }
                ++delta.spans;
            }
        }
    }
    qsort(e->jobs, n, sizeof *e->jobs, cmp);
    for (size_t pos = 0; pos < n;) {
        uint32_t pages[DEPTH];
        size_t first = pos, len = 0;
        uint32_t group = e->jobs[pos].page & GROUP_PAGE;
        while (pos < n && len < DEPTH && (e->jobs[pos].page & GROUP_PAGE) == group) {
            uint32_t page = pages[len++] = e->jobs[pos].page;
            do {
                ++pos;
            } while (pos < n && e->jobs[pos].page == page);
        }
        if (e->guard(e->ctx) || groups_guard(e->groups))
            goto fail;
        if (group) {
            uint32_t local[DEPTH];
            for (size_t j = 0; j < len; ++j)
                local[j] = pages[j] & ~GROUP_PAGE;
            if (groups_read(e->groups, local, len, e->pages))
                goto fail;
        } else if (e->read_pages(e->ctx, pages, len, e->pages))
            goto fail;
        ++delta.batches;
        delta.pages += len;
        unsigned lane = 0;
        for (size_t i = first; i < pos; ++i) {
            struct fragment j = e->jobs[i];
            if (pages[lane] != j.page)
                ++lane;
            memcpy(dst + j.dst, e->pages + lane * PAGE + j.at, j.count);
        }
    }
    if (e->guard(e->ctx) || groups_guard(e->groups))
        goto fail;
    for (size_t i = 0; i < count * 2; ++i)
        store(e, keys[i], dst + i * (e->packet / 2));
    *history = h;
    e->stats.tokens += count;
    e->stats.pair_hits += delta.pair_hits;
    e->stats.triple_hits += delta.triple_hits;
    e->stats.pages += delta.pages;
    e->stats.batches += delta.batches;
    e->stats.spans += delta.spans;
    e->stats.joins += delta.joins;
    return 0;
fail:
    memset(dst, 0, size);
    return -1;
}
