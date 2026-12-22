/* SPDX-License-Identifier: GPL-3.0-only */
#include "executor.h"
#include "buffer_ranges.h"
#ifdef LOYAL_PAIR
#include "duo.h"
#ifdef LOYAL_TENTATIVE
#include "tentative.h"
#include <math.h>
#endif
#endif

enum { LAYERS = 40, MAX_BOUNDARIES = LAYERS + LAYERS / 4 + 1 };

struct pass {
    const struct loyal_execution *run;
    unsigned position, boundary, layer, rows;
    bool plan, head, selected, finished, tentative;
    bne_stream stream;
    bne_stream_stats planned[MAX_BOUNDARIES];
};

static int reject(bnr_error *e, int status, const char *why) {
    if (e) {
        *e = (bnr_error){.status = status};
        snprintf(e->message, sizeof(e->message), "%s", why);
    }
    return status;
}

static bool idle(const bne_executor *x) {
    return !x->active && !x->poisoned && !x->fence.private_data;
}

static bool mapped(const struct loyal_arena *a, enum loyal_buffer id, enum bnr_usage usage,
                   enum bnr_domain domain, size_t alignment) {
    const bne_buffer *b = &a->buffers[id - 1];
    size_t i = a->first[id - 1];
    return b->id == (uint32_t)id && b->bo && !b->span && !b->offset &&
           b->bytes == loyal_graph_bytes(id, 0) && b->bo->size >= b->bytes &&
           b->bo->usage == usage && b->bo->domain == domain && b->bo->cpu &&
           (uintptr_t)b->bo->cpu % alignment == 0 && a->parts[id - 1] == 1 && i > 0 &&
           i < a->count - 2 && a->resources[i] == b->bo;
}

static bool ready(const struct loyal_execution *r) {
    const struct loyal_arena *a = r->arena;
    const bne_executor *x = &a->executor;
    if (!idle(x) || !x->device || !x->policy || !x->kernargs || !x->readback || !x->kernargs->cpu ||
        x->kernargs->usage != BNR_KERNARGS || !x->kernargs->size || !x->readback->cpu ||
        x->readback->usage != BNR_READBACK || x->readback->size < 24 ||
        x->table.buffers != a->buffers || x->table.count != LG_LAST || a->count < LG_LAST + 3 ||
        a->count > LG_BO_MAX || x->resources != a->resources || x->resource_count != a->count ||
        x->ib.words != a->ib || x->ib.capacity_dw != sizeof(a->ib) / sizeof(a->ib[0]) ||
        !a->resources[0] || a->resources[0] != loyal_bindings_code(r->bindings) ||
        x->kernargs != a->resources[a->count - 2] || x->readback != a->resources[a->count - 1] ||
        !mapped(a, LG_INPUT, BNR_WORKSPACE, BNR_GTT_USWC, _Alignof(struct loyal_input)) ||
        !mapped(a, LG_READ, BNR_READBACK, BNR_GTT_CACHED, _Alignof(struct loyal_output)) ||
        a->buffers[LG_READ - 1].bo == x->readback)
        return false;
    for (unsigned id = LG_SHARED; id <= LG_LAST; id++) {
        const bne_buffer *b = &a->buffers[id - 1];
        if (b->id != id || b->offset || (!!b->bo == !!b->span) || !loyal_buffer_fits(b) ||
            (id != LG_EXPERTS && b->bytes != loyal_graph_bytes(id, 0)))
            return false;
        for (unsigned j = LG_SHARED; j < id; ++j)
            if (loyal_buffer_overlap(&a->buffers[j - 1], b))
                return false;
    }
    size_t first = a->first[LG_EXPERTS - 1], parts = a->parts[LG_EXPERTS - 1];
    if (!parts || parts > LG_PARTS_MAX || !first || first >= a->count - 2 ||
        parts > a->count - 2 - first)
        return false;
    unsigned slots = 0;
    for (size_t j = 0; j < parts; ++j) {
        const bnr_bo *bo = a->resources[first + j];
        if (!bo || bo->usage != BNR_WEIGHTS || bo->domain != BNR_GTT_USWC || !bo->cpu ||
            bo->cpu != a->experts[j].base || !a->experts[j].slots || a->experts[j].slots > 256 ||
            (j + 1 < parts && a->experts[j].slots != 256) ||
            bo->size < a->experts[j].slots * LOYAL_SLOT_BYTES)
            return false;
        slots += (unsigned)a->experts[j].slots;
    }
    const bne_buffer *experts = &a->buffers[LG_EXPERTS - 1];
    return slots >= 8 && slots <= 1958 && experts->id == LG_EXPERTS && !experts->offset &&
           experts->bytes == loyal_graph_bytes(LG_EXPERTS, slots) &&
           (parts == 1 ? experts->bo == a->resources[first] && !experts->span
                       : experts->span && !experts->bo) &&
           loyal_host_matches_experts(r->host, a->experts, parts);
}

static int emit(void *ctx, const bne_call *call, bnr_error *e) {
    struct pass *p = ctx;
    const struct loyal_execution *r = p->run;
    if (p->finished || p->boundary >= MAX_BOUNDARIES || call->position < p->position ||
        !call->position_count || call->position_count > p->rows ||
        call->position - p->position > p->rows - call->position_count)
        return reject(e, BNR_GATE_FAILED, "unexpected Pups stream position");
    if (!p->stream.current_calls) {
        bne_stream_options options = {r->max_submission_ns, r->wait_timeout_ns, p->head ? 0 : p->rows, 0};
        int rc = bne_stream_init(&p->stream, &r->arena->executor, r->cost, &options, p->plan, e);
        if (rc)
            return rc;
    }
    return bne_stream_emit(&p->stream, call, e);
}

/* No mapped write before begin or between an accepted submission and its
 * successful wait. The stream adapter acquires read visibility on retirement. */
static int write_begin(struct loyal_arena *a, bool route, bnr_error *e) {
    int rc = bnr_bo_cpu_write_begin(a->buffers[LG_INPUT - 1].bo, e);
    if (route)
        for (size_t i = 0; !rc && i < a->parts[LG_EXPERTS - 1]; ++i)
            rc = bnr_bo_cpu_write_begin(a->resources[a->first[LG_EXPERTS - 1] + i], e);
    return rc;
}

static bool matches(const bne_stream_stats *a, const bne_stream_stats *b) {
    return a->calls == b->calls && a->submissions == b->submissions &&
           a->estimated_ns == b->estimated_ns && a->max_submission_ns == b->max_submission_ns;
}

static int boundary(void *ctx, enum loyal_phase phase, int layer, unsigned pos, bnr_error *e) {
    struct pass *p = ctx;
    const struct loyal_execution *r = p->run;
    struct loyal_arena *a = r->arena;
    bool sparse = pos >= LOYAL_INDEX_MAX_IDS && p->layer % 4 == 3;
    enum loyal_phase expected =
        p->layer == LAYERS ? LG_FINISH : (sparse && !p->selected ? LG_SELECT : LG_ROUTE);
    if (p->finished || p->boundary >= MAX_BOUNDARIES || pos != p->position ||
        layer != (int)p->layer || phase != expected || !p->stream.current_calls)
        return reject(e, BNR_GATE_FAILED, "unexpected Pups graph boundary");
    p->stream.options.completed_tokens = p->head && phase == LG_FINISH ? p->rows : 0;
    struct loyal_timing *t = p->plan ? NULL : r->timing;
    uint64_t start = t ? t->clock_ns() : 0;
    int rc = bne_stream_finish(&p->stream, e);
    if (t)
        t->finish += t->clock_ns() - start;
    if (rc)
        return rc;
    if (!p->stream.finished || !p->stream.stats.submissions || !idle(&a->executor))
        return reject(e, BNR_INFRA, "Pups boundary did not retire");
    bne_stream_stats *plan = &p->planned[p->boundary++];
    if (p->plan) {
        *plan = p->stream.stats;
    } else {
        if (!matches(plan, &p->stream.stats))
            return reject(e, BNR_GATE_FAILED, "Pups execution differed from its qualified plan");
        if (phase != LG_FINISH) {
            rc = write_begin(a, phase == LG_ROUTE, e);
            if (rc)
                return rc;
        }
        if (t)
            start = t->clock_ns();
        const struct loyal_output *out = a->buffers[LG_READ - 1].bo->cpu;
        struct loyal_input *in = a->buffers[LG_INPUT - 1].bo->cpu;
#ifdef LOYAL_PAIR
        if (p->rows == 2)
            rc = loyal_duo_wait(r->host, phase, layer, pos, out, in);
        else
#endif
            rc = loyal_host_after_wait(r->host, phase, layer, pos, out, in);
        if (t)
            t->route += t->clock_ns() - start;
        if (phase != LG_FINISH)
            bnr_cpu_write_complete();
        if (rc)
            return reject(e, BNR_GATE_FAILED, "Pups host rejected retired boundary");
    }
    p->selected = phase == LG_SELECT;
    if (phase == LG_ROUTE)
        ++p->layer;
    p->finished = phase == LG_FINISH;
    return 0;
}

static int walk(struct pass *p, bnr_error *e) {
    struct loyal_graph graph = {p->run->bindings, {emit, p}, boundary, p};
    int rc;
#ifdef LOYAL_PAIR
#ifdef LOYAL_TENTATIVE
    if (p->tentative)
        rc = loyal_tentative_emit(&graph, p->position, e);
    else
#endif
    if (p->rows == 2)
        rc = loyal_duo_emit(&graph, p->position, p->head, e);
    else
#endif
        rc = loyal_graph_emit(&graph, p->position, p->head, e);
    if (rc)
        return rc;
    if (!p->finished || p->layer != LAYERS || p->stream.current_calls)
        return reject(e, BNR_GATE_FAILED, "incomplete Pups graph");
    return 0;
}

#ifdef LOYAL_TENTATIVE
#include "verify_commit.inc"
#endif
static int execute_rows(const struct loyal_execution *r, unsigned pos, const uint32_t *ids,
                        unsigned rows, bool head, unsigned *take, bnr_error *e) {
    if (!r || !r->arena || !r->host || !r->bindings || !r->session || !r->cost || !r->qualify ||
        !r->cost->estimate || (r->timing && !r->timing->clock_ns))
        return reject(e, BNR_UNSUPPORTED, "Pups requires a qualified caller and cost profile");
    bne_session *session = r->session;
    if (session->context_cap != LOYAL_INDEX_CONTEXT ||
        session->state_bytes < sizeof(struct loyal_graph_state) || session->committed != pos ||
        pos > LOYAL_INDEX_CONTEXT - rows || !ids || ids[0] >= 248320 ||
        (rows == 2 && ids[1] >= 248320) || session->in_flight || session->pending ||
        session->poisoned || !ready(r))
        return reject(e, BNR_GATE_FAILED, "Pups arena, ownership or session mismatch");
    int rc = 0;
    for (unsigned j = 0; j < rows && !rc; j++)
        rc = r->qualify(r->ctx, r, pos + j, head, e);
    if (rc)
        return rc;
    struct pass p = {.run = r, .position = pos, .rows = rows, .plan = true, .head = head,
                     .tentative = take != NULL};
    struct loyal_timing *t = r->timing;
    if (t)
        t->route = t->finish = 0;
    uint64_t start = t ? t->clock_ns() : 0;
    rc = walk(&p, e);
#ifdef LOYAL_TENTATIVE
    bne_stream_stats journal = {0};
    if (!rc && take) rc = journal_walk(&p, &journal, e);
#endif
    if (t)
        t->plan = t->clock_ns() - start;
    if (rc)
        return rc;
    for (unsigned j = 0; j < rows && !rc; j++)
        rc = r->qualify(r->ctx, r, pos + j, head, e);
    if (rc)
        return rc;
    if (!ready(r))
        return reject(e, BNR_GATE_FAILED, "Pups ownership changed during preflight");
    rc = bne_session_begin(session, pos, rows, e);
    if (rc)
        return rc;
    struct loyal_arena *a = r->arena;
#ifdef LOYAL_TENTATIVE
    if (take && loyal_host_tentative_arm(r->host, pos))
        rc = reject(e, BNR_GATE_FAILED, "Pups host refused journal");
#endif
    if (!rc) rc = write_begin(a, false, e);
    if (!rc) {
        if (t)
            start = t->clock_ns();
        struct loyal_input *in = a->buffers[LG_INPUT - 1].bo->cpu;
#ifdef LOYAL_PAIR
        if (rows == 2)
            rc = loyal_duo_begin(r->host, pos, ids, in);
        else
#endif
            rc = loyal_host_begin(r->host, pos, ids[0], in);
        if (t)
            t->input = t->clock_ns() - start;
        bnr_cpu_write_complete();
        if (rc)
            rc = reject(e, BNR_GATE_FAILED, "Pups host rejected input");
    }
    if (!rc) {
        p.plan = p.finished = p.selected = false;
        p.layer = p.boundary = 0;
        p.stream = (bne_stream){0};
        rc = walk(&p, e);
    }
#ifdef LOYAL_TENTATIVE
    if (!rc && take) rc = resolve_journal(&p, ids[1], take, &journal, e);
#endif
    if (!rc)
        rc = bne_session_commit(session, 0, e);
    if (!rc)
        return 0;

    /* Host history can change before the first dispatch. Never roll back
     * only the GPU frontier. A retained fence leaves pending ownership
     * untouched, even if submission or wait returned an error. */
    loyal_host_poison(r->host);
    session->poisoned = true;
    if (!a->executor.fence.private_data) {
        bnr_error cleanup = {0};
        int discard = bne_executor_discard(&a->executor, &cleanup);
        if (session->in_flight)
            (void)bne_session_commit(session, rc, NULL);
        if (discard) {
            if (e)
                *e = cleanup;
            return discard;
        }
    }
    return rc;
}

int loyal_execute_one(const struct loyal_execution *r, unsigned pos, uint32_t token, bool head,
                      bnr_error *e) {
    return execute_rows(r, pos, &token, 1, head, NULL, e);
}
#ifdef LOYAL_PAIR
int loyal_execute_duo(const struct loyal_execution *r, unsigned pos, const uint32_t ids[2], bool head,
                      bnr_error *e) {
    if (!loyal_duo_fits(pos))
        return reject(e, BNR_GATE_FAILED, "Pups pair crosses sparse boundary or context");
    return execute_rows(r, pos, ids, 2, head, NULL, e);
}
#endif

#ifdef LOYAL_TENTATIVE
int loyal_verify_duo(const struct loyal_execution *r, unsigned pos, const uint32_t ids[2],
                     unsigned *rows, bnr_error *e) {
    if (rows) *rows = 0;
    if (!rows || !loyal_duo_fits(pos))
        return reject(e, BNR_GATE_FAILED, "Pups unavailable tentative window");
    unsigned accepted = 0;
    int rc = execute_rows(r, pos, ids, 2, true, &accepted, e);
    *rows = rc ? 0 : accepted;
    return rc;
}
#endif
