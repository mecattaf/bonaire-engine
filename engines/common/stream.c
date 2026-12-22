/* SPDX-License-Identifier: GPL-3.0-only */
#include "stream.h"
#include "engine_internal.h"
#include <string.h>
/* Conservative accounting above current PM4 begin/dispatch/finish extents.
 * Actual PM4 emission still checks every bound; no packets are emitted here. */
enum { BEGIN_WORDS = 64, CALL_WORDS = 64, END_WORDS = 64 };
static int failure(bnr_error *e, int status, const char *message) {
    if (e) {
        memset(e, 0, sizeof(*e));
        e->status = status;
        snprintf(e->message, sizeof(e->message), "%s", message);
    }
    return status;
}
static bool hash_valid(const char *s) {
    if (!s || strlen(s) != 64)
        return false;
    for (unsigned i = 0; i < 64; ++i)
        if (!((s[i] >= '0' && s[i] <= '9') || (s[i] >= 'a' && s[i] <= 'f')))
            return false;
    return true;
}
int bne_stream_init(bne_stream *s, bne_executor *x, const bne_cost_profile *profile,
                    const bne_stream_options *o, bool plan, bnr_error *e) {
    if (!s || !x || !profile || !profile->estimate || !hash_valid(profile->sha256) || !o ||
        !o->max_submission_ns || o->max_submission_ns > UINT64_C(500000000) ||
        !profile->submission_overhead_ns ||
        profile->submission_overhead_ns >= o->max_submission_ns || !o->wait_timeout_ns ||
        o->wait_timeout_ns > UINT64_C(2000000000) || o->completed_tokens > 10 || !x->kernargs ||
        x->active || x->fence.private_data || x->poisoned ||
        x->ib.capacity_dw < BEGIN_WORDS + CALL_WORDS + END_WORDS)
        return failure(e, 30, "stream requires an idle executor and pinned bounded cost profile");
    *s = (bne_stream){.executor = x,
                      .profile = *profile,
                      .options = *o,
                      .plan_only = plan,
                      .current_words = BEGIN_WORDS,
                      .current_ns = profile->submission_overhead_ns};
    return 0;
}
static int drain(bne_stream *s, bool final, bnr_error *e) {
    if (!s->current_calls)
        return failure(e, 10, "empty stream submission");
    int rc = 0;
    if (!s->plan_only) {
        rc = bne_executor_submit(s->executor, final ? s->options.completed_tokens : 0,
                                 s->options.prefill_tokens, s->current_ns, e);
        /* A retained fence means the driver may have accepted work even when
         * submission reported an error. Preserve that evidence for the owner. */
        if (!rc || s->executor->fence.private_data)
            ++s->stats.submissions;
        if (!rc)
            rc = bne_executor_wait(s->executor, s->options.wait_timeout_ns, e);
    } else
        ++s->stats.submissions;
    if (rc)
        return rc;
    if (s->current_ns > s->stats.max_submission_ns)
        s->stats.max_submission_ns = s->current_ns;
    s->current_calls = 0;
    s->current_ns = s->profile.submission_overhead_ns;
    s->current_args = 0;
    s->current_words = BEGIN_WORDS;
    return 0;
}
int bne_stream_emit(void *userdata, const bne_call *call, bnr_error *e) {
    bne_stream *s = userdata;
    if (!s || !s->executor || s->finished)
        return failure(e, 20, "stream is uninitialized or finished");
    unsigned char packed[BNE_MAX_KERNARG_BYTES];
    size_t bytes;
    int rc = bne_call_pack(call, bne_resolve_buffer, &s->executor->table, packed, sizeof(packed),
                           &bytes, e);
    if (rc)
        return rc;
    if (call->kernel->device.kernarg_size != bytes ||
        memcmp(call->local, call->kernel->device.local, sizeof(call->local)))
        return failure(e, 10, "stream call differs from compiled ABI");
    if (s->plan_only) {
        uint32_t words[128];
        bnr_pm4 check;
        bnr_pm4_init(&check, words, 128);
        rc = bnr_pm4_begin(&check, s->executor->readback->gpu_va, e);
        if (!rc)
            rc = bnr_pm4_dispatch(&check, &call->kernel->device, s->executor->kernargs->gpu_va,
                                  call->groups, e);
        if (!rc)
            rc = bnr_pm4_finish(&check, s->executor->readback->gpu_va + 8,
                                s->executor->readback->gpu_va + 16, 0x600df00d, e);
        if (rc)
            return rc;
    }
    uint64_t cost = 0;
    const struct bne_packed_estimator *fast = s->executor->packed_estimator;
    bool reuse = fast && fast->regular == s->profile.estimate && fast->packed;
    rc = reuse ? fast->packed(s->profile.userdata, s->executor, call, packed, bytes, &cost, e)
               : s->profile.estimate(s->profile.userdata, call, &cost, e);
    if (rc)
        return rc;
    if (!cost || cost > s->options.max_submission_ns - s->profile.submission_overhead_ns)
        return failure(e, 30, "kernel lacks a qualified cost within the submission cap");
    uint64_t added = cost + (!s->current_calls ? s->profile.submission_overhead_ns : 0);
    if (UINT64_MAX - s->stats.estimated_ns < added)
        return failure(e, 10, "stream cost sum overflow");
    if (bytes > s->executor->kernargs->size)
        return failure(e, 30, "single call exceeds stream kernarg allocation");
    size_t offset = (s->current_args + 63) & ~(size_t)63;
    if (s->current_calls &&
        (cost > s->options.max_submission_ns - s->current_ns ||
         offset > s->executor->kernargs->size || bytes > s->executor->kernargs->size - offset ||
         CALL_WORDS + END_WORDS > s->executor->ib.capacity_dw - s->current_words)) {
        rc = drain(s, false, e);
        if (rc)
            return rc;
        /* A policy or lease callback may have run. Resolve again and
         * require that the validated identity still names these bytes. */
        if (reuse && !s->plan_only) {
            unsigned char current[BNE_MAX_KERNARG_BYTES];
            size_t n;
            rc = bne_call_pack(call, bne_resolve_buffer, &s->executor->table, current,
                               sizeof(current), &n, e);
            if (rc)
                return rc;
            if (n != bytes || memcmp(current, packed, n))
                return failure(e, BNR_GATE_FAILED, "argument binding changed during drain");
        }
        offset = 0;
        added = cost + s->profile.submission_overhead_ns;
        if (UINT64_MAX - s->stats.estimated_ns < added)
            return failure(e, 10, "stream cost sum overflow at submission boundary");
    }
    if (!s->plan_only) {
        if (!s->current_calls) {
            rc = bne_executor_begin(s->executor, e);
            if (rc)
                return rc;
        }
        rc = reuse ? bne_append_packed(s->executor, call, packed, bytes, e)
                   : bne_executor_emit(s->executor, call, e);
        if (rc)
            return rc;
    }
    ++s->current_calls;
    ++s->stats.calls;
    s->current_ns += cost;
    s->stats.estimated_ns += added;
    s->current_args = offset + bytes;
    s->current_words += CALL_WORDS;
    return 0;
}
int bne_stream_finish(bne_stream *s, bnr_error *e) {
    if (!s || !s->executor || s->finished || !s->current_calls)
        return failure(e, 10, "stream has no unfinished calls");
    int rc = drain(s, true, e);
    if (!rc)
        s->finished = true;
    return rc;
}
