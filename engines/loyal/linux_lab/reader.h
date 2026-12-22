/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef BONAIRE_LOYAL_LINUX_LAB_READER_H
#define BONAIRE_LOYAL_LINUX_LAB_READER_H

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* CPU lab only. Buffered POSIX random reads of the pinned v2 expert bank.
 * A handle has one owning caller. Depth 1/2/4 includes this caller.
 * cut_kib 0 reads whole records. 64, 128 and 256 bound individual preads
 * ending at a 4 KiB boundary except for the last part of each record.
 * The mandatory cancellation callback must be thread safe, nonblocking,
 * sticky and valid through close. Workers call it as well as the owner. */
struct loyal_stage;
struct loyal_stage *loyal_stage_open(const char *directory, unsigned depth, unsigned cut_kib,
                                     int (*stop)(void *), void *ctx);

/* Supply 1..8 distinct slot IDs and exclusive, writable CPU staging of
 * count * LOYAL_SLOT_BYTES bytes, separate from all inputs. Never supply
 * published cache slots, device buffers or another concurrently used region.
 * No consumer may observe any byte until success and a fresh admission check.
 * On I/O, digest or cancellation failure, drain, clear the whole destination
 * and poison the handle. A pending pread can outlive a cancellation. */
int loyal_stage_read_many(void *stage, const uint32_t *ids, size_t count, void *dst);
/* Same transaction with count separately owned buffers of LOYAL_SLOT_BYTES
 * each. All buffers must be disjoint, including from ids and dst. Invalid
 * inputs are rejected without touching destinations. Never pass a resident
 * cache victim here. Transfer ownership only after the whole call succeeds. */
int loyal_stage_readv(void *stage, const uint32_t *ids, size_t count, uint8_t *const *dst);
uint64_t loyal_stage_bytes(const struct loyal_stage *stage);
int loyal_stage_close_checked(struct loyal_stage *stage);
void loyal_stage_close(struct loyal_stage *stage);

#ifdef __cplusplus
}
#endif
#endif
