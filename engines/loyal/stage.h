/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef BONAIRE_LOYAL_STAGE_H
#define BONAIRE_LOYAL_STAGE_H

#include <stdint.h>

enum { LOYAL_STAGE_COUNT = 400, LOYAL_STAGE_CONTEXT = 16384, LOYAL_STAGE_BATCH = 32 };
enum { LOYAL_STAGE_RESIDENT = 0, LOYAL_STAGE_ALIAS = 1, LOYAL_STAGE_COPY = 2 };
enum { LOYAL_STAGE_ERROR = -1, LOYAL_STAGE_OK = 0, LOYAL_STAGE_DONE = 1, LOYAL_STAGE_BUSY = 2 };

/* All addresses are byte offsets. Use UINT64_MAX for absent offsets. */
struct loyal_stage_item {
    uint64_t bytes, resident, bank, tail;
};

struct loyal_stage_op {
    uint64_t gpu, bank, bytes, ticket;
    uint32_t index, rows, kind, slot;
};

struct loyal_stage;

/* Caller owns the validated GGUF, preloaded aliases, host bank and GPU buffers.
 * Items are copied in flattened dense_replay.groups() order. One instance per
 * fresh allocation. Serialize calls and use a single ordered completion queue. */
struct loyal_stage *loyal_stage_create(const struct loyal_stage_item *items, uint32_t count,
                                       uint64_t kv_base, uint64_t bank_bytes, uint64_t tile_bytes);

/* Reserve all upcoming KV rows before any part of the batch writes the cache.
 * A rewind cannot resurrect aliases. BUSY means older readers still own data. */
int loyal_stage_begin(struct loyal_stage *stage, uint32_t pos0, uint32_t rows);

/* One op per projection for the WHOLE microbatch. On COPY, transfer and verify
 * bytes before dispatch. Only inspect op on OK. Bind its ticket to the last
 * reader on accepted submission, then call submit before any other operation. */
int loyal_stage_next(struct loyal_stage *stage, struct loyal_stage_op *op);
int loyal_stage_submit(struct loyal_stage *stage, uint64_t ticket);

/* Only after observing actual FIFO completion through ticket, never on timeout.
 * Cancellation is terminal. It cannot revoke already submitted readers. */
int loyal_stage_complete(struct loyal_stage *stage, uint64_t ticket);
int loyal_stage_cancel(struct loyal_stage *stage);
int loyal_stage_destroy(struct loyal_stage *stage);

#endif
