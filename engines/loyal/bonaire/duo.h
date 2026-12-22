// SPDX-License-Identifier: GPL-3.0-only
#ifndef LOYAL_DUO_H
#define LOYAL_DUO_H
#include "executor.h"

/* Zip two serial causal graphs. Keep shared state ordered, duplicate only
 * scratch. Both scalar rows and combined projections use the original ABI
 * for state and tensor addresses. One retired fence supplies two routers. */
enum { DUO_STRIDE = (sizeof(struct loyal_work) + 15u) & ~15u };
static inline bool loyal_duo_fits(unsigned pos) {
    /* The SELECT boundary first appears at position MAX_IDS. Peel that
     * single crossing as a normal scalar step instead of padding the KV. */
    return pos < LOYAL_INDEX_CONTEXT - 1 && pos != LOYAL_INDEX_MAX_IDS - 1;
}
int loyal_duo_emit(const struct loyal_graph *g, unsigned pos, bool head, bnr_error *e);
int loyal_duo_begin(struct loyal_host *h, unsigned pos, const uint32_t ids[2],
                    struct loyal_input in[2]);
int loyal_duo_wait(struct loyal_host *h, enum loyal_phase phase, int layer, unsigned pos,
                   const struct loyal_output out[2], struct loyal_input in[2]);
int loyal_execute_duo(const struct loyal_execution *r, unsigned pos, const uint32_t ids[2],
                      bool head, bnr_error *e);
#ifdef LOYAL_TENTATIVE
/* One greedy proposal. Only the first *rows logits are committed. */
int loyal_verify_duo(const struct loyal_execution *r, unsigned pos, const uint32_t ids[2],
                     unsigned *rows, bnr_error *e);
#endif
#endif
