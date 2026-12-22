/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef BONAIRE_ENGINE_STREAM_H
#define BONAIRE_ENGINE_STREAM_H
#include "engine.h"
/* The profile owner must match device, placement, clocks, kernel resources and
 * call geometry. Missing measurements must return unsupported, never guess.
 * Synthetic profiles are useful only with the recording/mock backends. */
typedef int (*bne_cost_fn)(void *userdata, const bne_call *call, uint64_t *upper_bound_ns,
                           bnr_error *error);
/* Only for estimators that cannot mutate calls, bindings, or executor state.
 * The stream supplies its own freshly validated bytes for this call alone.
 * The callback must enforce the same identity and bounds as its regular entry. */
struct bne_packed_estimator {
    bne_cost_fn regular;
    int (*packed)(void *userdata, const bne_executor *executor, const bne_call *call,
                  const unsigned char *args, size_t bytes, uint64_t *upper_bound_ns,
                  bnr_error *error);
};
typedef struct {
    const char *sha256;
    bne_cost_fn estimate;
    void *userdata;
    uint64_t submission_overhead_ns; /* Qualified upper bound for begin/EOP/queue cost. */
} bne_cost_profile;
typedef struct {
    uint64_t max_submission_ns, wait_timeout_ns;
    uint32_t prefill_tokens, completed_tokens;
} bne_stream_options;
typedef struct {
    uint64_t calls, submissions, estimated_ns, max_submission_ns;
} bne_stream_stats;
typedef struct {
    bne_executor *executor;
    bne_cost_profile profile;
    bne_stream_options options;
    bne_stream_stats stats;
    uint64_t current_ns, current_calls;
    size_t current_args, current_words;
    bool plan_only, finished;
} bne_stream;
/* A plan-only pass validates the same call/geometry/cost limits without writing
 * BOs or submitting work. A real stream preserves call order and waits before
 * reusing the IB/kernargs. Intermediate submissions complete zero output tokens;
 * the final submission owns options.completed_tokens (at most ten). */
int bne_stream_init(bne_stream *stream, bne_executor *executor, const bne_cost_profile *profile,
                    const bne_stream_options *options, bool plan_only, bnr_error *error);
int bne_stream_emit(void *stream, const bne_call *call, bnr_error *error);
int bne_stream_finish(bne_stream *stream, bnr_error *error);
#endif
