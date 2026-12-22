/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef BONAIRE_LOYAL_TENTATIVE_H
#define BONAIRE_LOYAL_TENTATIVE_H
#include "duo.h"

/* Append this many bytes to LG_WORK after the two ordinary DUO_STRIDE
 * rows. One journal, one owner, one outstanding tentative step. */
uint64_t loyal_tentative_bytes(void);

/* Both rows get complete logits. Row 0 mutates the recurrent state. Row
 * 1 reads it and saves its own convolution inputs, delta QKV and params.
 * Both rows append KV. The owner must retain the row 0 host/index frontier.
 * This is emission only. Preserve the normal preflight and fence checks. */
int loyal_tentative_emit(const struct loyal_graph *g, unsigned first_pos, bnr_error *e);

/* After retirement, immediately accept with this stream, or on rejection
 * discard the journal and restore row 0's host/index/session frontier. No
 * intervening graph, stale journal, or repeated commit is valid. These
 * 61 calls use first_pos+1, with no boundaries. Finish and wait explicitly.
 * The caller owns transaction identity, poisoning and retirement. */
int loyal_tentative_commit(const struct loyal_graph *g, unsigned first_pos, bnr_error *e);
#endif
