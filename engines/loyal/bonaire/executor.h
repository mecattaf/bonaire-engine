/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef BONAIRE_LOYAL_EXECUTOR_H
#define BONAIRE_LOYAL_EXECUTOR_H

#include "arena.h"
#include "host.h"
#include "stream.h"

struct loyal_execution;
/* The session owner alone can verify the exact package, loaded weights,
 * visibility receipts, state identity, device, placement, clocks, qualified
 * per-shape cost table and current lease. No implementation is supplied.
 * Read-only, fail closed. Keep all bindings and profile immutable throughout
 * both passes of a call. Device policy checks still run per submission. */
typedef int (*loyal_qualification)(void *ctx, const struct loyal_execution *execution,
                                   unsigned position, bool head, bnr_error *error);

/* Optional owner-thread timings for a single position. Route includes
 * the verified bank reads. Finish includes final submission and retirement
 * at each boundary. No timing is used for admission or cost estimates. */
struct loyal_timing {
    uint64_t (*clock_ns)(void);
    uint64_t plan, input, route, finish;
};

struct loyal_execution {
    struct loyal_arena *arena;
    struct loyal_host *host;
    const loyal_bindings *bindings;
    bne_session *session;
    const bne_cost_profile *cost;
    uint64_t max_submission_ns, wait_timeout_ns;
    loyal_qualification qualify;
    void *ctx;
    struct loyal_timing *timing;
};

/* One caller, one already qualified live session. head=false is one prefill
 * position with no output. head=true requests logits and accounts one output
 * on the final submission. On success LG_READ.logits belongs to the owner
 * until the next call. A retained fence always retains the entire arena.
 * A failure after beginning a state transition poisons the host and session.
 * No construction, reset, fence recovery, sampling, or device discovery. */
int loyal_execute_one(const struct loyal_execution *execution, unsigned position, uint32_t token,
                      bool head, bnr_error *error);
#endif
