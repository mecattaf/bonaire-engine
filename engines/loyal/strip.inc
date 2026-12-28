/* SPDX-License-Identifier: GPL-3.0-only
 * Include at the end of cache.c only with LOYAL_STRIP_EXPERIMENT.
 * No payload readback. The ordinary pair code verifies every group.
 */
#include "strip.h"

struct strip_tail {
    uint32_t score[256];
    size_t spare;
    unsigned char admission[256];
    struct entry *order[];
};

struct loyal_strip {
    struct strip_tail *tail;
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

int loyal_strip_enable_tail(struct loyal_strip *s) {
    if (!s || s->tail || s->ticket || s->count || s->poisoned) return -1;
    struct loyal_cache *c = s->cache;
    size_t n = c->host.available;
    if (n > 40 * 256) n = 40 * 256;
    s->tail = malloc(sizeof(*s->tail) + n * sizeof(s->tail->order[0]));
    if (!s->tail) return -1;
    s->tail->spare = c->host.available - c->limit;
    return 0;
}

/* Rank is zero-based. Count every use and give the final 32 known rows
 * increasing weight. The last occurrence breaks score ties. A single ID
 * can occur at most once in each row, so 32-bit scores suffice. */
static void strip_score(struct strip_tail *t, unsigned rows,
                        const uint32_t *ids) {
    memset(t->score, 0, sizeof(t->score));
    uint16_t last[256] = {0};
    for (unsigned j = 0; j < rows * 8; ++j) {
        unsigned age = rows - 1 - j / 8;
        unsigned bonus = age < 32 ? 32 - age : 0;
        t->score[ids[j]] += (8 - j % 8) * (2 + bonus);
        last[ids[j]] = j / 8 + 1;
    }
    for (unsigned i = 0; i < 256; ++i) t->score[i] = t->score[i] * 257 + last[i];

}

/* Never modify payloads or mapped-slot addresses. A low-scoring host-only
 * record outside this layer's quota becomes the next replacement candidate. */
static void strip_keep(struct loyal_strip *s, unsigned first, unsigned n) {
    struct loyal_cache *c = s->cache;
    for (unsigned i = 0; i < n; ++i) {
        unsigned id = s->unique[first + i];
        struct entry *e = &c->entries[s->layer * 256 + id];
        if (!e->owner || e->owner == &c->gpu) continue;
        /* Host entries have no GPU age until promoted. */
        e->used = s->tail->score[id];
        struct pool *p = &c->host;
        if (e->owner != p) continue;
        if (s->tail->admission[id] == 3) continue;
        detach(e);
        e->owner = p;
        e->prev = NULL;
        e->next = p->oldest;
        if (e->next) e->next->prev = e;
        else p->newest = e;
        p->oldest = e;
    }
}

static int strip_compare(const void *p, const void *q) {
    const struct entry *a = *(struct entry *const *)p;
    const struct entry *b = *(struct entry *const *)q;
    if (a->used != b->used) return a->used < b->used ? -1 : 1;
    /* Both point into the same flat cache entries array. */
    return (a > b) - (a < b);
}

/* Once the final GPU ticket retires, all layers share one generation
 * frontier. Restore the ordinary host queues with the best entries newest. */
static void strip_finish(struct loyal_strip *s) {
    struct loyal_cache *c = s->cache;
    struct entry **order = s->tail->order;
    size_t count = 0;
    for (unsigned i = 0; i < 40 * 256; ++i) {
        struct entry *e = &c->entries[i];
        if (e->owner == &c->gpu) e->used = c->traffic.routes;
        if (e->owner == &c->host || e->owner == &c->hot) {
            order[count++] = e;
            detach(e);
        }
    }
    c->protected = 0;
    qsort(order, count, sizeof(*order), strip_compare);
    for (size_t i = 0; i < count; ++i) {
        struct entry *e = order[i];
        e->used = 0;
        if (count - i <= c->limit) protect(c, e, e->data);
        else append(&c->host, e, e->data);
    }
    free(s->tail);
    s->tail = NULL;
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
    if (s->tail && rows <= 2) {
        free(s->tail);
        s->tail = NULL;
    }
    if (s->tail) strip_score(s->tail, rows, ids);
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
                while (at > first && (s->tail ?
                         s->tail->score[ordered[at - 1]] < s->tail->score[e] :
                         used[ordered[at - 1]] < used[e])) {
                    ordered[at] = ordered[at - 1];
                    --at;
                }
                ordered[at] = e;
            }
        }
        if (s->tail) {
            /* The cold tile never revisits a layer. Assign its quotas by score,
             * then issue every expert in increasing bank-offset order. */
            size_t permanent = c->gpu_capacity - 16;
            size_t active = permanent - c->gpu.available;
            size_t hot = c->protected;
            size_t cold = s->tail->spare * (layer + 1) / 40 - s->tail->spare * layer / 40;
            for (unsigned i = 0; i < count; ++i) {
                unsigned char priority = 0;
                if (active < permanent * (layer + 1) / 40) {
                    ++active;
                    priority = 2;
                } else if (hot < c->limit * (layer + 1) / 40) {
                    ++hot;
                    priority = 1;
                } else if (cold) {
                    --cold;
                    priority = 3;
                }
                s->tail->admission[ordered[i]] = priority;
            }
            unsigned at = 0;
            for (unsigned id = 0; id < 256; ++id)
                if (used[id]) s->unique[at++] = id;
        } else {
            memcpy(s->unique, ordered, count * sizeof(*ordered));
        }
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
    if (s->tail) {
        for (unsigned i = 0; i < n; ++i) {
            unsigned char priority = s->tail->admission[s->unique[first + i]];
            if (priority != 3) admit[i] = priority;
        }
    } else if (s->rows > 2) {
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
    if (s->tail) strip_keep(s, first, n);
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
        if (s->tail && s->layer == 39) strip_finish(s);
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
    if (s) {
        free(s->tail);
        loyal_cache_destroy(s->cache);
    }
    free(s);
    return 0;
}
