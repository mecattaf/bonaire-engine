/* SPDX-License-Identifier: GPL-3.0-only */
#define _POSIX_C_SOURCE 200809L
#include "engine_internal.h"
#include <errno.h>
#include <inttypes.h>
#include <limits.h>
#include <string.h>
#include <time.h>

static int failure(bnr_error *e, int status, const char *message) {
    if (e) {
        memset(e, 0, sizeof(*e));
        e->status = status;
        snprintf(e->message, sizeof(e->message), "%s", message);
    }
    return status;
}
bne_ref bne_ref_add(bne_ref r, uint64_t bytes) {
    if (UINT64_MAX - r.offset < bytes)
        return (bne_ref){0, UINT64_MAX};
    r.offset += bytes;
    return r;
}
bne_arg bne_ptr(bne_ref r) {
    return (bne_arg){.kind = BNE_POINTER, .value.ref = r};
}
bne_arg bne_nullable_ptr(bne_ref r) {
    return (bne_arg){.kind = BNE_POINTER, .allow_null = true, .value.ref = r};
}
bne_arg bne_u32(uint32_t v) {
    return (bne_arg){.kind = BNE_U32, .value.u32 = v};
}
bne_arg bne_u64(uint64_t v) {
    return (bne_arg){.kind = BNE_U64, .value.u64 = v};
}
bne_arg bne_f32(float v) {
    return (bne_arg){.kind = BNE_F32, .value.f32 = v};
}
static unsigned arg_width(enum bne_arg_kind kind) {
    return kind == BNE_POINTER || kind == BNE_U64 ? 8 : kind == BNE_U32 || kind == BNE_F32 ? 4 : 0;
}
int bne_call_size(const bne_call *c, size_t *bytes, bnr_error *e) {
    if (!c || !c->kernel || !bytes || c->argument_count > BNE_MAX_ARGS ||
        !memchr(c->kernel->symbol, 0, BNE_SYMBOL_BYTES) ||
        !memchr(c->kernel->interface_name, 0, BNE_INTERFACE_BYTES) || !c->kernel->symbol[0] ||
        !memchr(c->kernel->argument_spec, 0, BNE_MAX_ARGS + 1) ||
        strlen(c->kernel->argument_spec) != c->argument_count ||
        c->dependency != BNE_GARLIC_FLUSH_ACQUIRE)
        return failure(e, BNR_GATE_FAILED, "invalid bound call or kernel argument schema");
    size_t off = 0;
    for (unsigned i = 0; i < c->argument_count; ++i) {
        unsigned width = arg_width(c->arguments[i].kind);
        if (!width || c->kernel->argument_spec[i] != (char)c->arguments[i].kind)
            return failure(e, BNR_GATE_FAILED, "typed argument differs from package schema");
        off = (off + width - 1) & ~(size_t)(width - 1);
        off += width;
    }
    if (off > BNE_MAX_KERNARG_BYTES)
        return failure(e, BNR_GATE_FAILED, "kernel argument block exceeds policy");
    for (unsigned i = 0; i < 3; ++i)
        if (!c->groups[i] || !c->local[i])
            return failure(e, BNR_GATE_FAILED, "zero dispatch dimension");
    *bytes = off;
    return 0;
}
int bne_call_emit_range(bne_sink sink, const bne_kernel *k, int32_t layer, uint32_t pos,
                        uint32_t positions, uint32_t groups, uint32_t threads, const bne_arg *args,
                        unsigned count, bnr_error *e) {
    if (!sink.emit || count > BNE_MAX_ARGS || (count && !args))
        return failure(e, BNR_INFRA, "missing schedule sink or arguments");
    bne_call c = {.kernel = k,
                  .groups = {groups, 1, 1},
                  .local = {threads, 1, 1},
                  .position = pos,
                  .position_count = positions,
                  .layer = layer,
                  .dependency = BNE_GARLIC_FLUSH_ACQUIRE,
                  .argument_count = count};
    if (count)
        memcpy(c.arguments, args, count * sizeof(*args));
    size_t bytes;
    int rc = bne_call_size(&c, &bytes, e);
    return rc ? rc : sink.emit(sink.userdata, &c, e);
}
int bne_call_emit(bne_sink sink, const bne_kernel *k, int32_t layer, uint32_t pos, uint32_t groups,
                  uint32_t threads, const bne_arg *args, unsigned count, bnr_error *e) {
    return bne_call_emit_range(sink, k, layer, pos, 1, groups, threads, args, count, e);
}
static void store(unsigned char *p, uint64_t v, unsigned width) {
    for (unsigned i = 0; i < width; ++i)
        p[i] = (unsigned char)(v >> (8 * i));
}
int bne_call_pack(const bne_call *c, bne_resolve_fn resolve, void *userdata, unsigned char *out,
                  size_t capacity, size_t *used, bnr_error *e) {
    size_t required;
    int rc = bne_call_size(c, &required, e);
    if (rc)
        return rc;
    if (!out || capacity < required || !used)
        return failure(e, BNR_INFRA, "kernel argument output too small");
    memset(out, 0, required);
    size_t off = 0;
    for (unsigned i = 0; i < c->argument_count; ++i) {
        const bne_arg *a = &c->arguments[i];
        unsigned width = arg_width(a->kind);
        off = (off + width - 1) & ~(size_t)(width - 1);
        uint64_t value = 0;
        if (a->kind == BNE_POINTER) {
            if (!a->value.ref.buffer) {
                if (a->value.ref.offset || !a->allow_null)
                    return failure(e, BNR_GATE_FAILED, "missing required buffer reference");
            } else {
                if (!resolve)
                    return failure(e, BNR_INFRA, "pointer resolver required");
                rc = resolve(userdata, a->value.ref, &value, e);
                if (rc)
                    return rc;
            }
        } else if (a->kind == BNE_U64)
            value = a->value.u64;
        else if (a->kind == BNE_U32)
            value = a->value.u32;
        else {
            uint32_t bits;
            memcpy(&bits, &a->value.f32, 4);
            value = bits;
        }
        store(out + off, value, width);
        off += width;
    }
    *used = required;
    return 0;
}
int bne_resolve_buffer(void *userdata, bne_ref r, uint64_t *address, bnr_error *e) {
    const bne_buffer_table *t = userdata;
    if (!t || !address || !r.buffer)
        return failure(e, BNR_INFRA, "invalid symbolic buffer binding");
    for (size_t i = 0; i < t->count; ++i) {
        const bne_buffer *b = &t->buffers[i];
        if (b->id != r.buffer)
            continue;
        if (b->span) {
            uint64_t size = bnr_va_span_size(b->span);
            if (b->bo || r.offset >= b->bytes || b->offset > size || b->bytes > size - b->offset)
                return failure(e, BNR_GATE_FAILED, "buffer reference outside declared GPU span");
            return bnr_va_span_address(b->span, b->offset + r.offset, 1, address, e);
        }
        if (!b->bo || r.offset >= b->bytes || b->offset > b->bo->size ||
            b->bytes > b->bo->size - b->offset)
            return failure(e, BNR_GATE_FAILED, "buffer reference outside declared span");
        return bnr_bo_address(b->bo, b->offset + r.offset, 1, address, e);
    }
    return failure(e, BNR_GATE_FAILED, "buffer ID has no BO binding");
}
static void quote(FILE *f, const char *s) {
    fputc('"', f);
    for (const unsigned char *p = (const unsigned char *)s; *p; ++p) {
        if (*p == '"' || *p == '\\')
            fputc('\\', f);
        if (*p < 32)
            fprintf(f, "\\u%04x", *p);
        else
            fputc(*p, f);
    }
    fputc('"', f);
}
static void optional(FILE *f, const char *s) {
    if (s && s[0])
        quote(f, s);
    else
        fputs("null", f);
}
int bne_trace_header(FILE *f, const bne_trace_identity *id, bnr_error *e) {
    if (!f || !id || !id->target || !id->provenance)
        return failure(e, 20, "trace identity requires target and provenance");
    fputs("{\"schema_version\":1,\"record_type\":\"trace-identity\",\"engine_commit\":", f);
    optional(f, id->engine_commit);
    fputs(",\"source_repo\":", f);
    optional(f, id->source_repo);
    fputs(",\"source_pin\":", f);
    optional(f, id->source_pin);
    fputs(",\"source_sha256\":", f);
    optional(f, id->source_sha256);
    fputs(",\"bundle_sha256\":", f);
    optional(f, id->bundle_sha256);
    fputs(",\"text_sha256\":", f);
    optional(f, id->text_sha256);
    fputs(",\"descriptor_sha256\":", f);
    optional(f, id->descriptor_sha256);
    fputs(",\"target\":", f);
    quote(f, id->target);
    fputs(",\"provenance\":", f);
    quote(f, id->provenance);
    fputs("}\n", f);
    return ferror(f) ? failure(e, 20, "trace header write failed") : 0;
}
int bne_trace_json(FILE *f, const bne_call *c, bnr_error *e) {
    size_t bytes;
    int rc = bne_call_size(c, &bytes, e);
    if (rc)
        return rc;
    if (!f)
        return failure(e, 20, "missing trace stream");
    fputs("{\"symbol\":", f);
    quote(f, c->kernel->symbol);
    fputs(",\"interface\":", f);
    quote(f, c->kernel->interface_name);
    fprintf(f,
            ",\"layer\":%d,\"position\":%u,\"position_count\":%u,\"groups\":[%u,%u,%u],\"local\":[%"
            "u,%u,%u],\"barrier\":\"CS_PARTIAL_FLUSH+ACQUIRE_MEM(TCL1,KCACHE)\",\"kernarg_bytes\":%"
            "zu,\"kernel_key\":{\"bundle_sha256\":",
            c->layer, c->position, c->position_count, c->groups[0], c->groups[1], c->groups[2],
            c->local[0], c->local[1], c->local[2], bytes);
    optional(f, memchr(c->kernel->bundle_sha256, 0, 65) ? c->kernel->bundle_sha256 : NULL);
    fprintf(f,
            ",\"entry_offset\":%u,\"rsrc1\":%u,\"rsrc2\":%u,\"user_sgprs\":%u,\"kernarg_sgpr\":%u,"
            "\"lds_bytes\":%u,\"scratch_bytes\":%u,\"source_sha256\":",
            c->kernel->entry_offset, c->kernel->device.rsrc1, c->kernel->device.rsrc2,
            c->kernel->device.user_sgprs, c->kernel->device.kernarg_sgpr,
            c->kernel->device.lds_bytes, c->kernel->device.scratch_bytes);
    optional(f, memchr(c->kernel->source_sha256, 0, 65) ? c->kernel->source_sha256 : NULL);
    fputs("},\"arguments\":[", f);
    for (unsigned i = 0; i < c->argument_count; ++i) {
        if (i)
            fputc(',', f);
        const bne_arg *a = &c->arguments[i];
        if (a->kind == BNE_POINTER)
            fprintf(f, "{\"type\":\"buffer\",\"id\":%u,\"offset\":%" PRIu64 ",\"nullable\":%s}",
                    a->value.ref.buffer, a->value.ref.offset, a->allow_null ? "true" : "false");
        else if (a->kind == BNE_U64)
            fprintf(f, "{\"type\":\"u64\",\"value\":%" PRIu64 "}", a->value.u64);
        else if (a->kind == BNE_U32)
            fprintf(f, "{\"type\":\"u32\",\"value\":%u}", a->value.u32);
        else {
            uint32_t bits;
            memcpy(&bits, &a->value.f32, 4);
            fprintf(f, "{\"type\":\"f32\",\"bits\":%u}", bits);
        }
    }
    fputs("]}\n", f);
    return ferror(f) ? failure(e, 20, "dispatch trace write failed") : 0;
}
static bool contains(bnr_bo *const *resources, size_t count, bnr_bo *bo) {
    for (size_t i = 0; i < count; ++i)
        if (resources[i] == bo)
            return true;
    return false;
}
int bne_executor_init(bne_executor *x, bnr_device *d, bne_buffer_table table, bnr_bo *args,
                      bnr_bo *readback, bnr_bo *const *resources, size_t count, uint32_t *storage,
                      size_t capacity, bne_policy_fn policy, void *userdata, bnr_error *e) {
    if (!x || !d || !args || !readback || !resources || !count || !storage || !capacity ||
        !policy || !args->cpu || !readback->cpu || args->usage != BNR_KERNARGS ||
        readback->usage != BNR_READBACK || readback->size < 24 ||
        !contains(resources, count, args) || !contains(resources, count, readback))
        return failure(e, 20, "invalid executor ownership or policy");
    for (size_t i = 0; i < table.count; ++i) {
        if (!table.buffers || !table.buffers[i].id)
            return failure(e, 10, "invalid executor buffer table");
        const bne_buffer *b = &table.buffers[i];
        if (b->span) {
            if (b->bo)
                return failure(e, 10, "binding cannot name both a BO and GPU VA span");
            int rc = bnr_va_span_resources(b->span, b->offset, b->bytes, resources, count, e);
            if (rc)
                return rc;
        } else if (!contains(resources, count, b->bo))
            return failure(e, 10, "executor binding omitted from resource list");
        for (size_t j = 0; j < i; ++j)
            if (table.buffers[j].id == table.buffers[i].id)
                return failure(e, 10, "duplicate portable buffer ID");
    }
    memset(x, 0, sizeof(*x));
    x->device = d;
    x->table = table;
    x->kernargs = args;
    x->readback = readback;
    x->resources = resources;
    x->resource_count = count;
    x->policy = policy;
    x->policy_userdata = userdata;
    bnr_pm4_init(&x->ib, storage, capacity);
    return 0;
}
int bne_executor_begin(bne_executor *x, bnr_error *e) {
    if (!x || x->active || x->fence.private_data || x->poisoned)
        return failure(e, 20, "executor is busy or poisoned");
    if (x->measure_eop) {
        int begin = bnr_bo_cpu_write_begin(x->readback, e);
        if (begin)
            return begin;
        memset(x->readback->cpu, 0, 24);
    }
    x->ib.used_dw = 0;
    x->ib.begun = false;
    x->ib.finished = false;
    x->kernargs_used = 0;
    int rc = bnr_pm4_begin(&x->ib, x->readback->gpu_va, e);
    if (!rc)
        x->active = true;
    return rc;
}
int bne_executor_emit(void *userdata, const bne_call *c, bnr_error *e) {
    bne_executor *x = userdata;
    if (!x || !x->active || x->fence.private_data || x->poisoned)
        return failure(e, 20, "executor has no writable submission");
    unsigned char packed[BNE_MAX_KERNARG_BYTES];
    size_t bytes;
    int rc = bne_call_pack(c, bne_resolve_buffer, &x->table, packed, sizeof(packed), &bytes, e);
    if (rc)
        return rc;
    return bne_append_packed(x, c, packed, bytes, e);
}
int bne_append_packed(bne_executor *x, const bne_call *c, const unsigned char *packed,
                      size_t bytes, bnr_error *e) {
    if (!x || !x->active || x->fence.private_data || x->poisoned)
        return failure(e, 20, "executor has no writable submission");
    if (c->kernel->device.kernarg_size != bytes ||
        memcmp(c->local, c->kernel->device.local, sizeof(c->local)))
        return failure(e, 10, "compiled kernel arguments/local dimensions differ from call");
    size_t off = (x->kernargs_used + 63) & ~(size_t)63;
    if (off > x->kernargs->size || bytes > x->kernargs->size - off)
        return failure(e, 10, "submission kernarg BO exhausted");
    uint64_t gpu;
    int rc = bnr_bo_address(x->kernargs, off, bytes, &gpu, e);
    if (rc)
        return rc;
    memcpy((unsigned char *)x->kernargs->cpu + off, packed, bytes);
    rc = bnr_pm4_dispatch(&x->ib, &c->kernel->device, gpu, c->groups, e);
    if (!rc)
        x->kernargs_used = off + bytes;
    return rc;
}
static int policy(bne_executor *x, uint32_t prefill, bnr_error *e) {
    bne_submission_policy p = {0};
    int rc = x->policy(x->policy_userdata, &p, e);
    if (rc)
        return rc;
    if (p.level >= 3 || !p.max_prefill_tokens || prefill > p.max_prefill_tokens)
        return failure(e, 40, "governor rejects submission or prefill chunk");
    if (p.level == 2 && p.idle_gap_ms) {
        if (p.idle_gap_ms > 60000)
            return failure(e, 40, "governor gap exceeds bounded policy");
        struct timespec delay = {(time_t)(p.idle_gap_ms / 1000),
                                 (long)(p.idle_gap_ms % 1000) * 1000000};
        while (nanosleep(&delay, &delay)) {
            if (errno != EINTR)
                return failure(e, 20, "governor idle gap failed");
        }
        /* The governor can die or change level while the host yields. */
        rc = x->policy(x->policy_userdata, &p, e);
        if (rc)
            return rc;
        if (p.level >= 3 || !p.max_prefill_tokens || prefill > p.max_prefill_tokens)
            return failure(e, 40, "governor changed during idle gap");
    }
    return 0;
}
int bne_executor_submit(bne_executor *x, uint32_t tokens, uint32_t prefill, uint64_t cost,
                        bnr_error *e) {
    if (!x || !x->active || x->poisoned || x->fence.private_data)
        return failure(e, 20, "executor submission state invalid");
    int rc = policy(x, prefill, e);
    if (rc)
        return rc;
    rc = bnr_pm4_finish(&x->ib, x->readback->gpu_va + 8, x->readback->gpu_va + 16, 0x600df00d, e);
    if (rc)
        return rc;
    bnr_cpu_write_complete();
    rc = bnr_submit(x->device, &x->ib, x->resources, x->resource_count, tokens, cost, &x->fence, e);
    x->active = false;
    if (rc == BNR_INFRA)
        x->poisoned = true;
    return rc;
}
int bne_executor_wait(bne_executor *x, uint64_t timeout, bnr_error *e) {
    if (!x || !x->fence.private_data)
        return failure(e, 20, "executor has no outstanding fence");
    int rc = bnr_wait(x->device, &x->fence, timeout, e);
    if (rc)
        x->poisoned = true;
    if (x->fence.complete) {
        bnr_error release_error = {0};
        int released = bnr_fence_release(x->device, &x->fence, &release_error);
        if (released) {
            if (!rc && e)
                *e = release_error;
            return rc ? rc : released;
        }
        if (!rc)
            bnr_cpu_read_begin();
        if (!rc && x->measure_eop) {
            uint64_t begin, end;
            uint32_t label;
            const unsigned char *p = x->readback->cpu;
            memcpy(&begin, p, 8);
            memcpy(&end, p + 8, 8);
            memcpy(&label, p + 16, 4);
            if (!begin || end <= begin || end - begin > UINT64_C(50000000) ||
                label != 0x600df00d || x->eop_ticks > UINT64_MAX - (end - begin)) {
                x->poisoned = true;
                return failure(e, 10, "missing or out-of-range calibrated GPU interval");
            }
            x->eop_ticks += end - begin;
            x->eop_count++;
        }
    }
    return rc;
}
int bne_executor_discard(bne_executor *x, bnr_error *e) {
    if (!x || x->fence.private_data)
        return failure(e, 20, "cannot discard GPU-owned submission");
    x->active = false;
    x->kernargs_used = 0;
    x->ib.used_dw = 0;
    x->ib.begun = x->ib.finished = false;
    return 0;
}
static bool digest(const char *s) {
    if (!s || strlen(s) != 64)
        return false;
    for (unsigned i = 0; i < 64; ++i)
        if (!((s[i] >= '0' && s[i] <= '9') || (s[i] >= 'a' && s[i] <= 'f')))
            return false;
    return true;
}
int bne_session_init(bne_session *s, const char *hash, uint32_t cap, uint64_t bytes, bnr_error *e) {
    if (!s || !digest(hash) || !cap || cap > 24576 || !bytes)
        return failure(e, 10, "invalid model/state identity or context cap");
    memset(s, 0, sizeof(*s));
    memcpy(s->package_sha256, hash, 65);
    s->context_cap = cap;
    s->state_bytes = bytes;
    return 0;
}
int bne_session_begin(bne_session *s, uint32_t first, uint32_t count, bnr_error *e) {
    if (!s || s->in_flight || s->poisoned || s->committed > s->context_cap ||
        first != s->committed || !count || count > s->context_cap - s->committed)
        return failure(e, 10, "state frontier, capacity or ownership mismatch");
    s->pending = count;
    s->in_flight = true;
    return 0;
}
int bne_session_commit(bne_session *s, int completion, bnr_error *e) {
    if (!s || !s->in_flight)
        return failure(e, 20, "state has no pending transition");
    s->in_flight = false;
    if (completion) {
        s->poisoned = true;
        s->pending = 0;
        return failure(e, completion, "failed device transition poisons recurrent state");
    }
    s->committed += s->pending;
    s->pending = 0;
    return 0;
}
int bne_session_snapshot(const bne_session *s, bne_snapshot *snapshot, bnr_error *e) {
    if (!s || !snapshot || s->in_flight || s->poisoned)
        return failure(e, 10, "snapshot requires quiescent committed state");
    memcpy(snapshot->package_sha256, s->package_sha256, 65);
    snapshot->state_bytes = s->state_bytes;
    snapshot->committed = s->committed;
    return 0;
}
int bne_session_restore(bne_session *s, const bne_snapshot *snapshot, bnr_error *e) {
    if (!s || !snapshot || s->in_flight || s->poisoned || !digest(s->package_sha256) ||
        !digest(snapshot->package_sha256) || strcmp(s->package_sha256, snapshot->package_sha256) ||
        s->state_bytes != snapshot->state_bytes || snapshot->committed > s->context_cap)
        return failure(e, 10, "snapshot identity/layout/frontier mismatch");
    s->committed = snapshot->committed;
    return 0;
}
int bne_session_reset(bne_session *s, bnr_error *e) {
    if (!s || s->in_flight)
        return failure(e, 20, "cannot reset GPU-owned model state");
    s->committed = s->pending = 0;
    s->poisoned = false;
    return 0;
}
