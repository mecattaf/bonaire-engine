#include "cache.h"
#include "readers.h"

#include <stdlib.h>
#include <string.h>

struct entry {
    struct entry *prev, *next;
    unsigned char *data;
    struct pool *owner;
};

struct pool {
    struct entry *oldest, *newest;
    unsigned char *unused;
    size_t available;
};

struct loyal_cache {
    struct entry entries[40 * 256];
    struct pool gpu, host;
    size_t gpu_capacity;
    struct loyal_mapping *parts;
    size_t part_count;
    loyal_many_fn many;
    loyal_read_fn read_slot;
    void *ctx;
    loyal_read_run_fn read_run;
    struct loyal_readers *readers;
    unsigned char stage[];
};

static struct loyal_cache *create(const struct loyal_mapping *parts, size_t count,
                                  void *host, size_t host_bytes, loyal_read_fn read_slot,
                                  loyal_many_fn many, void *ctx, size_t scratch);

struct loyal_cache *loyal_cache_create(void *gpu, size_t gpu_bytes, void *host, size_t host_bytes,
                                       loyal_read_fn read_slot, void *ctx) {
    return loyal_cache_create_batched(gpu, gpu_bytes, host, host_bytes, read_slot, NULL, ctx, 0);
}

struct loyal_cache *loyal_cache_create_batched(void *gpu, size_t gpu_bytes, void *host, size_t host_bytes,
                                               loyal_read_fn read_slot, loyal_read_run_fn read_run, void *ctx,
                                               unsigned threads) {
    if (!gpu || gpu_bytes>UINTPTR_MAX-(uintptr_t)gpu ||
        (host_bytes && (uintptr_t)gpu < (uintptr_t)host+host_bytes &&
         (uintptr_t)host < (uintptr_t)gpu+gpu_bytes))
        return NULL;
    struct loyal_mapping part = {gpu, gpu_bytes/LOYAL_SLOT_BYTES};
    size_t scratch = (threads ? 9 : read_run ? LOYAL_MAX_RUN : 1) * LOYAL_SLOT_BYTES;
    struct loyal_cache *c = create(&part, 1, host, host_bytes, read_slot, NULL, ctx, scratch);
    if (!c)
        return NULL;
    if (threads) {
        c->readers = loyal_readers_create(threads, read_slot, ctx);
        if (!c->readers) {
            loyal_cache_destroy(c);
            return NULL;
        }
    }
    c->read_run = read_run;
    return c;
}

struct loyal_cache *loyal_cache_create_spans(const struct loyal_mapping *parts, size_t count,
                                             void *host, size_t host_bytes, loyal_read_fn read_slot,
                                             loyal_many_fn many, void *ctx) {
    return create(parts, count, host, host_bytes, read_slot, many, ctx,
                  (many ? 9 : 1) * LOYAL_SLOT_BYTES);
}

static struct loyal_cache *create(const struct loyal_mapping *parts, size_t count,
                                  void *host, size_t host_bytes, loyal_read_fn read_slot,
                                  loyal_many_fn many, void *ctx, size_t scratch) {
    uintptr_t h = (uintptr_t)host;
    if (!parts || !count || count > 1958 || !read_slot ||
        (host_bytes && !host) || host_bytes > UINTPTR_MAX-h)
        return NULL;
    size_t total = 0;
    for (size_t i = 0; i < count; ++i) {
        uintptr_t g = (uintptr_t)parts[i].base;
        if (!g || !parts[i].slots || parts[i].slots > 1958-total)
            return NULL;
        size_t bytes = parts[i].slots * LOYAL_SLOT_BYTES;
        if (bytes > UINTPTR_MAX-g || (host_bytes && g < h+host_bytes && h < g+bytes))
            return NULL;
        for (size_t j = 0; j < i; ++j) {
            uintptr_t a = (uintptr_t)parts[j].base;
            if (g < a+parts[j].slots*LOYAL_SLOT_BYTES && a < g+bytes)
                return NULL;
        }
        total += parts[i].slots;
    }
    if (total < 8)
        return NULL;
    struct loyal_cache *c = calloc(1, sizeof(*c) + scratch);
    if (!c)
        return NULL;
    c->parts = malloc(count * sizeof(*parts));
    if (!c->parts) {
        free(c);
        return NULL;
    }
    memcpy(c->parts, parts, count*sizeof(*parts));
    c->part_count = count;
    c->gpu_capacity = c->gpu.available = total;
    c->host.unused = host;
    c->host.available = host_bytes/LOYAL_SLOT_BYTES;
    c->read_slot = read_slot;
    c->many = many;
    c->ctx = ctx;
    return c;
}

static unsigned char *take_gpu(struct loyal_cache *c) {
    size_t at = c->gpu_capacity - c->gpu.available;
    for (size_t i = 0; i < c->part_count; ++i) {
        if (at < c->parts[i].slots) {
            --c->gpu.available;
            return (unsigned char *)c->parts[i].base + at*LOYAL_SLOT_BYTES;
        }
        at -= c->parts[i].slots;
    }
    return NULL; /* unreachable for a validated nonempty pool */
}

static uint32_t gpu_offset(const struct loyal_cache *c, const unsigned char *ptr) {
    uint32_t at = 0;
    for (size_t i = 0; i < c->part_count; ++i) {
        uintptr_t a = (uintptr_t)c->parts[i].base;
        size_t bytes = c->parts[i].slots * LOYAL_SLOT_BYTES;
        if ((uintptr_t)ptr >= a && (uintptr_t)ptr < a+bytes)
            return at+(uint32_t)((uintptr_t)ptr-a);
        at += (uint32_t)bytes;
    }
    return UINT32_MAX;
}

void loyal_cache_destroy(struct loyal_cache *cache) {
    if (cache && cache->readers)
        loyal_readers_destroy(cache->readers);
    if (cache)
        free(cache->parts);
    free(cache);
}

static void detach(struct entry *e) {
    if (e->prev)
        e->prev->next = e->next;
    else
        e->owner->oldest = e->next;
    if (e->next)
        e->next->prev = e->prev;
    else
        e->owner->newest = e->prev;
    e->owner = NULL;
}

static void append(struct pool *p, struct entry *e, unsigned char *data) {
    e->owner = p;
    e->data = data;
    e->prev = p->newest;
    e->next = NULL;
    if (p->newest)
        p->newest->next = e;
    else
        p->oldest = e;
    p->newest = e;
}

static unsigned char *take_unused(struct pool *p) {
    unsigned char *data = p->unused;
    p->unused += LOYAL_SLOT_BYTES;
    --p->available;
    return data;
}

static int promote(struct loyal_cache *c, uint32_t id, const unsigned char *verified) {
    struct entry *e = &c->entries[id];
    if (verified && e->owner)
        return -1;
    if (e->owner == &c->gpu) {
        detach(e);
        append(&c->gpu, e, e->data);
        return 0;
    }

    /* A failed read cannot partially overwrite an admitted slot. On a host
     * hit the vacated host slot receives the GPU victim, avoiding duplicates. */
    unsigned char *host_dst = NULL;
    if (e->owner == &c->host) {
        host_dst = e->data;
        memcpy(c->stage, host_dst, LOYAL_SLOT_BYTES);
        detach(e);
    } else if (!verified && c->read_slot(c->ctx, id, c->stage)) {
        return -1;
    }

    unsigned char *dst;
    if (c->gpu.available) {
        dst = take_gpu(c);
    } else {
        struct entry *victim = c->gpu.oldest;
        dst = victim->data;
        detach(victim);
        if (!host_dst && c->host.available)
            host_dst = take_unused(&c->host);
        if (!host_dst && c->host.oldest) {
            host_dst = c->host.oldest->data;
            detach(c->host.oldest);
        }
        if (host_dst) {
            memcpy(host_dst, dst, LOYAL_SLOT_BYTES);
            append(&c->host, victim, host_dst);
        }
    }
    memcpy(dst, verified ? verified : c->stage, LOYAL_SLOT_BYTES);
    append(&c->gpu, e, dst);
    return 0;
}

static int valid_route(const uint32_t *experts) {
    for (unsigned i = 0; i < 8; ++i) {
        if (experts[i] >= 256)
            return 0;
        for (unsigned j = 0; j < i; ++j)
            if (experts[i] == experts[j])
                return 0;
    }
    return 1;
}

static void offsets(const struct loyal_cache *c, uint32_t layer, const uint32_t *experts,
                    uint32_t gate_up[8][4], uint32_t down[8][4]) {
    for (unsigned i = 0; i < 8; ++i) {
        uint32_t base = gpu_offset(c, c->entries[layer * 256 + experts[i]].data);
        uint32_t local = experts[i] % 64;
        gate_up[i][0] = base;
        gate_up[i][1] = (local * 2) % 5;
        gate_up[i][2] = base + 435968;
        gate_up[i][3] = (base + 419584) / 2;
        down[i][0] = base + 567040;
        down[i][1] = local % 5;
        down[i][2] = base + 785152;
        down[i][3] = (base + 776960) / 2;
    }
}

int loyal_cache_route(struct loyal_cache *c, uint32_t layer, const uint32_t experts[8],
                      uint32_t gate_up[8][4], uint32_t down[8][4]) {
    if (gate_up)
        memset(gate_up, 0xff, 32 * sizeof(uint32_t));
    if (down)
        memset(down, 0xff, 32 * sizeof(uint32_t));
    if (!c || !experts || !gate_up || !down || gate_up == down || layer >= 40)
        return -1;
    if (!valid_route(experts))
        return -1;
    if (c->readers || c->many) {
        uint32_t missing[8];
        unsigned count = 0;
        for (unsigned i = 0; i < 8; ++i) {
            uint32_t key = layer * 256 + experts[i];
            if (!c->entries[key].owner)
                missing[count++] = key;
        }
        /* No pool mutations on failed reads. Keep stage[0] free for swaps.
         * Touch GPU hits before host hits, then install verified misses.
         * At most eight protected slots are needed. */
        unsigned char *verified = c->stage + LOYAL_SLOT_BYTES;
        if (count && (c->many ? c->many(c->ctx, missing, count, verified)
                              : loyal_read_many(c->readers, missing, count, verified)))
            return -1;
        for (unsigned pass = 0; pass < 2; ++pass) {
            struct pool *tier = pass ? &c->host : &c->gpu;
            for (unsigned i = 0; i < 8; ++i) {
                uint32_t key = layer * 256 + experts[i];
                if (c->entries[key].owner == tier && promote(c, key, NULL))
                    return -1;
            }
        }
        for (unsigned i = 0; i < count; ++i)
            if (promote(c, missing[i], verified + i * LOYAL_SLOT_BYTES))
                return -1;
        /* The normal path below restores LRU order with eight GPU hits. */
    }
    /* The eight most recent distinct IDs always fit. Publish offsets only
     * after the entire route succeeds, even when an early miss populated LRU. */
    for (unsigned i = 0; i < 8; ++i)
        if (promote(c, layer * 256 + experts[i], NULL))
            return -1;
    offsets(c, layer, experts, gate_up, down);
    return 0;
}

int loyal_cache_prefill(struct loyal_cache *c, uint32_t layer, size_t count,
                        const uint32_t *ids, struct loyal_offsets *out) {
    if (!out || !count || count > 256)
        return -1;
    memset(out, 0xff, count * sizeof(*out));
    if (!c || !ids || layer >= 40)
        return -1;
    /* A layer has at most 256 distinct experts across a prompt. Touch hits
     * before misses so no needed slot is evicted while assembling the batch.
     * Order file misses by physical offset, then restore each router's order. */
    unsigned char tier[256] = {0};
    size_t unique = 0;
    for (size_t t = 0; t < count; ++t) {
        const uint32_t *row = ids + t * 8;
        if (!valid_route(row))
            return -1;
        for (unsigned j = 0; j < 8; ++j) {
            uint32_t e = row[j];
            if (!tier[e]) {
                struct pool *p = c->entries[layer * 256 + e].owner;
                tier[e] = p == &c->gpu ? 1 : p == &c->host ? 2 : 3;
                ++unique;
            }
        }
    }
    if (unique > c->gpu_capacity)
        return -1;
    for (unsigned rank = 1; rank <= 2; ++rank)
        for (unsigned e = 0; e < 256; ++e)
            if (tier[e] == rank && promote(c, layer * 256 + e, NULL))
                return -1;
    /* All remaining IDs are absent from both pools. No admission for a
     * run until its entire read succeeds, including all slot digests. */
    for (unsigned e = 0; e < 256; ++e) {
        if (tier[e] != 3)
            continue;
        unsigned n = 1;
        while (c->read_run && n < LOYAL_MAX_RUN && e + n < 256 && tier[e+n] == 3)
            ++n;
        uint32_t first = layer * 256 + e;
        if (n > 1 && c->read_run(c->ctx, first, n, c->stage))
            return -1;
        for (unsigned j = 0; j < n; ++j)
            if (promote(c, first + j, n > 1 ? c->stage + j * LOYAL_SLOT_BYTES : NULL))
                return -1;
        e += n - 1;
    }
    for (size_t t = 0; t < count; ++t)
        offsets(c, layer, ids + t * 8, out[t].gate_up, out[t].down);
    return 0;
}
