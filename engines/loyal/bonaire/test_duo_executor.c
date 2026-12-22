/* SPDX-License-Identifier: GPL-3.0-only */
/* Standalone CPU action test. Link the real graph, scheduler, executor and
 * BNE session functions. The mock streams never submit work to a device. */
#include "duo.h"
#ifdef LOYAL_TENTATIVE
#include "tentative.h"
#include "tentative_manifest.h"
#else
#include "pair_manifest.h"
#endif
#include <math.h>
#include <stdlib.h>
#include <string.h>

#define COUNT(a) (sizeof(a) / sizeof((a)[0]))
#define CHECK(x) do { if (!(x)) { \
    fprintf(stderr, "%d (fault %d, position %u): %s\n", __LINE__, f.fault, f.pos, #x); \
    exit(1); } } while (0)

enum fault {
    OK, DENY_SECOND, PLAN_FAIL, REVOKE, REMAP, BEGIN_FAIL, EMIT_FAIL, EXPERT_FAIL,
    WAIT_FAIL, FENCE_LEFT, PLAN_DRIFT, READ_FAIL, FINAL_FENCE,
    PLAN_JOURNAL, ARM_FAIL, INVALID_FIRST, INVALID_SECOND, LATE_REVOKE,
    JOURNAL_EMIT, JOURNAL_WAIT, JOURNAL_FENCE, JOURNAL_DRIFT, RESOLVE_FAIL
};
struct loyal_bindings { bne_kernel slot[COUNT(loyal_pins)]; };
struct loyal_host {
    bool poisoned, armed, began, resolved;
    unsigned routes, selects, finishes, frontier;
};
static struct fixture {
    enum fault fault;
    struct loyal_execution run;
    struct loyal_arena arena;
    struct loyal_host host;
    struct loyal_bindings bindings;
    bne_session session;
    bnr_bo resources[LG_LAST + 3];
    struct loyal_input input[2];
    struct loyal_output output[2];
    unsigned pos, qualified, boundaries, retired, planned, calls, journal_plan, journal_calls;
    unsigned pairs, probes, writes, expert_writes, barriers, resolves, windows;
    bool head, tentative, match, remapped;
} f;

static const uint32_t ids[2] = {42, 801};
static unsigned stops(void) { return f.pos < LOYAL_INDEX_MAX_IDS ? 41u : 51u; }
static void idle(bool begun) {
    bne_executor *x = &f.arena.executor;
    CHECK(!x->active && !x->poisoned && !x->fence.private_data);
    CHECK(f.session.in_flight == begun && f.session.pending == (begun ? 2u : 0u));
    CHECK(!f.session.poisoned && f.session.committed == f.pos);
}
const bne_kernel *loyal_bindings_find(const loyal_bindings *b, const char *name) {
    CHECK(b == &f.bindings);
    for (size_t i = 0; i < COUNT(loyal_pins); ++i) {
        const struct loyal_kernel_pin *p = &loyal_pins[i];
        if (strcmp(name, p->symbol)) continue;
        bne_kernel *k = &f.bindings.slot[i];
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
int loyal_bindings_validate(const loyal_bindings *b, const bne_call *c, bnr_error *e) {
    size_t size;
    CHECK(b == &f.bindings && c->kernel == loyal_bindings_find(b, c->kernel->symbol));
    return bne_call_size(c, &size, e);
}
static int forbidden_policy(void *ctx, bne_submission_policy *p, bnr_error *e) {
    (void)ctx; (void)p; (void)e;
    CHECK(0);
    return BNR_UNSUPPORTED;
}
static int forbidden_cost(void *ctx, const bne_call *c, uint64_t *ns, bnr_error *e) {
    (void)ctx; (void)c; (void)ns; (void)e;
    CHECK(0);
    return BNR_UNSUPPORTED;
}
static const bne_cost_profile cost = {.estimate = forbidden_cost};

static int qualify(void *ctx, const struct loyal_execution *r, unsigned pos, bool head,
                   bnr_error *e) {
    (void)e;
    CHECK(ctx == &f && r == &f.run && head == f.head);
    ++f.qualified;
    if (f.qualified == 5) {
        idle(true);
        CHECK(f.tentative && pos == f.pos+1 && f.host.finishes == 1 && !f.host.resolved);
        return f.fault == LATE_REVOKE ? BNR_GOVERNOR_STOP : 0;
    }
    idle(false);
    CHECK(f.qualified <= 4 && pos == f.pos + (f.qualified-1)%2);
    CHECK(!f.writes && !f.host.began && !f.host.armed);
    if (f.qualified >= 3)
        CHECK(f.boundaries == stops() && f.journal_plan == (f.tentative ? 61u : 0u));
    if (f.qualified == 4 && f.fault == REMAP) f.remapped = true;
    if ((f.qualified == 2 && f.fault == DENY_SECOND) || (f.qualified == 4 && f.fault == REVOKE))
        return BNR_GOVERNOR_STOP;
    return 0;
}

int bne_stream_init(bne_stream *s, bne_executor *x, const bne_cost_profile *profile,
                    const bne_stream_options *options, bool plan, bnr_error *e) {
    (void)e;
    idle(!plan);
    CHECK(x == &f.arena.executor && profile == &cost);
    CHECK(options->prefill_tokens == (f.head ? 0u : 2u) && !options->completed_tokens);
    CHECK(options->max_submission_ns == f.run.max_submission_ns &&
          options->wait_timeout_ns == f.run.wait_timeout_ns);
    CHECK(plan ? f.qualified == 2 && !f.host.began : f.qualified >= 4 && f.host.began);
    *s = (bne_stream){.executor=x, .options=*options, .plan_only=plan};
    return 0;
}
static bool journal(const bne_stream *s) {
    return (s->plan_only ? f.boundaries : f.retired) == stops();
}
int bne_stream_emit(void *ctx, const bne_call *c, bnr_error *e) {
    bne_stream *s = ctx;
    CHECK(!s->finished && !s->executor->fence.private_data && !s->executor->poisoned);
    CHECK(!loyal_bindings_validate(&f.bindings, c, e));
    CHECK(c->position == f.pos || c->position == f.pos+1);
    const char *name = c->kernel->symbol;
    if (s->plan_only) {
        CHECK(!f.writes && !f.session.in_flight);
    } else {
        CHECK(f.session.in_flight && f.session.pending == 2 && f.session.committed == f.pos);
        s->executor->active = true;
    }
    if (journal(s)) {
        CHECK(f.tentative && c->position == f.pos+1 && c->position_count == 1);
        unsigned i = s->plan_only ? f.journal_plan++ : f.journal_calls++;
        CHECK(i < 61 && !strcmp(name, i < 31 ? "loyal_conv_commit" : "loyal_delta_step"));
        if (!s->plan_only) CHECK(f.qualified == 5 && f.host.armed && !f.host.resolved);
        if (i == 60 && f.fault == (s->plan_only ? PLAN_JOURNAL : JOURNAL_EMIT))
            return BNR_GOVERNOR_STOP;
    } else {
        bool pair = !strcmp(name, "loyal_u8_pair");
        bool probe = !strcmp(name, "loyal_delta_probe") || !strcmp(name, "loyal_conv_probe");
        CHECK(c->position_count == (pair ? 2u : 1u) && (!pair || c->position == f.pos));
        CHECK(!probe || (f.tentative && c->position == f.pos+1));
        if (s->plan_only) {
            ++f.planned;
            if (pair && f.fault == PLAN_FAIL) return BNR_UNSUPPORTED;
        } else {
            ++f.calls;
            f.pairs += pair;
            f.probes += probe;
            if (pair && f.fault == EMIT_FAIL) return BNR_GOVERNOR_STOP;
        }
    }
    ++s->current_calls;
    ++s->stats.calls;
    return 0;
}
int bne_stream_finish(bne_stream *s, bnr_error *e) {
    (void)e;
    CHECK(!s->finished && s->current_calls);
    bool commit = journal(s);
    bool final = (s->plan_only ? f.boundaries : f.retired)+1 == stops();
    CHECK(s->options.completed_tokens == (f.head && final ? 2u : 0u));
    if (s->plan_only) {
        if (!commit) ++f.boundaries;
    } else {
        CHECK(f.boundaries == stops() && s->executor->active);
        s->executor->active = false;
        if ((commit && (f.fault == JOURNAL_WAIT || f.fault == JOURNAL_FENCE)) ||
            (!commit && (f.fault == WAIT_FAIL || f.fault == FENCE_LEFT ||
                         (final && f.fault == FINAL_FENCE)))) {
            s->executor->fence.private_data = &f;
            if (f.fault == WAIT_FAIL || f.fault == JOURNAL_WAIT) return BNR_INFRA;
        }
        if (f.fault == (commit ? JOURNAL_DRIFT : PLAN_DRIFT)) ++s->stats.estimated_ns;
        if (!commit) ++f.retired;
        ++f.windows;
    }
    s->stats.submissions = 1;
    s->current_calls = 0;
    s->finished = true;
    return 0;
}

int bnr_bo_cpu_write_begin(bnr_bo *bo, bnr_error *e) {
    (void)e;
    idle(true);
    if (bo == &f.resources[LG_INPUT]) ++f.writes;
    else {
        CHECK(bo == &f.resources[LG_EXPERTS]);
        ++f.expert_writes;
        if (f.fault == EXPERT_FAIL) return BNR_INFRA;
    }
    return 0;
}
void bnr_cpu_write_complete(void) { idle(true); ++f.barriers; }
int loyal_host_matches_experts(const struct loyal_host *h, const struct loyal_mapping *parts,
                               size_t count) {
    CHECK(h == &f.host && parts == f.arena.experts && count == 1);
    return !f.remapped;
}
void loyal_host_poison(struct loyal_host *h) {
    CHECK(h == &f.host);
    h->poisoned = true;
}
/* Dropping into the scalar host hooks is never valid within this call. */
int loyal_host_begin(struct loyal_host *h, unsigned pos, uint32_t token, struct loyal_input *in) {
    (void)h; (void)pos; (void)token; (void)in;
    CHECK(0);
    return -1;
}
int loyal_host_after_wait(struct loyal_host *h, enum loyal_phase phase, int layer, unsigned pos,
                          const struct loyal_output *out, struct loyal_input *in) {
    (void)h; (void)phase; (void)layer; (void)pos; (void)out; (void)in;
    CHECK(0);
    return -1;
}
int loyal_duo_begin(struct loyal_host *h, unsigned pos, const uint32_t inputs[2],
                    struct loyal_input in[2]) {
    idle(true);
    CHECK(h == &f.host && !h->began && h->armed == f.tentative && pos == f.pos);
    CHECK(in == f.input && inputs[0] == ids[0] && inputs[1] == ids[1]);
    CHECK(f.writes == 1 && !f.barriers && !f.retired);
    h->began = true;
    return f.fault == BEGIN_FAIL ? -1 : 0;
}
int loyal_duo_wait(struct loyal_host *h, enum loyal_phase phase, int layer, unsigned pos,
                   const struct loyal_output out[2], struct loyal_input in[2]) {
    idle(true);
    CHECK(h == &f.host && h->began && !h->finishes && out == f.output && in == f.input);
    CHECK(pos == f.pos && layer == (int)h->routes && f.retired == h->routes+h->selects+1);
    if (phase == LG_FINISH) {
        CHECK(layer == 40 && f.writes == f.barriers && f.retired == stops());
        ++h->finishes;
        h->frontier += 2;
    } else if (phase == LG_SELECT) {
        CHECK(layer%4 == 3 && pos >= LOYAL_INDEX_MAX_IDS);
        ++h->selects;
    } else {
        CHECK(phase == LG_ROUTE && f.expert_writes == h->routes+1);
        ++h->routes;
    }
    return f.fault == READ_FAIL ? -1 : 0;
}
#ifdef LOYAL_TENTATIVE
int loyal_host_tentative_arm(struct loyal_host *h, unsigned pos) {
    idle(true);
    CHECK(h == &f.host && f.tentative && !h->armed && !h->began && pos == f.pos);
    CHECK(!f.writes && f.journal_plan == 61);
    h->armed = true;
    return f.fault == ARM_FAIL ? -1 : 0;
}
int loyal_host_tentative_resolve(struct loyal_host *h, unsigned pos, bool accept) {
    idle(true);
    CHECK(h == &f.host && h->armed && !h->resolved && pos == f.pos && accept == f.match);
    CHECK(f.qualified == 5 && h->frontier == pos+2 && f.retired == stops());
    CHECK(f.journal_calls == (accept ? 61u : 0u) && f.windows == stops()+accept);
    ++f.resolves;
    if (f.fault == RESOLVE_FAIL) return -1;
    h->resolved = true;
    h->armed = false;
    h->frontier -= !accept;
    return 0;
}
#endif

static void setup(unsigned pos, bool head, bool tentative, bool match, enum fault fault) {
    memset(&f, 0, sizeof(f));
    f.pos = f.host.frontier = pos;
    f.head = head;
    f.tentative = tentative;
    f.match = match;
    f.fault = fault;
    CHECK(!bne_session_init(&f.session, loyal_bundles[0].sha256, LOYAL_INDEX_CONTEXT,
                            sizeof(struct loyal_graph_state), NULL));
    f.session.committed = pos;
    /* Tied maxima test both the accepted and rejected first-max rule. */
    f.output[0].logits[ids[1]] = 1;
    f.output[0].logits[match ? ids[1]+1 : ids[1]-1] = 1;
    f.output[1].logits[1] = 2;
    if (fault == INVALID_FIRST) f.output[0].logits[248319] = INFINITY;
    if (fault == INVALID_SECOND) f.output[1].logits[248319] = NAN;
    struct loyal_arena *a = &f.arena;
    a->count = COUNT(f.resources);
    for (size_t i = 0; i < a->count; ++i) a->resources[i] = &f.resources[i];
    for (unsigned id = LG_SHARED; id <= LG_LAST; ++id) {
        bnr_bo *bo = &f.resources[id];
        a->first[id-1] = id;
        a->parts[id-1] = 1;
        bo->size = loyal_graph_bytes(id, 32);
        a->buffers[id-1] = (bne_buffer){.id=id, .bytes=bo->size, .bo=bo};
        if (id == LG_INPUT) {
            bo->cpu = f.input;
            bo->domain = BNR_GTT_USWC;
            bo->usage = BNR_WORKSPACE;
            CHECK(bo->size == sizeof(f.input));
        } else if (id == LG_READ) {
            bo->cpu = f.output;
            bo->domain = BNR_GTT_CACHED;
            bo->usage = BNR_READBACK;
            CHECK(bo->size == sizeof(f.output));
        } else if (id == LG_EXPERTS) {
            bo->cpu = bo;
            bo->domain = BNR_GTT_USWC;
            bo->usage = BNR_WEIGHTS;
            a->experts[0] = (struct loyal_mapping){bo, 32};
        }
    }
    bnr_bo *args = &f.resources[LG_LAST+1], *readback = args+1;
    *args = (bnr_bo){.usage=BNR_KERNARGS,.cpu=args,.size=16384};
    *readback = (bnr_bo){.usage=BNR_READBACK,.cpu=readback,.size=4096};
    a->executor = (bne_executor){.device=(bnr_device *)(void *)a, .policy=forbidden_policy,
        .table={a->buffers, LG_LAST}, .kernargs=args, .readback=readback, .resources=a->resources,
        .resource_count=a->count, .ib={.words=a->ib, .capacity_dw=COUNT(a->ib)}};
    f.run = (struct loyal_execution){.arena=a, .host=&f.host, .bindings=&f.bindings,
        .session=&f.session, .cost=&cost, .qualify=qualify, .ctx=&f,
        .max_submission_ns=1000000, .wait_timeout_ns=100000000};
}
static int execute(unsigned *kept) {
    bnr_error e = {0};
#ifdef LOYAL_TENTATIVE
    if (f.tentative) return loyal_verify_duo(&f.run, f.pos, ids, kept, &e);
#else
    (void)kept;
#endif
    return loyal_execute_duo(&f.run, f.pos, ids, f.head, &e);
}
static void success(unsigned pos, bool head, bool tentative, bool match) {
    setup(pos, head, tentative, match, OK);
    unsigned kept = 0;
    CHECK(!execute(&kept));
    CHECK(!f.session.in_flight && !f.session.pending && !f.session.poisoned);
    CHECK(!f.host.poisoned && !f.host.armed && f.host.resolved == tentative);
    CHECK(f.qualified == 4u+tentative && f.resolves == (unsigned)tentative);
    CHECK(f.retired == stops() && f.boundaries == stops() && f.writes == f.barriers);
    CHECK(f.writes == stops() && f.expert_writes == 40 && f.host.routes == 40);
    CHECK(f.host.finishes == 1 && f.host.selects == stops()-41);
    CHECK(f.calls == f.planned && f.calls == (head ? 2548u : 2537u));
    CHECK(f.pairs == (head ? 142u : 141u) && f.probes == (tentative ? 61u : 0u));
    CHECK(f.journal_calls == (tentative && match ? 61u : 0u));
    unsigned rows = tentative && !match ? 1u : 2u;
    CHECK(!tentative || kept == rows);
    CHECK(f.session.committed == f.host.frontier && f.session.committed == pos+rows);
    CHECK(bne_session_begin(&f.session, pos, 1, NULL) != 0);
    if (pos+rows < LOYAL_INDEX_CONTEXT) {
        CHECK(!bne_session_begin(&f.session, pos+rows, 1, NULL));
        CHECK(!bne_session_commit(&f.session, 0, NULL));
    }
}

static void failure(bool tentative, bool match, enum fault fault) {
    setup(2051, true, tentative, match, fault);
    unsigned kept = 42;
    CHECK(execute(&kept) != 0 && (!tentative || kept == 0));
    CHECK(f.session.committed == f.pos && !f.arena.executor.active);
    if (fault <= REMAP || fault == PLAN_JOURNAL) {
        idle(false);
        CHECK(!f.host.poisoned && !f.host.armed && !f.host.began && !f.writes && !f.calls);
        return;
    }
    bool retained = fault == WAIT_FAIL || fault == FENCE_LEFT || fault == FINAL_FENCE ||
                    fault == JOURNAL_WAIT || fault == JOURNAL_FENCE;
    CHECK(f.host.poisoned && f.session.poisoned && f.session.in_flight == retained);
    CHECK(!!f.arena.executor.fence.private_data == retained);
    CHECK(f.session.pending == (retained ? 2u : 0u));
    CHECK(f.resolves == (unsigned)(fault == RESOLVE_FAIL));
    CHECK(execute(&kept) == BNR_GATE_FAILED);
}
static void run(bool tentative) {
    const unsigned positions[] = {0, 2049, 2051, 16382};
    for (size_t i = 0; i < COUNT(positions); ++i) {
        success(positions[i], true, tentative, true);
        success(positions[i], tentative, tentative, false);
    }
    unsigned kept = 0;
    for (unsigned id = LG_WORK; id <= LG_INPUT; ++id) {
        setup(0, true, tentative, true, OK);
        --f.arena.buffers[id-1].bytes;
        CHECK(execute(&kept) == BNR_GATE_FAILED && !f.qualified);
        setup(0, true, tentative, true, OK);
        --f.arena.buffers[id-1].bo->size;
        CHECK(execute(&kept) == BNR_GATE_FAILED && !f.qualified);
        setup(0, true, tentative, true, OK);
        f.arena.buffers[id-1].offset = 16;
        CHECK(execute(&kept) == BNR_GATE_FAILED && !f.qualified);
    }
    setup(0, true, tentative, true, OK);
    f.session.pending = 1;
    CHECK(execute(&kept) == BNR_GATE_FAILED && !f.qualified);
    setup(0, true, tentative, true, OK);
    f.arena.executor.fence.private_data = &f;
    CHECK(execute(&kept) == BNR_GATE_FAILED && !f.qualified);
    setup(2050, true, tentative, true, OK);
    kept = 42;
    CHECK(execute(&kept) == BNR_GATE_FAILED && !f.qualified && (!tentative || !kept));
    setup(16383, true, tentative, true, OK);
    kept = 42;
    CHECK(execute(&kept) == BNR_GATE_FAILED && !f.qualified && (!tentative || !kept));
    setup(0, true, tentative, true, OK);
    const uint32_t invalid[2] = {42, 248320};
#ifdef LOYAL_TENTATIVE
    if (tentative) {
        CHECK(loyal_verify_duo(&f.run, 0, ids, NULL, NULL) == BNR_GATE_FAILED);
        CHECK(loyal_verify_duo(&f.run, 0, invalid, &kept, NULL) == BNR_GATE_FAILED);
        CHECK(!kept && !f.qualified);
    }
#endif
    CHECK(loyal_execute_duo(&f.run, 0, invalid, true, NULL) == BNR_GATE_FAILED && !f.qualified);
    for (enum fault fault = DENY_SECOND; fault <= FINAL_FENCE; ++fault)
        failure(tentative, true, fault);
}
int main(void) {
    uint64_t expected = 2u * DUO_STRIDE;
#ifdef LOYAL_TENTATIVE
    expected += 2006528;
#endif
    CHECK(loyal_graph_bytes(LG_WORK, 0) == expected && !(DUO_STRIDE % 16));
    printf("input=%zu output=%zu stride=%u work=%llu state=%zu\n", sizeof(f.input),
           sizeof(f.output), (unsigned)DUO_STRIDE, (unsigned long long)expected,
           sizeof(struct loyal_graph_state));
    run(false);
    puts("Pups duo executor passed preflight, retirement, poison and retained-fence tests");
#ifdef LOYAL_TENTATIVE
    run(true);
    for (enum fault fault = PLAN_JOURNAL; fault <= RESOLVE_FAIL; ++fault)
        failure(true, true, fault);
    failure(true, false, INVALID_SECOND);
    failure(true, false, LATE_REVOKE);
    failure(true, false, RESOLVE_FAIL);
    puts("Pups tentative executor passed accepted, rejected and failed journal transactions");
#endif
    return 0;
}
