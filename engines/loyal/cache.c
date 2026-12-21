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
    unsigned char *base;
    loyal_read_fn read_slot;
    void *ctx;
    loyal_read_run_fn read_run;
    struct loyal_readers *readers;
    unsigned char stage[];
};

struct loyal_cache *loyal_cache_create(void *gpu, size_t gpu_bytes, void *host, size_t host_bytes,
                                       loyal_read_fn read_slot, void *ctx) {
    return loyal_cache_create_batched(gpu, gpu_bytes, host, host_bytes, read_slot, NULL, ctx, 0);
}

struct loyal_cache *loyal_cache_create_batched(void *gpu, size_t gpu_bytes, void *host, size_t host_bytes,
                                               loyal_read_fn read_slot, loyal_read_run_fn read_run, void *ctx,
                                               unsigned threads) {
    uintptr_t g = (uintptr_t)gpu, h = (uintptr_t)host;
    if (!gpu || !read_slot || gpu_bytes / LOYAL_SLOT_BYTES < 8 ||
        gpu_bytes / LOYAL_SLOT_BYTES > 1958 || (host_bytes && !host) ||
        gpu_bytes > UINTPTR_MAX - g || host_bytes > UINTPTR_MAX - h ||
        (host_bytes && g < h + host_bytes && h < g + gpu_bytes))
        return NULL;
    size_t scratch = (threads ? 9 : read_run ? LOYAL_MAX_RUN : 1) * LOYAL_SLOT_BYTES;
    struct loyal_cache *c = calloc(1, sizeof(*c) + scratch);
    if (c) {
        if (threads) {
            c->readers = loyal_readers_create(threads, read_slot, ctx);
            if (!c->readers) {
                free(c);
                return NULL;
            }
        }
        c->gpu.unused = c->base = gpu;
        c->gpu_capacity = c->gpu.available = gpu_bytes / LOYAL_SLOT_BYTES;
        c->host.unused = host;
        c->host.available = host_bytes / LOYAL_SLOT_BYTES;
        c->read_slot = read_slot;
        c->read_run = read_run;
        c->ctx = ctx;
    }
    return c;
}

void loyal_cache_destroy(struct loyal_cache *cache) {
    if (cache && cache->readers)
        loyal_readers_destroy(cache->readers);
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
        dst = take_unused(&c->gpu);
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
        uint32_t base = (uint32_t)(c->entries[layer * 256 + experts[i]].data - c->base);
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
    if (c->readers) {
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
        if (count && loyal_read_many(c->readers, missing, count, verified))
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
