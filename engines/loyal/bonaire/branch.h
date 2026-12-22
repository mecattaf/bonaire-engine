/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef BONAIRE_LOYAL_BRANCH_H
#define BONAIRE_LOYAL_BRANCH_H
#include "executor.h"

/* One immutable execution owner, one branch at a time, no concurrent use.
 * Allocate after calibration and session initialization. Charge these GPU
 * bytes in addition to the model arena and all existing reserves. Keep the
 * entire run and device alive until close, including any failed open that
 * returns nonnull ownership. The owner must close before reset or teardown. */
struct loyal_branch;
uint64_t loyal_branch_gtt_bytes(void);
int loyal_branch_open(const struct loyal_execution *run, const char *kernels_dir,
                      struct loyal_branch **out, bnr_error *error);
/* Save only between committed positions with no queued input. Accept retains
 * every speculative step. Restore discards every step. A partial acceptance
 * requires replay from the mark. Do not reuse stale logits after restore.
 * Failure invalidates speculation. Never reset through a retained fence. */
int loyal_branch_save(struct loyal_branch *branch, bnr_error *error);
int loyal_branch_restore(struct loyal_branch *branch, bnr_error *error);
int loyal_branch_accept(struct loyal_branch *branch, bnr_error *error);
int loyal_branch_retire(struct loyal_branch *branch, uint64_t timeout_ns, bnr_error *error);
int loyal_branch_close(struct loyal_branch *branch, bnr_error *error);
#endif
