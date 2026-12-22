/* SPDX-License-Identifier: GPL-3.0-only */
/* Standalone CPU test. No stream.c, device library, PM4 encoder, lease or cost
 * profile is linked. The sentinel below cannot pass real stream admission. */
#include "executor.h"
#include "manifest.h"
#include <stdlib.h>
#include <string.h>

#define CHECK(x)                                                                                   \
    do {                                                                                           \
        if (!(x)) {                                                                                \
            fprintf(stderr, "line %d: %s\n", __LINE__, #x);                                        \
            exit(1);                                                                               \
        }                                                                                          \
    } while (0)
#define COUNT(x) (sizeof(x) / sizeof((x)[0]))

enum fault {
    OK,
    DENY,
    REVOKE,
    PLAN_REJECT,
    BEGIN_REJECT,
    EMIT_REJECT,
    WAIT_REJECT,
    STALE_FENCE,
    EXEC_POISON,
    DRIFT,
    WRITE_REJECT,
    HOST_REJECT,
    LATE_FENCE,
    FINISH_REJECT,
    REMAP_AFTER_PLAN
};

struct loyal_host {
    unsigned begin, routes, selects, finishes;
    bool poisoned;
    size_t count;
    struct loyal_mapping parts[LG_PARTS_MAX];
};
struct loyal_bindings {
    bne_kernel slot;
};
static struct fixture {
    enum fault fault;
    struct loyal_execution run;
    struct loyal_arena arena;
    struct loyal_host host;
    struct loyal_bindings bindings;
    bne_session session;
    bnr_bo resources[LG_BO_MAX];
    struct loyal_input input;
    struct loyal_output output;
    unsigned pos, qualified, calls, planned, boundaries, retired, outputs, writes, expert_writes,
        barriers;
    bool head;
} f;

/* Only schema metadata is needed by graph.c and bne_call_size. */
const bne_kernel *loyal_bindings_find(const loyal_bindings *b, const char *name) {
    CHECK(b == &f.bindings);
    for (size_t i = 0; i < COUNT(loyal_pins); ++i) {
        const struct loyal_kernel_pin *p = loyal_pins + i;
        if (strcmp(name, p->symbol))
            continue;
        bne_kernel *k = &f.bindings.slot;
        strcpy(k->symbol, p->symbol);
        strcpy(k->argument_spec, p->spec);
        k->device.local[0] = p->threads;
        return k;
    }
    return NULL;
}
bnr_bo *loyal_bindings_code(const loyal_bindings *b) {
    CHECK(b == &f.bindings);
    return f.resources;
}
int loyal_bindings_validate(const loyal_bindings *b, const bne_call *call, bnr_error *e) {
    size_t size;
    CHECK(b == &f.bindings && call->kernel == &f.bindings.slot);
    return bne_call_size(call, &size, e);
}

static int forbidden_policy(void *ctx, bne_submission_policy *p, bnr_error *e) {
    (void)ctx;
    (void)p;
    (void)e;
    CHECK(0);
    return BNR_UNSUPPORTED;
}
static int unavailable(void *ctx, const bne_call *call, uint64_t *ns, bnr_error *e) {
    (void)ctx;
    (void)call;
    (void)ns;
    (void)e;
    return BNR_UNSUPPORTED;
}
static const bne_cost_profile sentinel = {.estimate = unavailable};

static int qualify(void *ctx, const struct loyal_execution *run, unsigned pos, bool head,
                   bnr_error *e) {
    (void)e;
    CHECK(ctx == &f && run == &f.run && pos == f.pos && head == f.head);
    CHECK(!f.host.begin && !f.writes && !f.session.in_flight);
    ++f.qualified;
    if (f.fault == REMAP_AFTER_PLAN && f.qualified == 2) {
        /* Model a stale host binding. All arena BO checks still succeed. */
        f.host.parts[1].base = &f;
    }
    if (f.fault == DENY || (f.fault == REVOKE && f.qualified == 2))
        return BNR_UNSUPPORTED;
    return 0;
}

int bne_stream_init(bne_stream *s, bne_executor *x, const bne_cost_profile *cost,
                    const bne_stream_options *options, bool plan, bnr_error *e) {
    (void)e;
    CHECK(x == &f.arena.executor && cost == &sentinel && !cost->sha256 &&
          !cost->submission_overhead_ns);
    CHECK(!x->active && !x->fence.private_data && !x->poisoned);
    CHECK(plan ? f.qualified == 1 && !f.host.begin : f.qualified == 2 && f.host.begin == 1);
    CHECK(options->prefill_tokens == !f.head && !options->completed_tokens);
    CHECK(options->max_submission_ns == f.run.max_submission_ns &&
          options->wait_timeout_ns == f.run.wait_timeout_ns);
    *s = (bne_stream){.executor = x, .options = *options, .plan_only = plan};
    return 0;
}
int bne_stream_emit(void *ctx, const bne_call *c, bnr_error *e) {
    (void)e;
    bne_stream *s = ctx;
    CHECK(!s->finished && c->position == f.pos && c->position_count == 1);
    if (s->plan_only) {
        CHECK(!f.writes && !f.session.in_flight);
        ++f.planned;
        if (f.fault == PLAN_REJECT && !strcmp(c->kernel->symbol, "loyal_u8_mv") && c->layer == 40)
            return BNR_UNSUPPORTED;
    } else {
        CHECK(f.session.in_flight && f.session.pending == 1 && f.session.committed == f.pos);
        CHECK(!s->executor->fence.private_data);
        s->executor->active = true;
        ++f.calls;
        if (f.fault == EMIT_REJECT)
            return BNR_GOVERNOR_STOP;
    }
    ++s->current_calls;
    ++s->stats.calls;
    return 0;
}

int bne_stream_finish(bne_stream *s, bnr_error *e) {
    (void)e;
    CHECK(!s->finished && s->current_calls);
    unsigned total = f.pos >= LOYAL_INDEX_MAX_IDS ? 51 : 41;
    if (s->plan_only) {
        ++f.boundaries;
        CHECK(s->options.completed_tokens == (f.head && f.boundaries == total));
    } else {
        CHECK(f.boundaries == total && s->executor->active);
        s->executor->active = false;
        if (f.fault == WAIT_REJECT || f.fault == STALE_FENCE ||
            (f.fault == LATE_FENCE && f.retired == 20)) {
            s->executor->fence.private_data = &f;
            if (f.fault == WAIT_REJECT || f.fault == LATE_FENCE)
                return BNR_INFRA;
        }
        if (f.fault == EXEC_POISON)
            s->executor->poisoned = true;
        if (f.fault == DRIFT)
            ++s->stats.calls;
        ++f.retired;
        CHECK(s->options.completed_tokens == (f.head && f.retired == total));
        f.outputs += s->options.completed_tokens;
    }
    s->stats.submissions = 1;
    s->current_calls = 0;
    s->finished = true;
    return 0;
}

static void check_idle(void) {
    bne_executor *x = &f.arena.executor;
    CHECK(!x->active && !x->poisoned && !x->fence.private_data && f.session.in_flight);
}
int bnr_bo_cpu_write_begin(bnr_bo *bo, bnr_error *e) {
    (void)e;
    check_idle();
    if (bo == f.arena.buffers[LG_INPUT - 1].bo)
        ++f.writes;
    else {
        CHECK(bo->usage == BNR_WEIGHTS);
        ++f.expert_writes;
        if (f.fault == WRITE_REJECT)
            return BNR_INFRA;
    }
    return 0;
}
void bnr_cpu_write_complete(void) {
    check_idle();
    ++f.barriers;
}
int loyal_host_matches_experts(const struct loyal_host *h,
                               const struct loyal_mapping *parts, size_t count) {
    if (h->count != count)
        return 0;
    for (size_t i = 0; i < count; ++i)
        if (h->parts[i].base != parts[i].base || h->parts[i].slots != parts[i].slots)
            return 0;
    return 1;
}
int loyal_host_begin(struct loyal_host *h, unsigned pos, uint32_t token, struct loyal_input *in) {
    check_idle();
    CHECK(h == &f.host && !h->begin && in == &f.input && pos == f.pos && token == 42);
    CHECK(f.writes == 1 && !f.retired);
    ++h->begin;
    return f.fault == BEGIN_REJECT ? -1 : 0;
}
void loyal_host_poison(struct loyal_host *h) {
    CHECK(h == &f.host);
    h->poisoned = true;
}
int loyal_host_after_wait(struct loyal_host *h, enum loyal_phase phase, int layer, unsigned pos,
                          const struct loyal_output *out, struct loyal_input *in) {
    check_idle();
    CHECK(h == &f.host && h->begin && out == &f.output && in == &f.input && pos == f.pos);
    CHECK(f.retired == h->routes + h->selects + 1 && layer == (int)h->routes);
    if (phase == LG_FINISH) {
        CHECK(layer == 40 && f.writes == f.barriers);
        ++h->finishes;
        if (f.fault == FINISH_REJECT)
            return -1;
    } else if (phase == LG_SELECT) {
        CHECK(layer % 4 == 3 && pos >= LOYAL_INDEX_MAX_IDS);
        ++h->selects;
    } else {
        CHECK(phase == LG_ROUTE && f.expert_writes == 2 * (h->routes + 1));
        ++h->routes;
    }
    return f.fault == HOST_REJECT ? -1 : 0;
}

static void setup(unsigned pos, bool head, enum fault fault) {
    memset(&f, 0, sizeof(f));
    f.pos = pos;
    f.head = head;
    f.fault = fault;
    /* A real bundle digest serves as opaque CPU test identity only. */
    CHECK(!bne_session_init(&f.session, loyal_bundles[0].sha256, LOYAL_INDEX_CONTEXT,
                            sizeof(struct loyal_graph_state), NULL));
    f.session.committed = pos;
    struct loyal_arena *a = &f.arena;
    a->count = LG_LAST + 4;
    for (size_t i = 0; i < a->count; i++)
        a->resources[i] = &f.resources[i];
    for (unsigned id = LG_SHARED; id <= LG_LAST; id++) {
        unsigned i = id + (id > LG_EXPERTS);
        bnr_bo *bo = a->resources[i];
        a->first[id - 1] = i;
        a->parts[id - 1] = 1;
        a->buffers[id - 1] = (bne_buffer){.id = id, .bytes = loyal_graph_bytes(id, 264), .bo = bo};
        bo->size = a->buffers[id - 1].bytes;
        if (id == LG_INPUT) {
            bo->cpu = &f.input;
            bo->domain = BNR_GTT_USWC;
            bo->usage = BNR_WORKSPACE;
        } else if (id == LG_READ) {
            bo->cpu = &f.output;
            bo->domain = BNR_GTT_CACHED;
            bo->usage = BNR_READBACK;
        } else if (id == LG_EXPERTS) {
            a->parts[id - 1] = 2;
            a->buffers[id - 1].bo = NULL;
            a->buffers[id - 1].span = (bnr_va_span *)(void *)a;
            for (unsigned j = 0; j < 2; j++) {
                bnr_bo *part = a->resources[i + j];
                part->cpu = part;
                part->domain = BNR_GTT_USWC;
                part->usage = BNR_WEIGHTS;
                a->experts[j] = (struct loyal_mapping){part->cpu, j ? 8u : 256u};
                part->size = a->experts[j].slots * LOYAL_SLOT_BYTES;
            }
        }
    }
    f.host.count = a->parts[LG_EXPERTS - 1];
    memcpy(f.host.parts, a->experts, f.host.count * sizeof(*a->experts));
    a->resources[a->count - 2]->usage = BNR_KERNARGS;
    a->resources[a->count - 2]->cpu = a->resources[a->count - 2];
    a->resources[a->count - 2]->size = 16384;
    a->resources[a->count - 1]->usage = BNR_READBACK;
    a->resources[a->count - 1]->cpu = a->resources[a->count - 1];
    a->resources[a->count - 1]->size = 4096;
    a->executor = (bne_executor){.device = (bnr_device *)(void *)a,
                                 .policy = forbidden_policy,
                                 .table = {a->buffers, LG_LAST},
                                 .kernargs = a->resources[a->count - 2],
                                 .readback = a->resources[a->count - 1],
                                 .resources = a->resources,
                                 .resource_count = a->count,
                                 .ib = {.words = a->ib, .capacity_dw = COUNT(a->ib)}};
    f.run = (struct loyal_execution){.arena = a,
                                     .host = &f.host,
                                     .bindings = &f.bindings,
                                     .session = &f.session,
                                     .cost = &sentinel,
                                     .qualify = qualify,
                                     .ctx = &f};
}

static int execute(void) {
    bnr_error e = {0};
    return loyal_execute_one(&f.run, f.pos, 42, f.head, &e);
}
static uint64_t tick(void) {
    static uint64_t clock;
    return ++clock;
}
int main(void) {
    setup(0, true, OK);
    struct loyal_timing t = {0};
    f.run.timing = &t;
    CHECK(execute() == BNR_UNSUPPORTED && !f.writes);
    setup(0, true, OK);
    f.run.qualify = NULL;
    CHECK(execute() == BNR_UNSUPPORTED);
    setup(0, true, OK);
    f.run.cost = NULL;
    CHECK(execute() == BNR_UNSUPPORTED);
    setup(0, true, OK);
    f.arena.executor.fence.private_data = &f;
    CHECK(execute() == BNR_GATE_FAILED && !f.qualified);
    setup(0, true, OK);
    f.arena.buffers[LG_READ - 1].bo = f.arena.executor.readback;
    CHECK(execute() == BNR_GATE_FAILED);
    setup(0, true, OK);
    f.arena.experts[1].base = NULL;
    CHECK(execute() == BNR_GATE_FAILED);
    setup(0, true, OK);
    f.host.parts[0].base = &f;
    CHECK(execute() == BNR_GATE_FAILED && !f.qualified && !f.planned && !f.writes);
    setup(0, true, OK);
    --f.host.parts[1].slots;
    CHECK(execute() == BNR_GATE_FAILED && !f.qualified && !f.writes);
    setup(0, true, OK);
    --f.host.count;
    CHECK(execute() == BNR_GATE_FAILED && !f.qualified && !f.writes);
    setup(0, true, REMAP_AFTER_PLAN);
    CHECK(execute() == BNR_GATE_FAILED && f.qualified == 2 && f.planned && !f.writes);
    CHECK(!f.host.begin && !f.session.in_flight && !f.session.committed && !f.session.poisoned);
    setup(0, true, OK);
    --f.arena.buffers[LG_STATE - 1].bytes;
    CHECK(execute() == BNR_GATE_FAILED && !f.qualified);
    setup(0, true, OK);
    f.arena.executor.kernargs->cpu = NULL;
    CHECK(execute() == BNR_GATE_FAILED && !f.qualified);
    setup(1, true, OK);
    f.session.committed = 0;
    CHECK(execute() == BNR_GATE_FAILED && !f.host.begin);
    setup(LOYAL_INDEX_CONTEXT, true, OK);
    CHECK(execute() == BNR_GATE_FAILED);
    setup(0, true, OK);
    CHECK(loyal_execute_one(&f.run, f.pos, 248320, f.head, NULL) == BNR_GATE_FAILED);
    for (enum fault i = DENY; i <= PLAN_REJECT; ++i) {
        setup(0, true, i);
        CHECK(execute() == BNR_UNSUPPORTED);
        CHECK(!f.session.in_flight && !f.session.poisoned && !f.writes && !f.host.begin);
    }
    for (enum fault i = BEGIN_REJECT; i <= FINISH_REJECT; ++i) {
        setup(0, true, i);
        CHECK(execute() != 0);
        CHECK(f.session.poisoned && f.host.poisoned && !f.session.committed);
        bool retained = i == WAIT_REJECT || i == STALE_FENCE || i == LATE_FENCE;
        if (i == LATE_FENCE)
            CHECK(f.host.routes == 20 && !f.host.finishes);
        CHECK(f.session.in_flight == retained && !!f.arena.executor.fence.private_data == retained);
        CHECK(!f.arena.executor.active && f.session.pending == (unsigned)retained);
        if (i < HOST_REJECT)
            CHECK(!f.host.routes);
        CHECK(execute() == BNR_GATE_FAILED);
    }
    unsigned positions[] = {0, LOYAL_INDEX_MAX_IDS - 1, LOYAL_INDEX_MAX_IDS,
                            LOYAL_INDEX_CONTEXT - 1};
    for (size_t i = 0; i < COUNT(positions); ++i)
        for (unsigned head = 0; head <= 1; head++) {
            setup(positions[i], head, OK);
            t.clock_ns = tick;
            f.run.timing = &t;
            CHECK(!execute());
            CHECK(t.plan == 1 && t.input == 1 && t.route == f.retired && t.finish == f.retired);
            CHECK(f.session.committed == f.pos + 1 && !f.session.poisoned && !f.session.in_flight);
            CHECK(f.host.routes == 40 && f.host.finishes == 1);
            CHECK(f.host.selects == (f.pos >= LOYAL_INDEX_MAX_IDS ? 10u : 0u));
            CHECK(f.planned == f.calls && f.calls > 1000);
            CHECK(f.qualified == 2 && f.outputs == head && f.boundaries == f.retired);
            CHECK(f.writes == f.barriers && f.writes == 41 + f.host.selects &&
                  f.expert_writes == 80);
            printf("position %u, logits %u, calls %u, CPU boundaries %u\n", f.pos, head,
                   f.calls, f.boundaries);
        }
    puts("Pups executor CPU-only retirement and failure checks passed");
    return 0;
}
