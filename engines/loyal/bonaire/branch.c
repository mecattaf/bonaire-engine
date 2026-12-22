/* SPDX-License-Identifier: GPL-3.0-only
 * One quiescent frontier. Garlic copy_f32, pinned Linux VM adaptation.
 * No draft logits, work buffers or immutable weight caches are restored. */
#include "branch.h"
#include "branch_host.h"
#include "pkrn.h"
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>

enum { LIVE, SAVED, CODE, ARGS, EOP, NBO };
enum { PREFIX = offsetof(struct loyal_graph_state, k), THREADS = 256,
       CODE_BYTES = 413696, PAGE = 4096 };
#define BRANCH_CAP_NS UINT64_C(500000000)
#define BRANCH_WAIT_NS UINT64_C(2000000000)
_Static_assert(PREFIX == 66158592 && PREFIX % PAGE == 0 && sizeof(float) == 4,
               "re-audit mutable state and copy geometry");
_Static_assert(PREFIX == sizeof(((struct loyal_graph_state *)0)->conv) +
                         sizeof(((struct loyal_graph_state *)0)->delta) +
                         sizeof(((struct loyal_graph_state *)0)->ple), "state prefix layout");

struct loyal_branch {
    struct loyal_execution run;
    bne_session *session;
    bne_snapshot snap;
    struct loyal_host_checkpoint mark;
    bnr_va_span *span;
    char package[65];
    uint64_t address[NBO];
    bnr_bo *bo[NBO]; /* LIVE borrowed from the arena, all others owned */
    bne_buffer buffers[2];
    bne_executor copy;
    bne_kernel kernel;
    uint32_t ib[512];
    bool marked, failed;
};

uint64_t loyal_branch_gtt_bytes(void) { return PREFIX + CODE_BYTES + 2 * PAGE; }

static int branch_fail(bnr_error *e, int status, const char *why) {
    if (e) {
        *e = (bnr_error){.status = status};
        snprintf(e->message, sizeof(e->message), "Pups branch: %s", why);
    }
    return status;
}

static int invalidate(struct loyal_branch *b, int rc) {
    if (b && rc) {
        b->failed = true;
        b->session->poisoned = true;
        loyal_host_poison(b->run.host);
    }
    return rc;
}

/* The prefix resides entirely in the first physical state BO. Bind only
 * that range and require its VA to equal the start of the actual graph span. */
static int layout(struct loyal_branch *b, bnr_error *e) {
    const struct loyal_arena *a = b->run.arena;
    const bne_executor *x = &a->executor;
    const bne_buffer *s = &a->buffers[LG_STATE - 1];
    size_t i = a->first[LG_STATE - 1], n = a->parts[LG_STATE - 1];
    bne_session *session = b->session;
    if (b->failed || x->active || x->poisoned || x->fence.private_data ||
        b->copy.active || b->copy.poisoned || b->copy.fence.private_data ||
        !x->device || !x->policy || x->resources != a->resources || x->resource_count != a->count ||
        !a->resources[0] || a->resources[0] != loyal_bindings_code(b->run.bindings) ||
        session->package_sha256[64] || strspn(session->package_sha256, "0123456789abcdef") != 64 ||
        x->table.buffers != a->buffers || x->table.count != LG_LAST ||
        a->count > LG_BO_MAX || a->count < LG_LAST + 3 || !i || i >= a->count - 2 ||
        !n || n > a->count - 2 - i || s->id != LG_STATE || s->bo || !s->span || s->offset ||
        s->bytes != sizeof(struct loyal_graph_state) || session->state_bytes != s->bytes ||
        session->in_flight || session->poisoned || session->pending ||
        session->context_cap != LOYAL_INDEX_CONTEXT || session->committed > session->context_cap)
        return branch_fail(e, BNR_GATE_FAILED, "busy or invalid graph frontier");
    bnr_bo *first = a->resources[i];
    if (!first || first->usage != BNR_STATE || first->domain != BNR_GTT_USWC ||
        first->size < PREFIX || bnr_va_span_bo_count(s->span) != n ||
        bnr_va_span_resources(s->span, 0, s->bytes, a->resources + i, n, e))
        return branch_fail(e, BNR_GATE_FAILED, "incomplete graph state");
    uint64_t va;
    if (bnr_va_span_address(s->span, 0, PREFIX, &va, e) || va != first->gpu_va ||
        va > UINT64_MAX - s->bytes || (va & (PAGE - 1)))
        return branch_fail(e, BNR_GATE_FAILED, "state prefix moved");
    if (!b->span) {
        b->span = s->span;
        b->bo[LIVE] = first;
        b->address[LIVE] = va;
        memcpy(b->package, session->package_sha256, sizeof(b->package));
        return 0;
    }
    for (unsigned j = 0; j < NBO; ++j)
        if (!b->bo[j] || b->bo[j]->gpu_va != b->address[j])
            return branch_fail(e, BNR_GATE_FAILED, "changed copy address");
    bnr_bo *saved = b->bo[SAVED];
    if (b->span != s->span || b->bo[LIVE] != first || b->copy.device != x->device ||
        b->copy.policy != x->policy || b->copy.policy_userdata != x->policy_userdata ||
        memcmp(b->package, session->package_sha256, sizeof(b->package)) ||
        saved->size != PREFIX || saved->usage != BNR_STATE ||
        saved->domain != BNR_GTT_USWC || saved->gpu_va > UINT64_MAX - PREFIX ||
        (saved->gpu_va & (PAGE - 1)) ||
        (saved->gpu_va < va + s->bytes && va < saved->gpu_va + PREFIX))
        return branch_fail(e, BNR_GATE_FAILED, "changed or aliased checkpoint");
    return 0;
}

static int bind_copy(struct loyal_branch *b, const char *dir, bnr_error *e) {
    char path[4096];
    int n = snprintf(path, sizeof(path), "%s/garlic-control-linux-vm/kernels.bin", dir);
    struct stat st;
    if (n < 0 || (size_t)n >= sizeof(path) || stat(path, &st) || !S_ISREG(st.st_mode) ||
        st.st_size != 418232)
        return branch_fail(e, BNR_GATE_FAILED, "unexpected Garlic control file");
    bnr_bundle pkg;
    int rc = bnr_bundle_load(path, BNR_CONTROL_LINUX_BUNDLE_SHA256, &pkg, e);
    if (rc) return rc;
    bnr_bo *code = b->bo[CODE];
    bne_kernel *k = &b->kernel;
    const uint32_t local[3] = {THREADS, 1, 1};
    if (pkg.count != 130 || pkg.text_bytes != 411460 || pkg.text_bytes > code->size ||
        strcmp(pkg.text_sha256, BNR_CONTROL_LINUX_TEXT_SHA256))
        rc = branch_fail(e, BNR_GATE_FAILED, "unexpected Garlic control text");
    if (!rc) rc = bnr_bundle_kernel(&pkg, "copy_f32", code->gpu_va, 20, local, &k->device, e);
    if (!rc && (k->device.gpu_entry - code->gpu_va != 1280 || k->device.rsrc1 != 11272256 ||
                k->device.rsrc2 != 140 || k->device.user_sgprs != 6 || k->device.kernarg_sgpr != 4 ||
                k->device.lds_bytes || k->device.scratch_bytes))
        rc = branch_fail(e, BNR_GATE_FAILED, "copy_f32 ABI differs from pinned manifest");
    if (!rc) rc = bnr_bo_cpu_write_begin(code, e);
    if (!rc) {
        strcpy(k->symbol, "copy_f32");
        strcpy(k->interface_name, "memory.copy/f32/f32.garlic");
        strcpy(k->argument_spec, "ppu");
        strcpy(k->bundle_sha256, pkg.sha256);
        strcpy(k->source_sha256, "abdcf9c63e97450c83708b74845b172fad876f3db359791fdbfe1498559b78c1");
        k->entry_offset = 1280;
        memcpy(code->cpu, pkg.text, pkg.text_bytes);
        bnr_cpu_write_complete();
    }
    bnr_bundle_free(&pkg);
    return rc;
}

static int branch_policy(const bne_executor *x, bnr_error *e) {
    bne_submission_policy policy = {0};
    int rc = x->policy(x->policy_userdata, &policy, e);
    if (rc) return rc;
    return policy.level || policy.idle_gap_ms || !policy.max_prefill_tokens
        ? branch_fail(e, BNR_GOVERNOR_STOP, "copy not admitted") : 0;
}

int loyal_branch_open(const struct loyal_execution *run, const char *dir,
                      struct loyal_branch **out, bnr_error *e) {
    if (out) *out = NULL;
    if (!out || !dir || !*dir || !run || !run->arena || !run->host || !run->session ||
        !run->bindings ||
        !run->qualify || !run->cost || !run->cost->estimate ||
        run->max_submission_ns != BRANCH_CAP_NS || !run->wait_timeout_ns ||
        run->wait_timeout_ns > BRANCH_WAIT_NS)
        return branch_fail(e, BNR_GATE_FAILED, "invalid execution owner or caps");
    struct loyal_branch *b = calloc(1, sizeof(*b));
    if (!b) return branch_fail(e, BNR_INFRA, "allocation failed");
    b->run = *run;
    b->run.timing = NULL;
    b->session = run->session;
    int rc = layout(b, e);
    const bne_executor *x = &run->arena->executor;
    static const enum bnr_usage usage[NBO] = {BNR_STATE, BNR_STATE, BNR_CODE, BNR_KERNARGS, BNR_READBACK};
    const uint64_t bytes[NBO] = {PREFIX, PREFIX, CODE_BYTES, PAGE, PAGE};
    for (unsigned j = SAVED; !rc && j < NBO; ++j) {
        rc = branch_policy(x, e);
        if (!rc)
            rc = bnr_bo_alloc(x->device, bytes[j], PAGE, j == EOP ? BNR_GTT_CACHED : BNR_GTT_USWC,
                              usage[j], &b->bo[j], e);
        if (!rc) b->address[j] = b->bo[j]->gpu_va;
    }
    if (!rc) rc = bind_copy(b, dir, e);
    if (!rc) {
        b->buffers[LIVE] = (bne_buffer){.id=1, .bo=b->bo[LIVE], .bytes=PREFIX};
        b->buffers[SAVED] = (bne_buffer){.id=2, .bo=b->bo[SAVED], .bytes=PREFIX};
        rc = bne_executor_init(&b->copy, x->device, (bne_buffer_table){b->buffers, 2},
                               b->bo[ARGS], b->bo[EOP], b->bo, NBO, b->ib, 512,
                               x->policy, x->policy_userdata, e);
        if (!rc) {
            b->copy.measure_eop = !bnr_device_caps(x->device)->mock;
            rc = layout(b, e);
        }
    }
    if (rc) {
        bnr_error cleanup = {0};
        int failed = loyal_branch_close(b, &cleanup);
        if (failed) {
            *out = b;
            if (e) *e = cleanup;
            return failed;
        }
        return rc;
    }
    *out = b;
    return 0;
}

/* One fixed dispatch and one checked fence. Like the diagnostic calibration
 * probes, charge the full work ceiling, never a speculative model estimate. */
static int copy_prefix(struct loyal_branch *b, bool restore, bnr_error *e) {
    bne_executor *x = &b->copy;
    bne_arg args[] = {bne_ptr((bne_ref){restore ? 2 : 1, 0}),
                      bne_ptr((bne_ref){restore ? 1 : 2, 0}), bne_u32(PREFIX / 4)};
    int rc = branch_policy(x, e);
    if (!rc) rc = bnr_bo_cpu_write_begin(x->kernargs, e);
    if (!rc) rc = bne_executor_begin(x, e);
    if (!rc)
        rc = bne_call_emit((bne_sink){bne_executor_emit, x}, &b->kernel, -1, b->snap.committed,
                           PREFIX / (4 * THREADS), THREADS, args, 3, e);
    if (!rc) rc = bne_executor_submit(x, 0, 0, BRANCH_CAP_NS, e);
    if (!rc) rc = bne_executor_wait(x, b->run.wait_timeout_ns, e);
    if (rc && x->active && !x->fence.private_data) (void)bne_executor_discard(x, NULL);
    return rc;
}

int loyal_branch_save(struct loyal_branch *b, bnr_error *e) {
    if (!b || b->marked)
        return invalidate(b, branch_fail(e, BNR_GATE_FAILED, "invalid or nested save"));
    int rc = layout(b, e);
    if (!rc) rc = bne_session_snapshot(b->session, &b->snap, e);
    if (!rc) rc = b->run.qualify(b->run.ctx, &b->run, b->snap.committed, true, e);
    if (!rc && loyal_host_mark(b->run.host, &b->mark, b->snap.committed))
        rc = branch_fail(e, BNR_GATE_FAILED, "host not at a checkpoint boundary");
    if (!rc) rc = copy_prefix(b, false, e);
    if (!rc) b->marked = true;
    return invalidate(b, rc);
}

static int resolve_branch(struct loyal_branch *b, bool restore, bnr_error *e) {
    if (!b || !b->marked)
        return invalidate(b, branch_fail(e, BNR_GATE_FAILED, "missing checkpoint"));
    int rc = layout(b, e);
    bne_session rewound = *b->session;
    if (!rc) rc = bne_session_restore(&rewound, &b->snap, e);
    if (!rc && (b->snap.committed != b->mark.position || b->session->committed < b->snap.committed))
        rc = branch_fail(e, BNR_GATE_FAILED, "invalid checkpoint frontier");
    if (!rc) rc = b->run.qualify(b->run.ctx, &b->run, b->snap.committed, true, e);
    if (!rc && restore) rc = copy_prefix(b, true, e);
    if (!rc && loyal_host_resolve(b->run.host, &b->mark, b->session->committed, restore))
        rc = branch_fail(e, BNR_GATE_FAILED, "host rejected checkpoint");
    if (!rc) {
        if (restore) *b->session = rewound;
        b->marked = false;
    }
    return invalidate(b, rc);
}

int loyal_branch_accept(struct loyal_branch *b, bnr_error *e) { return resolve_branch(b, false, e); }
int loyal_branch_restore(struct loyal_branch *b, bnr_error *e) { return resolve_branch(b, true, e); }

int loyal_branch_retire(struct loyal_branch *b, uint64_t timeout, bnr_error *e) {
    if (!b || !b->copy.fence.private_data) return 0;
    if (!timeout || timeout > BRANCH_WAIT_NS)
        return branch_fail(e, BNR_GATE_FAILED, "invalid retirement timeout");
    return bne_executor_wait(&b->copy, timeout, e);
}

int loyal_branch_close(struct loyal_branch *b, bnr_error *e) {
    if (!b) return 0;
    if (b->copy.fence.private_data || b->copy.active)
        return branch_fail(e, BNR_INFRA, "retire copy fence before teardown");
    if (b->marked) (void)invalidate(b, BNR_GATE_FAILED);
    b->failed = true;
    for (unsigned j = NBO; j-- > SAVED;) {
        if (!b->bo[j]) continue;
        int rc = bnr_bo_free(b->bo[j], e);
        if (rc) return rc;
        b->bo[j] = NULL;
    }
    free(b);
    return 0;
}
