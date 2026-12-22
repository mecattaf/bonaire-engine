/* SPDX-License-Identifier: GPL-3.0-only
 * Included only by the experimental cache.c build. The inner spans cache
 * remains private. Ordinary callers cannot expire this owner's offsets.
 */
#include "age_tile.h"

struct loyal_tile {
    struct loyal_cache *cache;
    unsigned char *scratch[256];
    size_t host_slots;
    uint64_t ticket;
    unsigned width, layer, rows;
    int pending, poisoned, completed, decode;
};

static void tile_quota(struct loyal_tile *t) {
    struct loyal_cache *c = t->cache;
    size_t permanent = c->gpu_capacity - 8;
    size_t target = (permanent + t->host_slots) * 3 / 4;
    c->limit = target > permanent ? target - permanent : 0;
    while (c->protected > c->limit) {
        struct entry *old = c->hot.oldest;
        detach(old);
        append(&c->host, old, old->data);
        --c->protected;
    }
}

struct loyal_tile *loyal_tile_create(const struct loyal_mapping *parts, size_t count,
                                     void *host, size_t host_bytes, loyal_read_fn read_slot,
                                     loyal_many_fn many, void *ctx, unsigned width) {
    if (width < 2 || width > 32 || !many) return NULL;
    struct loyal_tile *t = calloc(1, sizeof(*t));
    if (!t) return NULL;
    struct loyal_cache *c = loyal_cache_create_spans(parts, count, host, host_bytes,
                                                     read_slot, many, ctx);
    if (!c || c->gpu_capacity < 8 * (width + 1) || loyal_cache_age32(c)) {
        loyal_cache_destroy(c);
        free(t);
        return NULL;
    }
    t->cache = c;
    t->width = width;
    t->host_slots = c->host.available;
    /* The original eight transient slots are at the front. Hold a suffix
     * for the rest. Host mappings can be discontiguous at every split. */
    memcpy(t->scratch, c->transient, sizeof(c->transient));
    size_t extra = 8 * (width - 1);
    c->gpu_capacity -= extra;
    c->gpu.available -= extra;
    size_t at = 0;
    for (size_t j = 0; j < c->part_count; ++j) {
        unsigned char *base = c->parts[j].base;
        for (size_t i = 0; i < c->parts[j].slots; ++i, ++at)
            if (at >= c->gpu_capacity)
                t->scratch[8 + at - c->gpu_capacity] = base + i * LOYAL_SLOT_BYTES;
    }
    tile_quota(t);
    return t;
}

int loyal_tile_stage(struct loyal_tile *t, unsigned layer, unsigned rows,
                     const uint32_t *ids, struct loyal_offsets *out, uint64_t *ticket) {
    if (!t || !ids || !out || !ticket || t->pending || t->poisoned || t->ticket == UINT64_MAX ||
        layer != t->layer || !rows || rows > (t->decode ? 1u : t->width) ||
        (layer && rows != t->rows)) return -1;
    for (unsigned j = 0; j < rows; ++j)
        if (!valid_route(ids + j * 8)) return -1;
    struct loyal_cache *c = t->cache;
    unsigned char written[256] = {0};
    unsigned char *transient[256] = {0};
    unsigned used = 0;
    c->tile_written = written;
    for (unsigned row = 0; row < rows; ++row) {
        const uint32_t *pick = ids + row * 8;
        for (unsigned i = 0; i < 8; ++i) {
            uint32_t e = pick[i];
            if (!transient[e]) transient[e] = t->scratch[used++];
            c->transient[i] = transient[e];
        }
        /* Only replacement and verified reads. Discard these row offsets
         * immediately. Their public lifetime ends on the next route. */
        struct loyal_offsets unused;
        if (loyal_cache_route(c, layer, pick, unused.gate_up, unused.down)) {
            t->poisoned = 1;
            break;
        }
    }
    c->tile_written = NULL;
    memcpy(c->transient, t->scratch, sizeof(c->transient));
    if (t->poisoned) return -1;
    /* Resolve from final residency. A touched permanent entry cannot age
     * by 32*40 visits in this operation. An evicted host entry still has
     * its own staged scratch. Never inspect a write-combined payload. */
    struct loyal_offsets result[32];
    for (unsigned j = 0; j < rows * 8; ++j) {
        uint32_t id = ids[j];
        const struct entry *e = &c->entries[layer * 256 + id];
        const unsigned char *ptr = e->owner == &c->gpu ? e->data :
                                   written[id] ? transient[id] : NULL;
        uint32_t off = ptr ? gpu_offset(c, ptr) : UINT32_MAX;
        if (off == UINT32_MAX) {
            t->poisoned = 1;
            return -1;
        }
        planes(off, id, result[j / 8].gate_up[j % 8], result[j / 8].down[j % 8]);
    }
    memcpy(out, result, rows * sizeof(*out));
    t->pending = 1;
    t->rows = rows;
    *ticket = ++t->ticket;
    return 0;
}

int loyal_tile_retire(struct loyal_tile *t, uint64_t ticket, enum loyal_tile_wait wait) {
    if (!t || !t->pending || ticket != t->ticket) return -1;
    if (wait != LOYAL_TILE_SUCCESS) t->poisoned = 1;
    if (wait != LOYAL_TILE_SUCCESS && wait != LOYAL_TILE_FAILED) return -1;
    t->pending = 0;
    if (t->poisoned) return -1;
    if (++t->layer == 40) {
        t->layer = 0;
        t->completed = 1;
    }
    return 0;
}

int loyal_tile_begin_decode(struct loyal_tile *t) {
    if (!t || t->pending || t->poisoned || !t->completed || t->layer || t->decode) return -1;
    size_t extra = 8 * (t->width - 1);
    /* Preserve capacity - available, the cursor into the logical span. */
    t->cache->gpu_capacity += extra;
    t->cache->gpu.available += extra;
    tile_quota(t);
    t->decode = 1;
    return 0;
}

int loyal_tile_stats(const struct loyal_tile *t, struct loyal_tile_stats *out) {
    if (!t || !out) return -1;
    *out = (struct loyal_tile_stats){t->cache->traffic, (unsigned)t->cache->gpu_capacity - 8,
                                     t->decode ? 8u : 8 * t->width, t->pending, t->poisoned,
                                     t->decode};
    return 0;
}

int loyal_tile_destroy(struct loyal_tile *t) {
    if (t && t->pending) return -1;
    if (t) loyal_cache_destroy(t->cache);
    free(t);
    return 0;
}
