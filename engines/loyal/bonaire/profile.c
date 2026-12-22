/* SPDX-License-Identifier: GPL-3.0-only
 * Same-device, single-use calibration. Each new packed dispatch is timed
 * alone using the diagnostic ceiling, never a speculative stream profile.
 * No PM4 is emitted for a mock device. */
#define _POSIX_C_SOURCE 200809L
#include "profile.h"
#ifdef LOYAL_PAIR
#include "duo.h"
#ifdef LOYAL_TENTATIVE
#include "tentative.h"
#endif
#endif
#include "hash.h"
#include <inttypes.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#define CAP_NS UINT64_C(500000000)
#define WAIT_NS UINT64_C(2000000000)
#define QUEUE_NS UINT64_C(5000000)
#define SAMPLES 2

struct sample {
    unsigned char key[32];
    uint64_t bound;
};

/* One entry per call through the end of the optional commit. The ordinal is
 * only a hint. Every byte that enters the calibration digest must match,
 * including the resolved addresses. Larger future graphs fall back to
 * the same measured lookup. The owner serializes both graph walks. */
#ifdef LOYAL_TENTATIVE
enum { MEMO_CALLS = 2548 + 61, MEMO_KIB = 576 };
#elif defined(LOYAL_PAIR)
enum { MEMO_CALLS = 2548, MEMO_KIB = 576 };
#else
enum { MEMO_CALLS = 1345, MEMO_KIB = 320 };
#endif
enum { MEMO_ARGS = 80 };
struct dispatch_memo {
    size_t index, bytes;
    uint64_t entry;
    uint32_t groups[3], local[3];
    char bundle[64];
    unsigned char args[MEMO_ARGS], key[32];
};
_Static_assert(MEMO_CALLS * sizeof(struct dispatch_memo) <= MEMO_KIB * 1024,
               "dispatch cache exceeds host budget");

struct loyal_profile {
    struct loyal_arena *arena;
    const loyal_bindings *bindings;
    bnr_device *device;
    unsigned positions;
    size_t mask, measured;
    struct sample *samples;
    struct dispatch_memo *memo;
    unsigned cursor;
    uint64_t hits;
    bne_cost_profile cost;
    char digest[65];
    bnr_sha256 receipt;
    FILE *log;
};

static int fail(bnr_error *e, int status, const char *why) {
    if (e) {
        *e = (bnr_error){.status = status};
        snprintf(e->message, sizeof(e->message), "Pups calibration: %s", why);
    }
    return status;
}

static uint64_t now_ns(void) {
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC, &t)) return 0;
    return (uint64_t)t.tv_sec * UINT64_C(1000000000) + (uint64_t)t.tv_nsec;
}

/* Probe only known graph emissions with the actual compiled ABI, mappings
 * and weights. The session must use exactly the same addresses and scalars.
 * A position-independent dispatch may share its measurement across tokens. */
static int lookup_args(struct loyal_profile *p, const bne_call *c, struct sample **result,
                       unsigned char key[32], const bne_executor *x,
                       const unsigned char *args, size_t bytes, bnr_error *e) {
    if (!p || !c || c->position >= p->positions || !c->position_count ||
        c->position_count > p->positions - c->position || p->device != p->arena->executor.device ||
        p->arena->resources[0] != loyal_bindings_code(p->bindings))
        return fail(e, BNR_UNSUPPORTED, "unknown device, position or code");
    int rc = loyal_bindings_validate(p->bindings, c, e);
    if (rc) return rc;
    unsigned char local[BNE_MAX_KERNARG_BYTES];
    if (x) {
        if (x != &p->arena->executor || !args || bytes > sizeof(local) ||
            bytes != c->kernel->device.kernarg_size)
            return fail(e, BNR_GATE_FAILED, "packed dispatch belongs to a different executor or ABI");
    } else {
        rc = bne_call_pack(c, bne_resolve_buffer, &p->arena->executor.table, local, sizeof(local),
                           &bytes, e);
        if (rc) return rc;
        args = local;
    }
    /* Calibration always requests the key and never consults this cache.
     * The position and layer have already passed the binding checks. The
     * call at layer -1 begins each preflight and execution walk. */
    struct dispatch_memo *m = NULL;
    if (!key && p->memo) {
        /* Paired walks emit two layer -1 embeddings. Reset only on the
         * first input, or both positions will compete for ordinal zero. */
        if (c->layer == -1
#ifdef LOYAL_PAIR
            && c->arguments[0].value.ref.offset == offsetof(struct loyal_input, codes)
#endif
        ) p->cursor = 0;
        if (p->cursor < MEMO_CALLS) m = &p->memo[p->cursor++];
        if (bytes > MEMO_ARGS) m = NULL;
        if (m && m->bytes && m->bytes == bytes && m->index <= p->mask &&
            m->entry == c->kernel->device.gpu_entry &&
            !memcmp(m->groups, c->groups, sizeof(m->groups)) &&
            !memcmp(m->local, c->local, sizeof(m->local)) &&
            !memcmp(m->args, args, bytes) &&
            !memcmp(m->bundle, c->kernel->bundle_sha256, sizeof(m->bundle))) {
            struct sample *s = &p->samples[m->index];
            if (s->bound && !memcmp(m->key, s->key, sizeof(m->key))) {
                ++p->hits;
                *result = s;
                return 0;
            }
        }
    }
    unsigned char computed[32];
    if (!key) key = computed;
    bnr_sha256 digest;
    bnr_sha256_init(&digest);
    bnr_sha256_update(&digest, c->kernel->bundle_sha256, 64);
    bnr_sha256_update(&digest, &c->kernel->device.gpu_entry, sizeof(uint64_t));
    bnr_sha256_update(&digest, c->groups, sizeof(c->groups));
    bnr_sha256_update(&digest, c->local, sizeof(c->local));
    bnr_sha256_update(&digest, args, bytes);
    bnr_sha256_final(&digest, key);
    uint32_t hash;
    memcpy(&hash, key, sizeof(hash));
    for (size_t n = 0; n <= p->mask; ++n) {
        struct sample *s = &p->samples[(hash + n) & p->mask];
        if (!s->bound || !memcmp(s->key, key, sizeof(s->key))) {
            if (m && s->bound) {
                m->index = (size_t)(s - p->samples);
                m->entry = c->kernel->device.gpu_entry;
                memcpy(m->groups, c->groups, sizeof(m->groups));
                memcpy(m->local, c->local, sizeof(m->local));
                memcpy(m->bundle, c->kernel->bundle_sha256, sizeof(m->bundle));
                memcpy(m->args, args, bytes);
                memcpy(m->key, key, sizeof(m->key));
                m->bytes = bytes;
            }
            *result = s;
            return 0;
        }
    }
    return fail(e, BNR_UNSUPPORTED, "dispatch table exhausted");
}

static int lookup(struct loyal_profile *p, const bne_call *c, struct sample **result,
                  unsigned char key[32], bnr_error *e) {
    return lookup_args(p, c, result, key, NULL, NULL, 0, e);
}

static int estimate_packed(void *ctx, const bne_executor *x, const bne_call *c,
                           const unsigned char *args, size_t bytes, uint64_t *ns, bnr_error *e) {
    struct sample *s;
    int rc = lookup_args(ctx, c, &s, NULL, x, args, bytes, e);
    if (rc) return rc;
    if (!ns || !s->bound || s->bound > CAP_NS - QUEUE_NS)
        return fail(e, BNR_UNSUPPORTED, "unmeasured dispatch");
    *ns = s->bound;
    return 0;
}

static int estimate(void *ctx, const bne_call *c, uint64_t *ns, bnr_error *e) {
    return estimate_packed(ctx, NULL, c, NULL, 0, ns, e);
}

/* Same cap and EOP protocol as diag/probes.c, one dispatch per fence.
 * The queue policy and live device lease apply to every measurement. */
static int probe(struct loyal_arena *arena, const bne_call *c, uint64_t *wall,
                 uint64_t *ticks, bnr_error *e) {
    bne_executor *x = &arena->executor;
    int rc = bnr_bo_cpu_write_begin(x->readback, e);
    if (rc) return rc;
    unsigned char *rb = x->readback->cpu;
    memset(rb, 0, 24);
    rc = bne_executor_begin(x, e);
    if (!rc) rc = bne_executor_emit(x, c, e);
    uint64_t before = arena->governor_sleep_ns;
    uint64_t start = now_ns();
    if (!rc && !start) rc = fail(e, BNR_INFRA, "unavailable clock");
    if (!rc) rc = bne_executor_submit(x, 0, 0, CAP_NS, e);
    /* Policy and both lease callbacks run before the actual queue submit.
     * Never deduct fence waits, GPU time, host preemption or I/O thread holds. */
    uint64_t sleep = arena->governor_sleep_ns - before;
    if (!rc) rc = bne_executor_wait(x, WAIT_NS, e);
    uint64_t end = now_ns();
    if (rc) {
        if (x->active && !x->fence.private_data) (void)bne_executor_discard(x, NULL);
        return rc;
    }
    uint64_t a, b;
    uint32_t label;
    memcpy(&a, rb, 8);
    memcpy(&b, rb + 8, 8);
    memcpy(&label, rb + 16, 4);
    if (!a || b <= a || b - a > CAP_NS / 10 || label != 0x600df00d || end <= start)
        return fail(e, BNR_GATE_FAILED, "invalid EOP label, clock or interval");
    if (sleep >= end - start || sleep % UINT64_C(100000000))
        return fail(e, BNR_GATE_FAILED, "invalid pre-submit sleep interval");
    *wall = end - start - sleep;
    *ticks = b - a;
    return 0;
}

/* Only the calibration walk may omit repeated lookups. The inference
 * planner still resolves and verifies each full packed key against the
 * measured set. No bins, interpolation or cross-device replay. In graph.c
 * all position-sensitive calls carry a trailing scalar. Dense widths and
 * the transform width are constants. The conv rings repeat after nine
 * positions. Every attention length and QKV write is retained verbatim. */
static bool probe_candidate(const bne_call *c) {
#ifdef LOYAL_PAIR
    /* Row one has different packed addresses. Its first conv ring is
     * offset by one, so include index 9 as well as indices 0..8. */
    if (c->position <= 1) return true;
    if (c->position == 9 && !strcmp(c->kernel->symbol, "loyal_conv")) return true;
#ifdef LOYAL_TENTATIVE
    /* Both the probe and the final ring-store address vary through all
     * nine phases. These calls always describe the second position. */
    if (!strcmp(c->kernel->symbol, "loyal_conv_probe") ||
        !strcmp(c->kernel->symbol, "loyal_conv_commit"))
        return c->position <= 9;
#endif
#endif
    if (!c->position) return true;
    if (c->arguments[c->argument_count-1].kind != BNE_U32) return false;
    const char *name = c->kernel->symbol;
    if (!strcmp(name, "loyal_conv")) return c->position < 9;
    return strcmp(name, "loyal_u8_mv") && strcmp(name, "loyal_bf16_mv") &&
           strcmp(name, "loyal_fwht");
}

static int measure(void *ctx, const bne_call *c, bnr_error *e) {
    if (!probe_candidate(c)) return 0;
    struct loyal_profile *p = ctx;
    unsigned char key[32];
    struct sample *s;
    int rc = lookup(p, c, &s, key, e);
    if (rc || s->bound) return rc;
    uint64_t before = p->arena->governor_sleep_ns;
    uint64_t max_wall = 0, max_ticks = 0;
    for (unsigned i = 0; i < SAMPLES; ++i) {
        uint64_t wall = 0, ticks = 0;
        rc = probe(p->arena, c, &wall, &ticks, e);
        if (rc) {
            fprintf(p->log, "{\"probe_failure\":\"%s\",\"position\":%u,\"layer\":%d,"
                            "\"groups\":%u,\"status\":%d}\n",
                    c->kernel->symbol, c->position, c->layer, c->groups[0], rc);
            fflush(p->log);
            return rc;
        }
        if (wall > max_wall) max_wall = wall;
        if (ticks > max_ticks) max_ticks = ticks;
    }
    uint64_t high = max_wall > max_ticks * 10 ? max_wall : max_ticks * 10;
    uint64_t sleep = p->arena->governor_sleep_ns - before;
    if (high > (CAP_NS - QUEUE_NS) / 3) {
        fprintf(p->log, "{\"probe_failure\":\"%s\",\"position\":%u,\"layer\":%d,"
                        "\"groups\":%u,\"max_wall_ns\":%" PRIu64 ",\"max_gpu_ticks\":%" PRIu64
                        ",\"governor_sleep_ns\":%" PRIu64 ",\"status\":%d}\n",
                c->kernel->symbol, c->position, c->layer, c->groups[0], max_wall, max_ticks,
                sleep, BNR_UNSUPPORTED);
        fflush(p->log);
        return fail(e, BNR_UNSUPPORTED, "measured cost exceeds stream budget");
    }
    memcpy(s->key, key, sizeof(s->key));
    s->bound = high * 3;
    ++p->measured;
    char hex[65];
    bnr_sha256_hex(key, hex);
    bnr_sha256_update(&p->receipt, key, sizeof(key));
    bnr_sha256_update(&p->receipt, &s->bound, sizeof(s->bound));
    fprintf(p->log, "{\"kernel\":\"%s\",\"position\":%u,\"layer\":%d,\"groups\":%u,"
                    "\"key\":\"%s\",\"samples\":%u,\"max_wall_ns\":%" PRIu64
                    ",\"max_gpu_ticks\":%" PRIu64 ",\"bound_ns\":%" PRIu64,
            c->kernel->symbol, c->position, c->layer, c->groups[0], hex, (unsigned)SAMPLES,
            max_wall, max_ticks, s->bound);
    if (sleep) fprintf(p->log, ",\"governor_sleep_ns\":%" PRIu64, sleep);
    fputs("}\n", p->log);
    return ferror(p->log) ? fail(e, BNR_INFRA, "cannot record measurement") : 0;
}

/* The probe neither consumes router output nor publishes cache entries.
 * Use eight distinct, initialized, valid all-zero packed records. Descriptor
 * units and phases follow cache.c:planes for expert IDs zero through seven.
 * All history addresses are in ascending order, including sparse probes. */
static int reset(struct loyal_arena *a, bool prepare, bnr_error *e) {
    for (unsigned id = LG_STATE; id <= LG_LAST; ++id) {
        size_t first = a->first[id - 1], count = a->parts[id - 1];
        if (!count || first < 1 || first >= a->count || count > a->count - first)
            return fail(e, BNR_GATE_FAILED, "missing scratch allocation");
        for (size_t i = first; i < first + count; ++i) {
            bnr_bo *bo = a->resources[i];
            int rc = bnr_bo_cpu_write_begin(bo, e);
            if (rc) return rc;
            memset(bo->cpu, 0, bo->size);
        }
    }
    struct loyal_input initial = {0};
    struct loyal_input *in = &initial;
    for (unsigned j = 0; j < LOYAL_INDEX_MAX_IDS; ++j) in->all[j] = in->ids[j] = j;
    if (prepare) {
        size_t first = a->first[LG_EXPERTS - 1];
        if (first < 1 || first >= a->count || !a->resources[first] ||
            a->resources[first]->size < 8 * LOYAL_SLOT_BYTES)
            return fail(e, BNR_GATE_FAILED, "insufficient expert scratch");
        bnr_bo *bo = a->resources[first];
        int rc = bnr_bo_cpu_write_begin(bo, e);
        if (rc) return rc;
        memset(bo->cpu, 0, 8 * LOYAL_SLOT_BYTES);
        for (unsigned i = 0; i < 8; ++i) {
            uint32_t b = i * LOYAL_SLOT_BYTES;
            uint32_t gate[] = {b, (i * 2) % 5, b + 435968, (b + 419584) / 2};
            uint32_t down[] = {b + 567040, i % 5, b + 785152, (b + 776960) / 2};
            memcpy(in->gate[i], gate, sizeof(gate));
            memcpy(in->down[i], down, sizeof(down));
        }
    }
    struct loyal_input *rows = a->buffers[LG_INPUT - 1].bo->cpu;
    memcpy(rows, in, sizeof(*in));
#ifdef LOYAL_PAIR
    memcpy(rows + 1, in, sizeof(*in));
#endif
    bnr_cpu_write_complete();
    return 0;
}

static int boundary(void *ctx, enum loyal_phase phase, int layer, unsigned pos, bnr_error *e) {
    (void)phase; (void)layer; (void)pos;
    struct loyal_profile *p = ctx;
    bne_executor *x = &p->arena->executor;
    return x->active || x->poisoned || x->fence.private_data
               ? fail(e, BNR_GATE_FAILED, "probe failed to retire") : 0;
}

int loyal_profile_calibrate(struct loyal_profile **out, struct loyal_arena *a,
                            const loyal_bindings *b, unsigned positions, FILE *log,
                            bnr_error *e) {
    if (out) *out = NULL;
    if (!out || !a || !b || !positions || positions > LOYAL_INDEX_CONTEXT || !log ||
        !a->executor.device || !a->executor.policy || a->executor.active ||
        a->executor.poisoned || a->executor.fence.private_data ||
        a->count > LG_BO_MAX || !a->resources[0] || a->resources[0] != loyal_bindings_code(b) ||
        !a->buffers[LG_INPUT - 1].bo || a->buffers[LG_INPUT - 1].bo->size < loyal_graph_bytes(LG_INPUT, 0) ||
        !a->executor.readback || a->executor.readback->size < 24)
        return fail(e, BNR_GATE_FAILED, "invalid or busy arena");
    const bnr_caps *caps = bnr_device_caps(a->executor.device);
    if (!caps || caps->mock || caps->gfx_major != 7 || !caps->active_cu)
        return fail(e, BNR_UNSUPPORTED, "requires real Liverpool");
    struct loyal_profile *p = calloc(1, sizeof(*p));
    if (!p) return fail(e, BNR_INFRA, "profile allocation failed");
    /* Upper bound: 1,416 static calls, at most 99 conv variants, ten
     * per-position QKV writes and thirty varying attention shapes. */
    size_t count = 4096;
    while (count < 2 * (1600 + 40 * positions)) count *= 2;
#ifdef LOYAL_PAIR
    count *= 2; /* separate second-row scratch, plus paired U8 dispatches */
#endif
    p->samples = calloc(count, sizeof(*p->samples));
    if (!p->samples) {
        free(p);
        return fail(e, BNR_INFRA, "measurement allocation failed");
    }
    p->mask = count - 1;
    p->arena = a;
    p->device = a->executor.device;
    p->bindings = b;
    p->positions = positions;
    p->log = log;
    bnr_sha256_init(&p->receipt);
    bnr_sha256_update(&p->receipt, caps, sizeof(*caps));
    bnr_sha256_update(&p->receipt, &positions, sizeof(positions));
    struct loyal_graph graph = {b, {measure, p}, boundary, p};
    int rc = reset(a, true, e);
    for (unsigned pos = 0; !rc && pos < positions; ++pos)
        rc = loyal_graph_emit(&graph, pos, true, e);
#ifdef LOYAL_PAIR
    for (unsigned pos = 0; !rc && pos + 1 < positions; ++pos)
        if (loyal_duo_fits(pos))
            rc = loyal_duo_emit(&graph, pos, true, e);
#ifdef LOYAL_TENTATIVE
    /* All other calls are covered by the normal pair. Probe and commit
     * differ only in the nine ring phases, never in attention geometry. */
    for (unsigned pos = 0; !rc && pos < 9 && pos + 1 < positions; ++pos) {
        rc = loyal_tentative_emit(&graph, pos, e);
        if (!rc) rc = loyal_tentative_commit(&graph, pos, e);
    }
#endif
#endif
    if (!rc) rc = reset(a, false, e);
    if (!rc) {
        unsigned char digest[32];
        bnr_sha256_final(&p->receipt, digest);
        bnr_sha256_hex(digest, p->digest);
        p->cost = (bne_cost_profile){p->digest, estimate, p, QUEUE_NS};
        fprintf(log, "{\"measured_dispatches\":%zu,\"positions\":%u,\"cost_sha256\":\"%s\","
                     "\"paired_projections\":71,\"queue_ns\":%" PRIu64 "}\n", p->measured, positions, p->digest, QUEUE_NS);
        if (fflush(log) || ferror(log)) rc = fail(e, BNR_INFRA, "receipt flush failed");
    }
    if (rc) {
        loyal_profile_free(p);
        return rc;
    }
    /* Optional host-only acceleration. Allocation failure retains full
     * per-call digest validation without consuming any extra GPU space. */
    p->memo = calloc(MEMO_CALLS, sizeof(*p->memo));
    static const struct bne_packed_estimator fast = {estimate, estimate_packed};
    a->executor.packed_estimator = &fast;
    *out = p;
    return 0;
}

uint64_t loyal_profile_hits(const struct loyal_profile *p) { return p ? p->hits : 0; }

const bne_cost_profile *loyal_profile_cost(const struct loyal_profile *p) {
    return p ? &p->cost : NULL;
}

void loyal_profile_free(struct loyal_profile *p) {
    if (!p) return;
    free(p->memo);
    free(p->samples);
    free(p);
}

/* Only a successful, retired session may be recycled. Keep the expert
 * mappings and their contents untouched. The command owner handles the
 * paired host reset and BNE session frontier as one all-or-abandon step. */
int loyal_profile_reset_sequence(struct loyal_profile *p, bnr_error *e) {
    if (!p || !p->arena || !p->device || !p->bindings || !p->measured ||
        p->cost.userdata != p || p->cost.estimate != estimate || !p->samples)
        return fail(e, BNR_GATE_FAILED, "missing completed profile");
    struct loyal_arena *a = p->arena;
    bne_executor *x = &a->executor;
    if (x->device != p->device || x->active || x->poisoned || x->fence.private_data ||
        !x->policy || x->resources != a->resources || x->resource_count != a->count ||
        x->table.buffers != a->buffers || x->table.count != LG_LAST ||
        a->count > LG_BO_MAX || a->count < LG_LAST + 3 ||
        !a->resources[0] || a->resources[0] != loyal_bindings_code(p->bindings))
        return fail(e, BNR_GATE_FAILED, "sequence reset on busy or changed arena");

    /* Preflight every mutable mapping before the first write. Reject any
     * alias into resident weights, particularly an expert cache entry. */
    size_t start = a->first[LG_EXPERTS - 1], parts = a->parts[LG_EXPERTS - 1];
    if (!parts || parts > LG_PARTS_MAX || start >= a->count)
        return fail(e, BNR_GATE_FAILED, "expert mapping changed");
    size_t next = start + parts;
    if (next < LG_EXPERTS + 1 || next >= a->count - 2)
        return fail(e, BNR_GATE_FAILED, "expert boundary changed");
    for (unsigned id = LG_STATE; id <= LG_LAST; ++id) {
        const bne_buffer *b = &a->buffers[id - 1];
        size_t first = a->first[id - 1], count = a->parts[id - 1];
        enum bnr_usage usage = id == LG_STATE ? BNR_STATE :
                               id == LG_READ ? BNR_READBACK : BNR_WORKSPACE;
        if (first != next || !count || count > a->count - 2 - first ||
            (id != LG_STATE && count != 1) ||
            b->id != id || b->offset || b->bytes != loyal_graph_bytes(id, 0) ||
            (count == 1 ? b->bo != a->resources[first] || b->span : b->bo || !b->span))
            return fail(e, BNR_GATE_FAILED, "changed sequence binding");
        if (b->span) {
            int rc = bnr_va_span_resources(b->span, 0, b->bytes, a->resources + first, count, e);
            if (rc) return rc;
        }
        next += count;
        uint64_t bytes = 0;
        for (size_t j = first; j < next; ++j) {
            bnr_bo *bo = a->resources[j];
            if (!bo || bo->usage != usage || bo->size > 256 * UINT64_C(1048576))
                return fail(e, BNR_GATE_FAILED, "unexpected sequence buffer");
            for (size_t k = 0; k < j; ++k)
                if (a->resources[k] == bo)
                    return fail(e, BNR_GATE_FAILED, "aliased sequence buffer");
            int rc = bnr_bo_cpu_write_begin(bo, e);
            if (rc) return rc;
            bytes += bo->size;
        }
        if (bytes != ((b->bytes + 4095) & ~UINT64_C(4095)))
            return fail(e, BNR_GATE_FAILED, "sequence allocation changed");
    }
    if (next != a->count - 2)
        return fail(e, BNR_GATE_FAILED, "unexpected sequence resources");
    bne_submission_policy policy = {0};
    int rc = x->policy(x->policy_userdata, &policy, e);
    if (rc) return rc;
    if (policy.level || !policy.max_prefill_tokens)
        return fail(e, BNR_GOVERNOR_STOP, "sequence reset not admitted");
    rc = reset(a, false, e);
    if (!rc) rc = x->policy(x->policy_userdata, &policy, e);
    if (!rc && (policy.level || !policy.max_prefill_tokens))
        rc = fail(e, BNR_GOVERNOR_STOP, "sequence reset lost admission");
    if (rc) {
        bnr_cpu_write_complete();
        x->poisoned = true;
    }
    return rc;
}
