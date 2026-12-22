#ifndef BONAIRE_LOYAL_CACHE_H
#define BONAIRE_LOYAL_CACHE_H

#include <stddef.h>
#include <stdint.h>

#define LOYAL_SLOT_BYTES 850688u
#define LOYAL_MAX_RUN 4u

struct loyal_cache;
/* Return zero only after reading and verifying a complete prepared slot.
 * slot_id = layer * 256 + expert. Do not retain dst or reenter the cache. */
typedef int (*loyal_read_fn)(void *ctx, uint32_t slot_id, void *dst);

/* Caller retains disjoint, CPU-readable/writable pools. GPU offsets are relative
 * to gpu. Supply at least eight and at most 1958 GPU slots. Host is optional.
 * The cache allocates its index and one staging slot; it never submits work. */
struct loyal_cache *loyal_cache_create(void *gpu, size_t gpu_bytes, void *host, size_t host_bytes,
                                       loyal_read_fn read_slot, void *ctx);
void loyal_cache_destroy(struct loyal_cache *cache);

/* Optional prefill reader. Verify all 1..LOYAL_MAX_RUN consecutive slots
 * before returning success. Its private staging replaces the single slot.
 * Use 0 threads for serial decode, or 1, 2 or 4 for batched decode (caller
 * included). Batched decode reserves nine scratch slots and requires a
 * thread-safe read_slot callback. One caller owns the cache at all times. */
typedef int (*loyal_read_run_fn)(void *ctx, uint32_t first, uint32_t count, void *dst);
struct loyal_cache *loyal_cache_create_batched(void *gpu, size_t gpu_bytes, void *host, size_t host_bytes,
                                               loyal_read_fn read_slot, loyal_read_run_fn read_run, void *ctx,
                                               unsigned threads);

/* CPU mappings of consecutive portions of ONE contiguous GPU VA span.
 * Concatenate in GPU offset order. Each part starts on a slot boundary.
 * Only the last BO may have page padding at the end. Mappings and optional
 * host storage must be pairwise disjoint and outlive the cache.
 * The many callback owns its I/O concurrency and authenticates a whole
 * batch of 1..8 distinct slot IDs before returning zero. */
struct loyal_mapping {
    void *base;
    size_t slots;
};
typedef int (*loyal_many_fn)(void *ctx, const uint32_t *ids, size_t count, void *dst);
struct loyal_cache *loyal_cache_create_spans(const struct loyal_mapping *parts, size_t count,
                                             void *host, size_t host_bytes, loyal_read_fn read_slot,
                                             loyal_many_fn many, void *ctx);

/* Original ordered CPU mappings, compared by value. The device owner still
 * verifies VA backing, lifetime and retirement of the associated BOs. */
int loyal_cache_matches_spans(const struct loyal_cache *cache,
                              const struct loyal_mapping *parts, size_t count);

/* Optional streaming trial. Select once before any use of a spans cache.
 * Reserve eight transient GPU slots. Requires at least 16 GPU slots and
 * eight host slots. No layer-batched prefill in this mode. */
struct loyal_transfers {
    uint64_t routes, file, gpu_hit, host_hit, gpu_writes, gpu_reads;
};
int loyal_cache_retention(struct loyal_cache *ctx, unsigned age);
/* Alternative for write-combined mappings. Same ages and one-shot selection
 * as retention. Requires a spans cache with many, >=24 GPU and >=8 host
 * slots. Reserves 16 transient GPU slots for singles and pairs, and <8 MiB
 * extra host scratch and metadata. No reads from any GPU mapping. */
int loyal_cache_write_only(struct loyal_cache *ctx, unsigned age);
int loyal_cache_age32(struct loyal_cache *c);
int loyal_cache_age64(struct loyal_cache *c);
const struct loyal_transfers *loyal_cache_transfers(const struct loyal_cache *c);

/* Caller must retire all prior GPU readers before routing or destruction,
 * and ensure visibility before dispatch. Offsets expire on the next call.
 * On zero return both arrays contain [trit byte, phase, ratio byte, scale
 * element] per expert in request order. Failure invalidates both outputs.
 * Provide separate arrays, disjoint from the pools and input IDs. */
int loyal_cache_route(struct loyal_cache *cache, uint32_t layer, const uint32_t experts[8],
                      uint32_t gate_up[8][4], uint32_t down[8][4]);

/* Stage one layer across 1..256 prompt tokens. Supply count * 8 IDs in
 * token order. All distinct IDs must fit the GPU pool simultaneously.
 * The same fence, visibility and lifetime rules as loyal_cache_route apply. */
struct loyal_offsets {
    uint32_t gate_up[8][4], down[8][4];
};
/* Write-only mode only. Two consecutive rows of the SAME layer. Retire
 * prior readers first and both rows before the next route. Cross-row
 * duplicates share a GPU address and count as second-row GPU hits. Each
 * successful pair advances routes by two. Authenticate the full union in
 * batches of at most eight before admitting any miss. On error invalidate
 * both output rows and leave the cache and transfer counters unchanged. */
int loyal_cache_route_pair(struct loyal_cache *cache, uint32_t layer, const uint32_t ids[16],
                           struct loyal_offsets out[2]);
int loyal_cache_prefill(struct loyal_cache *cache, uint32_t layer, size_t count,
                        const uint32_t *ids, struct loyal_offsets *out);

#endif
