/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef BONAIRE_LOYAL_AGE_TILE_H
#define BONAIRE_LOYAL_AGE_TILE_H

#if defined(LOYAL_AGE_TILE_EXPERIMENT) && LOYAL_AGE_TILE_EXPERIMENT
#include "cache.h"

struct loyal_tile;
enum loyal_tile_wait {
    LOYAL_TILE_RETAINED = 0, /* Uncertain. Keep every allocation alive. */
    LOYAL_TILE_SUCCESS = 1,  /* All readers retired successfully. */
    LOYAL_TILE_FAILED = 2    /* All readers retired, result failed. */
};
struct loyal_tile_stats {
    struct loyal_transfers traffic;
    unsigned permanent, transient;
    int pending, poisoned, decode;
};

/* Experimental cache only. One owner. Same caller-owned disjoint mappings
 * and verified-read contract as loyal_cache_create_spans. Supply width
 * 2..32, at least 8*(width+1) GPU slots, at least 8 host slots and a
 * verified many-reader. No hardware wait, policy or submission lives here. */
struct loyal_tile *loyal_tile_create(const struct loyal_mapping *parts, size_t count,
                                     void *host, size_t host_bytes, loyal_read_fn read_slot,
                                     loyal_many_fn many, void *ctx, unsigned width);

/* After retiring the router and verifying all its rows, stage one layer.
 * Supply rows*8 distinct-per-row local IDs in order, rows caller-owned
 * outputs and one ticket. All arrays and ticket must be disjoint from one
 * another and the pools. The caller publishes CPU writes before dispatch.
 * Layers must run 0..39 at constant row count per group. Outputs and ticket
 * stay untouched on failure. A partial read poisons the owner. */
int loyal_tile_stage(struct loyal_tile *t, unsigned layer, unsigned rows,
                     const uint32_t *ids, struct loyal_offsets *out, uint64_t *ticket);

/* Report retirement for this exact owner and ticket after the final reader,
 * including every split submission. Unknown retirement retains the ticket
 * and poisons reuse. Later confirmation permits destruction only. A ticket
 * identifies a transition, it does not establish hardware completion. */
int loyal_tile_retire(struct loyal_tile *t, uint64_t ticket, enum loyal_tile_wait wait);

/* Once the last prompt group has retired, return all but the original
 * eight transient slots to the permanent pool. Decode then requires one row. */
int loyal_tile_begin_decode(struct loyal_tile *t);
int loyal_tile_stats(const struct loyal_tile *t, struct loyal_tile_stats *out);
/* Returns -1 and leaves the handle intact while a ticket is outstanding. */
int loyal_tile_destroy(struct loyal_tile *t);
#endif
#endif
