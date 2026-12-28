#include "cache.h"
#include "readers.h"
#include <assert.h>

#include <stdlib.h>
#include <string.h>
#if defined(__SSE2__) && !defined(memcpy)
#include <emmintrin.h>
#endif

struct entry {
    struct entry *prev, *next;
    unsigned char *data;
    struct pool *owner;
    uint64_t used;
};

struct pool {
    struct entry *oldest, *newest;
    unsigned char *unused;
    size_t available;
};

/* Shadow nodes are indexed by GPU slot. A live shadow retains the original
 * verified host bytes, without copying. It is cheaper to reclaim than any
 * host-only entry. Neither failed batch may touch these bytes. */
struct write_only {
    struct pool shadows;
    struct entry shadow[1958];
    unsigned char *extra[8];
    unsigned char second[8 * LOYAL_SLOT_BYTES];
};
_Static_assert(sizeof(struct write_only) < 8u * 1024 * 1024, "write-only cache budget");

struct loyal_cache {
    struct entry entries[40 * 256];
    struct pool gpu, host, hot;
    struct loyal_transfers traffic;
    unsigned char *transient[8], *vacant[1958];
    size_t empty, protected, limit;
    size_t gpu_capacity;
    unsigned victim_age;
    struct loyal_mapping *parts;
    size_t part_count;
    loyal_many_fn many;
    loyal_read_fn read_slot;
    void *ctx;
    loyal_read_run_fn read_run;
    struct loyal_readers *readers;
    struct write_only *write;
#if defined(LOYAL_AGE_TILE_EXPERIMENT) && LOYAL_AGE_TILE_EXPERIMENT
    /* Only the private tiled owner assigns stable scratch by expert ID. */
    unsigned char *tile_written;
#endif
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

int loyal_cache_matches_spans(const struct loyal_cache *c,
                              const struct loyal_mapping *parts, size_t count) {
    if (!c || !parts || count != c->part_count)
        return 0;
    for (size_t i = 0; i < count; ++i)
        if (parts[i].base != c->parts[i].base || parts[i].slots != c->parts[i].slots)
            return 0;
    return 1;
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
    if (cache) {
        free(cache->parts);
        free(cache->write);
    }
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

static void planes(uint32_t base, uint32_t id, uint32_t gate[4], uint32_t down[4]) {
    uint32_t local = id % 64;
    gate[0] = base;
    gate[1] = (local * 2) % 5;
    gate[2] = base + 435968;
    gate[3] = (base + 419584) / 2;
    down[0] = base + 567040;
    down[1] = local % 5;
    down[2] = base + 785152;
    down[3] = (base + 776960) / 2;
}

static void offsets(const struct loyal_cache *c, uint32_t layer, const uint32_t *experts,
                    uint32_t gate_up[8][4], uint32_t down[8][4]) {
    for (unsigned i = 0; i < 8; ++i) {
        uint32_t base = gpu_offset(c, c->entries[layer * 256 + experts[i]].data);
        planes(base, experts[i], gate_up[i], down[i]);
    }
}

static int retention(struct loyal_cache *c, unsigned age, int write_only) {
    if (age != 32 && age != 64 && age != 96 && age != 128)
        return -1;
    if (!c || !c->many || c->gpu_capacity < (write_only ? 24u : 16u) || c->host.available < 8 ||
        c->gpu.available != c->gpu_capacity)
        return -1;
    if (write_only) {
        c->write = calloc(1, sizeof(*c->write));
        if (!c->write) return -1;
    }
    for (unsigned i = 0; i < 8; ++i)
        c->transient[i] = take_gpu(c);
    if (write_only)
        for (unsigned i = 0; i < 8; ++i)
            c->write->extra[i] = take_gpu(c);
    size_t target = (c->gpu.available + c->host.available) * 3 / 4;
    c->victim_age = age;
    /* With clean evictions the GPU no longer demotes every victim into
     * the hot list. Keep the 3/4 protected fraction within the host pool,
     * leaving at least 1/4 there for first-touch admissions. */
    c->limit = write_only ? c->host.available * 3 / 4 :
               target > c->gpu.available ? target - c->gpu.available : 0;
    return 0;
}

int loyal_cache_retention(struct loyal_cache *c, unsigned age) { return retention(c, age, 0); }
int loyal_cache_write_only(struct loyal_cache *c, unsigned age) { return retention(c, age, 1); }

int loyal_cache_age32(struct loyal_cache *c) { return loyal_cache_retention(c, 32); }
int loyal_cache_age64(struct loyal_cache *c) { return loyal_cache_retention(c, 64); }

const struct loyal_transfers *loyal_cache_transfers(const struct loyal_cache *c) {
    return c && c->transient[0] ? &c->traffic : NULL;
}

static void protect(struct loyal_cache *c, struct entry *e, unsigned char *ptr) {
    append(&c->hot, e, ptr);
    if (++c->protected > c->limit) {
        struct entry *old = c->hot.oldest;
        detach(old);
        append(&c->host, old, old->data);
        --c->protected;
    }
}

/* Jaguar supports 128-bit streaming stores. Fill aligned USWC lines in
 * order, without reading the mapping. Retain the device owner's separate
 * write/submit/retire barriers. The generic cache permits unaligned spans. */
static void upload_slot(unsigned char *dst, const unsigned char *src) {
#if defined(__SSE2__) && !defined(memcpy)
    _Static_assert(LOYAL_SLOT_BYTES % 64 == 0, "partial expert cache line");
    if (!((uintptr_t)dst % 64)) {
        for (size_t j = 0; j < LOYAL_SLOT_BYTES; j += 64) {
            for (size_t k = j; k < j + 64; k += 16) {
                __m128i x = _mm_loadu_si128((const __m128i *)(src + k));
                _mm_stream_si128((__m128i *)(dst + k), x);
            }
        }
        _mm_sfence();
        return;
    }
#endif
    memcpy(dst, src, LOYAL_SLOT_BYTES);
}

static unsigned char *transient(struct loyal_cache *c, unsigned lane) {
    return lane < 8 ? c->transient[lane] : c->write->extra[lane - 8];
}

static void copy_transient(struct loyal_cache *c, unsigned lane, uint32_t expert,
                           const unsigned char *src) {
#if defined(LOYAL_AGE_TILE_EXPERIMENT) && LOYAL_AGE_TILE_EXPERIMENT
    if (c->tile_written) {
        if (c->tile_written[expert]) return;
        c->tile_written[expert] = 1;
    }
#else
    (void)expert;
#endif
    upload_slot(transient(c, lane), src);
    ++c->traffic.gpu_writes;
}

static unsigned char *replace_clean(struct loyal_cache *c, unsigned char *host) {
    struct write_only *w = c->write;
    struct entry *victim = c->gpu.available ? NULL : c->gpu.oldest;
    unsigned char *ptr = victim ? victim->data : take_gpu(c);
    uint32_t offset = gpu_offset(c, ptr);
    assert(offset != UINT32_MAX);
    struct entry *backup = &w->shadow[offset / LOYAL_SLOT_BYTES];
    if (victim) {
        detach(victim);
        if (backup->owner) {
            detach(backup);
            protect(c, victim, backup->data);
        }
        /* Otherwise the victim is clean and its verified host copy was
         * reclaimed earlier. The next miss goes through many as usual. */
    }
    upload_slot(ptr, host);
    append(&w->shadows, backup, host);
    return ptr;
}

/* All misses were verified before entering this function. GPU hits
 * are touched before any victim selection. Short-lived expert copies live
 * only until the next retired fence, including across host evictions. */
static void stream(struct loyal_cache *c, uint32_t layer, const uint32_t *ids,
                   unsigned n, unsigned rows, unsigned char *verified, int in_host,
                   uint32_t gate[][4], uint32_t down[][4],
                   const unsigned char *admit) {
    struct loyal_transfers *t = &c->traffic;
    t->routes += rows;
    t->gpu_hit += rows * 8 - n;
    for (unsigned i = 0; i < n; ++i) {
        struct entry *e = &c->entries[layer * 256 + ids[i]];
        if (e->owner != &c->gpu) continue;
        ++t->gpu_hit;
        e->used = t->routes;
        detach(e);
        append(&c->gpu, e, e->data);
        planes(gpu_offset(c, e->data), ids[i], gate[i], down[i]);
    }
    for (unsigned i = 0; i < n; ++i) {
        struct entry *e = &c->entries[layer * 256 + ids[i]];
        if (!e->owner || e->owner == &c->gpu) continue;
        ++t->host_hit;
        if (e->owner == &c->hot) --c->protected;
        detach(e);
        struct entry *victim = c->gpu.oldest;
        unsigned char *ptr = transient(c, i);
        if (c->gpu.available || t->routes - victim->used >= c->victim_age * 40) {
            unsigned char *host = e->data;
            if (c->write) {
                ptr = replace_clean(c, host);
            } else if (c->gpu.available) {
                ptr = take_gpu(c);
                upload_slot(ptr, host);
                assert(c->empty < 1958);
                c->vacant[c->empty++] = host;
            } else {
                ptr = victim->data;
                detach(victim);
                memcpy(c->stage, host, LOYAL_SLOT_BYTES);
                memcpy(host, ptr, LOYAL_SLOT_BYTES);
                ++t->gpu_reads;
                protect(c, victim, host);
                upload_slot(ptr, c->stage);
            }
            e->used = t->routes;
            append(&c->gpu, e, ptr);
            ++t->gpu_writes;
        } else {
            copy_transient(c, i, ids[i], e->data);
            protect(c, e, e->data);
        }
        planes(gpu_offset(c, ptr), ids[i], gate[i], down[i]);
    }
    unsigned installed = 0;
    for (unsigned i = 0; i < n; ++i) {
        struct entry *e = &c->entries[layer * 256 + ids[i]];
        /* A host hit served via scratch might since have been evicted
         * from the host pool. Its returned address is still valid. */
        if (gate[i][0] != UINT32_MAX) continue;
        if (!in_host && installed == 8) verified = c->write->second;
        ++installed;
        unsigned char *host;
        if (in_host) host = verified;
        else if (c->empty) host = c->vacant[--c->empty];
        else if (c->host.available) host = take_unused(&c->host);
        else if (c->write && c->write->shadows.oldest) {
            struct entry *backup = c->write->shadows.oldest;
            host = backup->data;
            detach(backup);
        } else {
            struct entry *old = c->host.oldest;
            host = old->data;
            detach(old);
        }
        if (!in_host) memcpy(host, verified, LOYAL_SLOT_BYTES);
        unsigned char *dst = transient(c, i);
        if (admit && admit[i] == 2 && c->gpu.available) {
            /* The verified group already includes a second consumer. Use
             * a free permanent slot directly, keeping the normal shadow. */
            dst = replace_clean(c, host);
            e->used = t->routes;
            append(&c->gpu, e, dst);
            ++t->gpu_writes;
        } else {
            if (admit && admit[i]) protect(c, e, host);
            else append(&c->host, e, host);
            copy_transient(c, i, ids[i], verified);
        }
        verified += LOYAL_SLOT_BYTES;
        ++t->file;
        planes(gpu_offset(c, dst), ids[i], gate[i], down[i]);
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
        /* During warm-up, verify in unowned host slots. Each multi-read
         * needs one contiguous range. A singleton also fits a hole from
         * a previous promotion. Never lend a live victim to the reader. */
        int unused = c->transient[0] && count && count <= c->host.available;
        int hole = c->transient[0] && !unused && count == 1 && c->empty;
        if (unused) verified = c->host.unused;
        if (hole) verified = c->vacant[c->empty - 1];
        if (count && (c->many ? c->many(c->ctx, missing, count, verified)
                              : loyal_read_many(c->readers, missing, count, verified)))
            return -1;
        if (c->transient[0]) {
            /* Claim the verified slots before a host hit can add a hole. */
            if (unused) {
                c->host.unused += count * LOYAL_SLOT_BYTES;
                c->host.available -= count;
            }
            if (hole) --c->empty;
            stream(c, layer, experts, 8, 1, verified, unused || hole, gate_up, down, NULL);
            return 0;
        }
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

/* Up to sixteen unique requests. Confirm the whole group before mutations. */
static int verified_group(struct loyal_cache *c, uint32_t layer, const uint32_t *unique,
                          unsigned n, unsigned rows, const uint32_t *missing, unsigned count,
                          uint32_t gate[16][4], uint32_t down[16][4],
                          const unsigned char *admit) {
    int unused = count && count <= c->host.available;
    unsigned char *verified = unused ? c->host.unused : c->stage + LOYAL_SLOT_BYTES;
    if (count && c->many(c->ctx, missing, count > 8 ? 8 : count, verified))
        return -1;
    if (count > 8 && c->many(c->ctx, missing + 8, count - 8,
                             unused ? verified + 8 * LOYAL_SLOT_BYTES : c->write->second))
        return -1;
    if (unused) {
        c->host.unused += count * LOYAL_SLOT_BYTES;
        c->host.available -= count;
    }
    memset(gate, 0xff, 16 * sizeof(gate[0]));
    stream(c, layer, unique, n, rows, verified, unused, gate, down, admit);
    return 0;
}

int loyal_cache_route_pair(struct loyal_cache *c, uint32_t layer, const uint32_t ids[16],
                           struct loyal_offsets out[2]) {
    if (!out) return -1;
    memset(out, 0xff, 2 * sizeof(*out));
    if (!c || !c->write || !ids || layer >= 40 || !valid_route(ids) || !valid_route(ids + 8))
        return -1;

    /* A union hit must be pinned before ANY admission. Calling the single
     * route twice could evict row two's host hits or reuse row one's scratch. */
    uint32_t unique[16], missing[16], gate[16][4], down[16][4];
    unsigned index[16], n = 0, count = 0;
    for (unsigned i = 0; i < 16; ++i) {
        unsigned j = 0;
        while (j < n && unique[j] != ids[i]) ++j;
        index[i] = j;
        if (j != n) continue;
        unique[n++] = ids[i];
        uint32_t key = layer * 256 + ids[i];
        if (!c->entries[key].owner) missing[count++] = key;
    }

    if (verified_group(c, layer, unique, n, 2, missing, count, gate, down, NULL)) return -1;
    for (unsigned i = 0; i < 16; ++i) {
        memcpy(out[i / 8].gate_up[i % 8], gate[index[i]], sizeof(gate[0]));
        memcpy(out[i / 8].down[i % 8], down[index[i]], sizeof(down[0]));
    }
    return 0;
}

int loyal_cache_prefill(struct loyal_cache *c, uint32_t layer, size_t count,
                        const uint32_t *ids, struct loyal_offsets *out) {
    if (!out || !count || count > 256)
        return -1;
    memset(out, 0xff, count * sizeof(*out));
    if (!c || c->transient[0] || !ids || layer >= 40)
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

#if defined(LOYAL_AGE_TILE_EXPERIMENT) && LOYAL_AGE_TILE_EXPERIMENT
#include "bonaire/age_tile.inc"
#endif

#if defined(LOYAL_STRIP_EXPERIMENT) && LOYAL_STRIP_EXPERIMENT
#include "strip.inc"
#endif
