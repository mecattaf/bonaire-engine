/* SPDX-License-Identifier: GPL-3.0-only
 * The native cache owns replacement and offset calculation. Replace only
 * its whole-slot memcpy payload with a logical identity. Sparse virtual
 * ranges preserve its normal 850688-byte stride, segment and address tests.
 */
#include "cache.h"

enum { GPU_LIMIT = 1958, HOST = 3400 };
static unsigned char *gpu, *host;
static unsigned slots;
static struct loyal_cache *cache;
struct traffic {
    unsigned file, read, write, serial, batches, avoided;
};
static struct traffic *io;
static unsigned reserved, written[256], tail_start;

static int on_gpu(const void *p) {
    return (uintptr_t)p - (uintptr_t)gpu < (size_t)slots * LOYAL_SLOT_BYTES;
}

static void *copy_tag(void *dst, const void *src, size_t n) {
    if (n == LOYAL_SLOT_BYTES) {
        /* Deduplicate only across this layer of one known tile. The tag is
         * from the source-side metadata. Never inspect a USWC destination. */
        size_t slot = ((uintptr_t)dst - (uintptr_t)gpu) / LOYAL_SLOT_BYTES;
        if (reserved && (slot < 8 || slot >= tail_start) && on_gpu(dst)) {
            if (slot >= tail_start) slot = slot - tail_start + 8;
            CHECK(slot < reserved, "transient index");
            uint32_t src_tag;
            CHECK(!on_gpu(src), "unexpected transient source");
            memcpy(&src_tag, src, sizeof(src_tag));
            CHECK(src_tag && (!written[slot] || written[slot] == src_tag), "scratch alias");
            if (written[slot]) {
                ++io->avoided;
                return dst;
            }
            written[slot] = src_tag;
        }
        io->read += on_gpu(src);
        io->write += on_gpu(dst);
        n = sizeof(uint32_t);
    }
    return memcpy(dst, src, n);
}

#define memcpy copy_tag
#include "cache.c"
#undef memcpy

static int one_tag(void *ctx, uint32_t key, void *dst) {
    (void)ctx;
    ++io->file;
    ++io->serial;
    ++key;
    memcpy(dst, &key, sizeof(key));
    return 0;
}

static int many_tags(void *ctx, const uint32_t *ids, size_t n, void *dst) {
    ++io->batches;
    for (size_t j = 0; j < n; ++j)
        one_tag(ctx, ids[j], (unsigned char *)dst + j * LOYAL_SLOT_BYTES);
    io->serial -= n;
    return 0;
}

static void init_cache(bool age32) {
    gpu = calloc(slots, LOYAL_SLOT_BYTES);
    host = calloc(HOST, LOYAL_SLOT_BYTES);
    CHECK(gpu && host, "tag arena allocation");
    struct loyal_mapping parts[8];
    unsigned count = 0;
    for (unsigned j = 0; j < slots; j += 256) {
        unsigned n = slots - j;
        parts[count++] = (struct loyal_mapping){gpu + j * LOYAL_SLOT_BYTES, n > 256 ? 256 : n};
    }
    cache = loyal_cache_create_spans(parts, count, host, (size_t)HOST * LOYAL_SLOT_BYTES,
                                     one_tag, many_tags, NULL);
    CHECK(cache && (!age32 || !loyal_cache_age32(cache)), "native spans cache");
}

static void check_planes(unsigned layer, const uint32_t *ids, const struct loyal_offsets *p) {
    for (int j = 0; j < 8; ++j) {
        const uint32_t *g = p->gate_up[j], *d = p->down[j];
        uint32_t off = g[0], e = ids[j] % 64, tag;
        CHECK(!(off % LOYAL_SLOT_BYTES) && off / LOYAL_SLOT_BYTES < slots &&
              g[1] == e * 2 % 5 && g[2] == off + 435968 && g[3] * 2 == off + 419584 &&
              d[0] == off + 567040 && d[1] == e % 5 && d[2] == off + 785152 &&
              d[3] * 2 == off + 776960, "expert planes");
        memcpy(&tag, gpu + off, sizeof(tag));
        CHECK(tag == layer * 256 + ids[j] + 1, "stale expert");
    }
}

/* Private cache experiment. Reserve enough distinct transient slots for
 * the all-unique case. Keep the same protected fraction after reserving
 * space. A returned plane table is published only after the entire tile. */
static unsigned char *scratch[256];

static void protection(void) {
    size_t permanent = cache->gpu_capacity - 8;
    size_t target = (permanent + HOST) * 3 / 4;
    cache->limit = target > permanent ? target - permanent : 0;
    while (cache->protected > cache->limit) {
        struct entry *old = cache->hot.oldest;
        detach(old);
        append(&cache->host, old, old->data);
        --cache->protected;
    }
}

static void reserve_rows(unsigned width) {
    /* Hold a suffix outside the permanent free list. The offset of the
     * next allocation stays capacity - available, including on release. */
    unsigned extra = 8 * (width - 1);
    tail_start = slots - extra;
    cache->gpu_capacity -= extra;
    cache->gpu.available -= extra;
    protection();
    memcpy(scratch, cache->transient, sizeof(cache->transient));
    for (unsigned i = 0; i < extra; ++i)
        scratch[8 + i] = gpu + (tail_start + i) * LOYAL_SLOT_BYTES;
}

static void release_rows(void) {
    CHECK(!reserved && cache->gpu_capacity == tail_start, "unretired scratch");
    cache->gpu_capacity = slots;
    cache->gpu.available += slots - tail_start;
    protection();
}

static void stage_rows(unsigned layer, unsigned rows, const uint32_t *ids,
                       struct loyal_offsets *out) {
    /* stream() never evicts a permanent entry touched within 32 * 40
     * route visits. One tile holds at most 32 visits at this layer. */
    memset(out, 0xff, rows * sizeof(*out));
    unsigned rank[256] = {0}, used = 0;
    reserved = 8 * rows;
    memset(written, 0, sizeof(written));
    unsigned char *verified = cache->stage + LOYAL_SLOT_BYTES;
    for (unsigned j = 0; j < rows; ++j) {
        const uint32_t *row = ids + j * 8;
        CHECK(valid_route(row), "tile route");
        uint32_t missing[8];
        unsigned count = 0;
        for (unsigned i = 0; i < 8; ++i) {
            uint32_t key = layer * 256 + row[i];
            if (!cache->entries[key].owner) missing[count++] = key;
            if (!rank[row[i]]) rank[row[i]] = ++used;
            cache->transient[i] = scratch[rank[row[i]] - 1];
        }
        CHECK(!count || !cache->many(cache->ctx, missing, count, verified), "tile miss");
        stream(cache, layer, row, 8, 1, verified, 0, out[j].gate_up, out[j].down, NULL);
    }
    memcpy(cache->transient, scratch, sizeof(cache->transient));
    reserved = 0;
}

/* An independent observer of the metadata after a simulated wait. Reading
 * tags here is test instrumentation and never changes the transfer counts. */
static void audit_cache(void) {
    unsigned char seen[GPU_LIMIT + HOST] = {0};
    struct pool *pools[] = {&cache->gpu, &cache->host, &cache->hot};
    size_t sizes[3] = {0};
    bool age = loyal_cache_transfers(cache) != NULL;
    for (unsigned j = 0; j < 3; ++j) {
        struct entry *last = NULL;
        for (struct entry *e = pools[j]->oldest; e; e = e->next) {
            CHECK(e->owner == pools[j] && e->prev == last, "broken cache list");
            uintptr_t offset = (uintptr_t)e->data - (uintptr_t)(j ? host : gpu);
            size_t slot = offset / LOYAL_SLOT_BYTES;
            CHECK(!(offset % LOYAL_SLOT_BYTES) && slot < (j ? HOST : cache->gpu_capacity)
                  && (j || !age || slot >= 8), "cache range");
            CHECK(!seen[slot + (j ? GPU_LIMIT : 0)]++, "cache alias");
            uint32_t tag;
            memcpy(&tag, e->data, sizeof(tag));
            CHECK(tag == (uint32_t)(e - cache->entries) + 1, "cache tag");
            ++sizes[j];
            last = e;
        }
        CHECK(last == pools[j]->newest, "cache tail");
    }
    CHECK(sizes[0] + cache->gpu.available + 8 * age == cache->gpu_capacity &&
          sizes[1] + sizes[2] + cache->host.available + cache->empty == HOST &&
          sizes[2] == cache->protected && sizes[2] <= cache->limit, "cache accounting");
}
