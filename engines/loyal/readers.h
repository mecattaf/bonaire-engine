#ifndef BONAIRE_LOYAL_READERS_H
#define BONAIRE_LOYAL_READERS_H

#include "cache.h"

struct loyal_readers;
/* threads includes the calling thread and must be 1, 2 or 4. The verified
 * slot callback and its context must support parallel independent reads.
 * One caller owns the pool. Serialize submissions and destruction. */
struct loyal_readers *loyal_readers_create(unsigned threads, loyal_read_fn read_slot, void *ctx);
void loyal_readers_destroy(struct loyal_readers *pool);

/* Read 1..8 distinct missing global slot IDs. Output i starts at offset
 * i * LOYAL_SLOT_BYTES. All callbacks finish before return even on error.
 * Only consume the batch on a zero return. No cache metadata is touched. */
int loyal_read_many(void *ctx, const uint32_t *ids, size_t count, void *dst);

/* For other fixed-size records. The callback writes exactly stride bytes.
 * Caller owns count * stride bytes. IDs must be less than limit. */
int loyal_read_many_strided(void *ctx, const uint32_t *ids, size_t count, void *dst,
                            size_t stride, uint32_t limit);

#endif
