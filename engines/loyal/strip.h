/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef BONAIRE_LOYAL_STRIP_H
#define BONAIRE_LOYAL_STRIP_H
#include "cache.h"

struct loyal_strip;
struct loyal_strip_work {
    uint64_t ticket;
    unsigned count, last;
    uint32_t id[16], gate_up[16][4], down[16][4];
    /* Each occurrence has original row*8 + router rank. Only entries from
     * start[i] up to, excluding, start[i+1] consume expert i. */
    uint16_t start[17], occurrence[256*8];
};

enum loyal_strip_status {
    LOYAL_STRIP_UNKNOWN, /* retain every allocation, poison further work */
    LOYAL_STRIP_OK,      /* all readers retired successfully */
    LOYAL_STRIP_FAILED   /* all readers retired, result invalid */
};

/* Experimental owner, one caller. Same mapping, verification, lifetime and
 * disjointness contract as loyal_cache_create_spans + write_only age 128. */
struct loyal_strip *loyal_strip_create(const struct loyal_mapping *parts, size_t count,
                                        void *host, size_t bytes, loyal_read_fn read_slot,
                                        loyal_many_fn many, void *ctx);
/* Optional. Call once after creation, before beginning any work. The
 * first tile of 3..256 prompt rows uses rank and recency to place the
 * unchanged expert set. A shorter first tile keeps ordinary admission.
 * No generated tokens or later tiles contribute to that decision. */
int loyal_strip_enable_tail(struct loyal_strip *);
/* Layer 0..39 in order. Supply all already-routed IDs (rows*8, rows 1..256)
 * in token order. Keep the same rows through layer 39. Input copied. */
int loyal_strip_begin(struct loyal_strip *, unsigned layer, unsigned rows, const uint32_t *ids);
/* Stage up to 16 distinct experts. Publish CPU writes before dispatch and
 * retire every reader before another call. Each result must be scattered to
 * its original row and rank. Apply the mixture only after the final strip.
 * A failed read leaves out untouched and poisons this owner. Discard the
 * entire partial layer. No promise of rollback for already retired strips. */
int loyal_strip_next(struct loyal_strip *, struct loyal_strip_work *out);
/* Exact ticket required. Unknown retirement retains all storage until later
 * confirmation, after which only destruction is legal. No hardware wait here. */
int loyal_strip_retire(struct loyal_strip *, uint64_t ticket, enum loyal_strip_status);
int loyal_strip_stats(const struct loyal_strip *, struct loyal_transfers *out);
/* Returns -1 without freeing while any ticket remains outstanding. */
int loyal_strip_destroy(struct loyal_strip *);
#endif
