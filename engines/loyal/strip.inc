/* SPDX-License-Identifier: GPL-3.0-only
 * Include at the end of cache.c only with LOYAL_STRIP_EXPERIMENT.
 * No payload readback. The ordinary pair code verifies every group.
 */
#include "strip.h"

struct loyal_strip {
    struct loyal_cache *cache;
    uint32_t unique[256];
    uint16_t starts[257], positions[2048];
    uint64_t ticket;
    unsigned layer, rows, cursor, count;
    int pending, poisoned;
};

struct loyal_strip *loyal_strip_create(const struct loyal_mapping *parts, size_t count,
                                        void *host, size_t bytes, loyal_read_fn read_slot,
                                        loyal_many_fn many, void *ctx) {
    struct loyal_strip *s = calloc(1, sizeof(*s));
    if (!s) return NULL;
    s->cache = loyal_cache_create_spans(parts, count, host, bytes, read_slot, many, ctx);
    if (!s->cache || loyal_cache_write_only(s->cache, 128)) {
        loyal_cache_destroy(s->cache);
        free(s);
        return NULL;
    }
    return s;
}

int loyal_strip_begin(struct loyal_strip *s, unsigned layer, unsigned rows, const uint32_t *ids) {
    if (!s || s->pending || s->poisoned || s->count || layer != s->layer ||
        !ids || rows < 1 || rows > 256 || (layer && s->rows != rows)) return -1;
    for (unsigned r = 0; r < rows; ++r)
        if (!valid_route(ids + r * 8)) return -1;

    uint16_t used[256] = {0}, index[256], pos[256];
    for (unsigned j = 0; j < rows * 8; ++j) {
        unsigned e = ids[j];
        if (!used[e]++) s->unique[s->count++] = e;
    }
    if (rows > 2) {
        /* Process existing GPU slots, then host hits, then absent IDs.
         * This protects current readers before any replacement. */
        struct loyal_cache *c = s->cache;
        uint32_t ordered[256];
        unsigned count = 0;
        for (unsigned tier = 0; tier < 3; ++tier) {
            unsigned first = count;
            for (unsigned i = 0; i < s->count; ++i) {
                unsigned e = s->unique[i];
                struct pool *p = c->entries[layer * 256 + e].owner;
                unsigned rank = p == &c->gpu ? 0u : p ? 1u : 2u;
                if (tier != rank) continue;
                unsigned at = count++;
                while (at > first && used[ordered[at - 1]] < used[e]) {
                    ordered[at] = ordered[at - 1];
                    --at;
                }
                ordered[at] = e;
            }
        }
        memcpy(s->unique, ordered, count * sizeof(*ordered));
    }
    s->starts[0] = 0;
    for (unsigned i = 0; i < s->count; ++i) {
        unsigned e = s->unique[i];
        index[e] = i;
        pos[i] = s->starts[i];
        s->starts[i + 1] = pos[i] + used[e];
    }
    for (unsigned j = 0; j < rows * 8; ++j)
        s->positions[pos[index[ids[j]]]++] = j;
    s->rows = rows;
    s->cursor = 0;
    return 0;
}

int loyal_strip_next(struct loyal_strip *s, struct loyal_strip_work *out) {
    if (!s || !out || s->pending || s->poisoned || !s->count || s->ticket == UINT64_MAX)
        return -1;
    uint32_t missing[16];
    unsigned first = s->cursor, n = s->count - first;
    if (n > 16) n = 16;
    struct loyal_cache *c = s->cache;
    unsigned count = 0;
    for (unsigned i = 0; i < n; ++i) {
        unsigned key = s->layer * 256 + s->unique[first + i];
        if (!c->entries[key].owner) missing[count++] = key;
    }
    /* Full nonfinal strips represent 16 choices. Remaining logical rows
     * include every duplicate. The token-age clock advances by exactly
     * s->rows per layer, even for an all-duplicate tile. */
    unsigned last = first + n == s->count;
    unsigned charge = last ? s->rows - first / 8 : 2;
    struct loyal_strip_work w = {0};
    unsigned char admit[16] = {0};
    if (s->rows > 2) {
        size_t permanent = c->gpu_capacity - 16;
        size_t limit = c->traffic.routes < 40 * s->rows ?
            permanent * (s->layer + 1) / 40 : permanent;
        size_t active = permanent - c->gpu.available;
        for (unsigned i = 0; i < n; ++i) {
            if (s->starts[first + i + 1] - s->starts[first + i] < 2) continue;
            admit[i] = 1;
            if (active < limit) {
                ++active;
                admit[i] = 2;
            }
        }
    }
    if (verified_group(c, s->layer, s->unique + first, n, charge, missing,
                       count, w.gate_up, w.down, admit)) {
        s->poisoned = 1;
        return -1;
    }
    w.count = n;
    w.last = last;
    w.ticket = ++s->ticket;
    for (unsigned i = 0; i < n; ++i) w.id[i] = s->unique[first + i];
    unsigned start = s->starts[first];
    for (unsigned i = 0; i <= n; ++i) w.start[i] = s->starts[first + i] - start;
    memcpy(w.occurrence, s->positions + start, w.start[n] * sizeof(*s->positions));
    s->cursor += n;
    s->pending = 1;
    *out = w;
    return 0;
}

int loyal_strip_retire(struct loyal_strip *s, uint64_t ticket, enum loyal_strip_status result) {
    if (!s || !s->pending || ticket != s->ticket) return -1;
    if (result != LOYAL_STRIP_OK) s->poisoned = 1;
    if (result != LOYAL_STRIP_OK && result != LOYAL_STRIP_FAILED) return -1;
    s->pending = 0;
    if (s->poisoned) return -1;
    if (s->cursor == s->count) {
        s->count = 0;
        s->layer = (s->layer + 1) % 40;
    }
    return 0;
}

int loyal_strip_stats(const struct loyal_strip *s, struct loyal_transfers *out) {
    if (!s || !out || s->pending || s->poisoned || s->count) return -1;
    *out = s->cache->traffic;
    return 0;
}

int loyal_strip_destroy(struct loyal_strip *s) {
    if (s && s->pending) return -1;
    if (s) loyal_cache_destroy(s->cache);
    free(s);
    return 0;
}
