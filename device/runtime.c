/* SPDX-License-Identifier: GPL-3.0-or-later */
#include "internal.h"
#include <errno.h>
#include <stdarg.h>
#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define MAX_BO (UINT64_C(256) << 20)
#define MAX_WORK_NS UINT64_C(500000000)
struct fence_data {
    bnr_device *device;
    bnr_bo *ib;
    bnr_bo **resources;
    size_t count;
};
int bnr_error_set(bnr_error *e, int status, int sys, const char *fmt, ...) {
    if (e) {
        memset(e, 0, sizeof(*e));
        e->status = status;
        e->system_errno = sys < 0 ? -sys : sys;
        va_list ap;
        va_start(ap, fmt);
        vsnprintf(e->message, sizeof(e->message), fmt, ap);
        va_end(ap);
    }
    return status;
}
static bool power2(uint64_t v) {
    return v && !(v & (v - 1));
}
static uint64_t align_up(uint64_t v, uint64_t a) {
    return (v + a - 1) & ~(a - 1);
}
int bnr_check_ledger(const bnr_caps *c, const bnr_gate *g, bnr_error *e) {
    if (!c || !g || !g->expected_gtt_bytes || !g->memtotal_bytes || !g->os_reserve_bytes ||
        !g->package_bytes)
        return bnr_error_set(
            e, BNR_GATE_FAILED, 0,
            "ledger requires expected GTT, MemTotal, OS reserve and package bytes");
    if (c->gtt_total != g->expected_gtt_bytes)
        return bnr_error_set(e, BNR_GATE_FAILED, 0,
                             "GTT total does not equal expected pages_limit * 4096");
    if (g->os_reserve_bytes >= g->memtotal_bytes)
        return bnr_error_set(e, BNR_GATE_FAILED, 0,
                             "package ledger exceeds MemTotal minus OS reserve");
    if (!g->placement_aware) {
        if (g->gtt_package_bytes || g->vram_package_bytes || g->host_package_bytes ||
            g->vram_reserve_bytes)
            return bnr_error_set(e, BNR_GATE_FAILED, 0,
                                 "placement fields require placement-aware ledger");
        if (g->package_bytes > g->memtotal_bytes - g->os_reserve_bytes)
            return bnr_error_set(e, BNR_GATE_FAILED, 0,
                                 "all-GTT package ledger exceeds MemTotal minus OS reserve");
    } else {
        if (g->gtt_package_bytes > UINT64_MAX - g->host_package_bytes ||
            g->gtt_package_bytes + g->host_package_bytes > UINT64_MAX - g->vram_package_bytes ||
            g->package_bytes !=
                g->gtt_package_bytes + g->host_package_bytes + g->vram_package_bytes)
            return bnr_error_set(e, BNR_GATE_FAILED, 0,
                                 "placement ledger sum differs from total package bytes");
        if (g->gtt_package_bytes + g->host_package_bytes >
                g->memtotal_bytes - g->os_reserve_bytes ||
            g->gtt_package_bytes > c->gtt_total)
            return bnr_error_set(e, BNR_GATE_FAILED, 0,
                                 "GTT/host package exceeds system-memory or GTT budget");
        if (g->vram_package_bytes &&
            (!g->vram_reserve_bytes || g->vram_reserve_bytes < c->vram_used_snapshot ||
             g->vram_reserve_bytes > c->vram_total ||
             g->vram_package_bytes > c->vram_total - g->vram_reserve_bytes))
            return bnr_error_set(e, BNR_GATE_FAILED, 0,
                                 "VRAM package exceeds carveout minus measured reserve");
    }
    return BNR_OK;
}
const bnr_caps *bnr_device_caps(const bnr_device *d) {
    return d ? &d->caps : NULL;
}
int bnr_device_set_gate(bnr_device *d, const bnr_gate *g, bnr_error *e) {
    if (!d || d->fence_count || d->bo_count || d->span_count)
        return bnr_error_set(e, BNR_INFRA, EBUSY, "set ledger before allocating resources");
    int rc = bnr_check_ledger(&d->caps, g, e);
    if (rc)
        return rc;
    if (!g->lease_check)
        return bnr_error_set(e, BNR_GOVERNOR_STOP, 0, "submission lease callback is required");
    d->gate = *g;
    d->gated = true;
    return BNR_OK;
}
int bnr_device_open(const char *node, const bnr_gate *g, bnr_device **out, bnr_error *e) {
    if (!out || !node)
        return bnr_error_set(e, BNR_INFRA, EINVAL, "device output and render node are required");
    *out = NULL;
    bnr_device *d = calloc(1, sizeof(*d));
    if (!d)
        return bnr_error_set(e, BNR_INFRA, ENOMEM, "allocating device state");
    int rc = bnr_backend_open(node, d, e);
    if (!rc && g)
        rc = bnr_device_set_gate(d, g, e);
    if (rc) {
        if (d->ops)
            d->ops->close(d->backend);
        free(d);
        return rc;
    }
    *out = d;
    return BNR_OK;
}
int bnr_device_reserve_ib(bnr_device *d, size_t max_dw, bnr_error *e) {
    if (!d || !d->gated || d->reserved_ib || d->fence_count || !max_dw || max_dw > MAX_BO / 4)
        return bnr_error_set(e, BNR_GATE_FAILED, EINVAL, "invalid serial IB reservation");
    uint64_t size = d->caps.ib_size_alignment ? d->caps.ib_size_alignment : 32;
    uint64_t start = d->caps.ib_start_alignment ? d->caps.ib_start_alignment : 256;
    if (!power2(size) || !power2(start) || size > MAX_BO || start > MAX_BO)
        return bnr_error_set(e, BNR_UNSUPPORTED, 0, "unsupported kernel IB alignment");
    int rc = bnr_bo_alloc(d, align_up(max_dw * 4, size), start, BNR_GTT_USWC, BNR_IB,
                          &d->reserved_ib, e);
    if (!rc)
        d->reserved_ib_dw = max_dw;
    return rc;
}
int bnr_device_close(bnr_device *d, bnr_error *e) {
    if (!d)
        return BNR_OK;
    if (d->bo_count != (size_t)(d->reserved_ib != NULL) || d->fence_count || d->span_count)
        return bnr_error_set(e, BNR_INFRA, EBUSY, "device still owns buffers or fences");
    if (d->reserved_ib) {
        int rc = bnr_bo_free(d->reserved_ib, e);
        if (rc) {
            d->poisoned = true;
            return rc;
        }
    }
    d->ops->close(d->backend);
    free(d);
    return BNR_OK;
}
void bnr_cpu_write_complete(void) {
#if defined(__x86_64__)
    __asm__ volatile("sfence" ::: "memory");
#else
    atomic_thread_fence(memory_order_seq_cst);
#endif
}
void bnr_cpu_read_begin(void) {
#if defined(__x86_64__)
    __asm__ volatile("mfence\n\tlfence" ::: "memory");
#else
    atomic_thread_fence(memory_order_seq_cst);
#endif
}
static int bo_alloc_at(bnr_device *d, bnr_va_span *span, uint64_t span_offset, uint64_t bytes,
                       uint64_t alignment, enum bnr_domain domain, enum bnr_usage usage,
                       bnr_bo **out, bnr_error *e) {
    if (!d || !out || !bytes || bytes > MAX_BO || !power2(alignment) || alignment > MAX_BO ||
        domain < BNR_GTT_USWC || domain > BNR_GTT_CACHED || usage < BNR_WEIGHTS ||
        usage > BNR_READBACK)
        return bnr_error_set(e, BNR_GATE_FAILED, EINVAL,
                             "invalid BO size, alignment, domain or usage");
    *out = NULL;
    if (d->poisoned)
        return bnr_error_set(e, BNR_INFRA, EIO,
                             "device poisoned by timeout/reset; inspect returned evidence");
    if (domain == BNR_GTT_CACHED && usage != BNR_READBACK)
        return bnr_error_set(e, BNR_GATE_FAILED, 0,
                             "cached GTT is restricted to readback, never weights/state/code");
    if (usage == BNR_READBACK && domain != BNR_GTT_CACHED)
        return bnr_error_set(e, BNR_GATE_FAILED, 0, "readback requires cached GTT");
    if (alignment < 4096)
        alignment = 4096;
    bytes = align_up(bytes, 4096);
    if (span) {
        if (span->device != d || !span->va_handle || span_offset > span->size ||
            bytes > span->size - span_offset || ((span->gpu_va + span_offset) & (alignment - 1)))
            return bnr_error_set(e, BNR_GATE_FAILED, ERANGE,
                                 "BO extent/alignment is outside reserved GPU VA span");
        for (bnr_bo *other = span->children; other;) {
            struct bnr_bo_private *op = other->private_data;
            if (span_offset < op->span_offset + other->size &&
                op->span_offset < span_offset + bytes)
                return bnr_error_set(e, BNR_GATE_FAILED, EINVAL,
                                     "BO extents overlap inside GPU VA span");
            other = op->span_next;
        }
    }
    const uint64_t used = domain == BNR_VRAM ? d->vram_bytes : d->gtt_bytes;
    if (d->gated) {
        if (d->gate.placement_aware) {
            uint64_t budget =
                domain == BNR_VRAM ? d->gate.vram_package_bytes : d->gate.gtt_package_bytes;
            if (used > budget || bytes > budget - used)
                return bnr_error_set(e, BNR_GATE_FAILED, ENOMEM,
                                     "BO allocation exceeds placement-specific package budget");
        } else if (d->allocated_bytes > d->gate.package_bytes ||
                   bytes > d->gate.package_bytes - d->allocated_bytes ||
                   d->allocated_bytes > d->gate.memtotal_bytes - d->gate.os_reserve_bytes ||
                   bytes > d->gate.memtotal_bytes - d->gate.os_reserve_bytes - d->allocated_bytes)
            return bnr_error_set(e, BNR_GATE_FAILED, ENOMEM,
                                 "BO allocation exceeds runtime ledger budget");
    }
    uint64_t available = domain == BNR_VRAM ? d->caps.vram_total : d->caps.gtt_total;
    if (d->gated && d->gate.placement_aware && domain == BNR_VRAM)
        available -= d->gate.vram_reserve_bytes;
    if (used > available || bytes > available - used)
        return bnr_error_set(e, BNR_GATE_FAILED, ENOMEM,
                             "BO allocation exceeds queried domain capacity");
    bnr_bo *b = calloc(1, sizeof(*b));
    struct bnr_bo_private *p = calloc(1, sizeof(*p));
    if (!b || !p) {
        free(b);
        free(p);
        return bnr_error_set(e, BNR_INFRA, ENOMEM, "allocating BO state");
    }
    b->size = bytes;
    b->domain = domain;
    b->usage = usage;
    b->private_data = p;
    p->device = d;
    /* UAPI: CPU_GTT_USWC=1<<2; CPU_ACCESS_REQUIRED=1<<0. */
    b->flags = domain == BNR_GTT_USWC ? (1u << 2) : domain == BNR_VRAM ? 1u : 0u;
    int rc = d->ops->alloc(d->backend, bytes, alignment, domain, b->flags, &p->handle);
    if (rc)
        goto fail;
    rc = d->ops->cpu_map(p->handle, &b->cpu);
    if (rc)
        goto fail;
    p->cpu_mapped = true;
    if (span)
        b->gpu_va = span->gpu_va + span_offset;
    else {
        rc = d->ops->va_alloc(d->backend, bytes, alignment, &b->gpu_va, &p->va_handle);
        if (rc)
            goto fail;
    }
    rc = d->ops->va_map(p->handle, bytes, b->gpu_va);
    if (rc)
        goto fail;
    p->gpu_mapped = true;
    if (!b->gpu_va || b->gpu_va >= (UINT64_C(1) << 48) || (b->gpu_va & (alignment - 1))) {
        rc = -ERANGE;
        goto fail;
    }
    d->allocated_bytes += bytes;
    d->bo_count++;
    if (domain == BNR_VRAM)
        d->vram_bytes += bytes;
    else
        d->gtt_bytes += bytes;
    if (span) {
        p->span = span;
        p->span_offset = span_offset;
        p->span_next = span->children;
        span->children = b;
        span->bo_count++;
    }
    *out = b;
    return BNR_OK;
fail: {
    int cleanup = 0, r;
    if (p->gpu_mapped && (r = d->ops->va_unmap(p->handle, bytes, b->gpu_va)))
        cleanup = r;
    if (p->va_handle && (r = d->ops->va_free(p->va_handle)))
        cleanup = r;
    if (p->cpu_mapped && (r = d->ops->cpu_unmap(p->handle)))
        cleanup = r;
    if (p->handle && (r = d->ops->free(p->handle)))
        cleanup = r;
    if (cleanup) {
        d->poisoned = true;
        free(p);
        free(b);
        return bnr_error_set(e, BNR_INFRA, cleanup,
                             "BO allocation failed (%d), cleanup also failed (%d); device poisoned",
                             rc, cleanup);
    }
}
    free(p);
    free(b);
    return bnr_error_set(e, BNR_INFRA, rc, "BO allocation/map failed (%d)", rc);
}
int bnr_bo_alloc(bnr_device *d, uint64_t bytes, uint64_t alignment, enum bnr_domain domain,
                 enum bnr_usage usage, bnr_bo **out, bnr_error *e) {
    return bo_alloc_at(d, NULL, 0, bytes, alignment, domain, usage, out, e);
}
int bnr_va_span_alloc(bnr_device *d, uint64_t bytes, uint64_t alignment, bnr_va_span **out,
                      bnr_error *e) {
    if (!d || !out || !bytes || bytes > (UINT64_C(1) << 40) || !power2(alignment) ||
        alignment > MAX_BO)
        return bnr_error_set(e, BNR_GATE_FAILED, EINVAL, "invalid GPU VA span size/alignment");
    *out = NULL;
    if (d->poisoned)
        return bnr_error_set(e, BNR_INFRA, EIO, "device poisoned; cannot reserve GPU VA span");
    if (alignment < 4096)
        alignment = 4096;
    bytes = align_up(bytes, 4096);
    bnr_va_span *span = calloc(1, sizeof(*span));
    if (!span)
        return bnr_error_set(e, BNR_INFRA, ENOMEM, "allocating GPU VA span state");
    span->device = d;
    span->size = bytes;
    int rc = d->ops->va_alloc(d->backend, bytes, alignment, &span->gpu_va, &span->va_handle);
    if (!rc && (!span->gpu_va || (span->gpu_va & (alignment - 1)) ||
                span->gpu_va >= (UINT64_C(1) << 48) || bytes > (UINT64_C(1) << 48) - span->gpu_va))
        rc = -ERANGE;
    if (rc) {
        int cleanup = span->va_handle ? d->ops->va_free(span->va_handle) : 0;
        if (cleanup)
            d->poisoned = true;
        free(span);
        return bnr_error_set(e, BNR_INFRA, cleanup ? cleanup : rc,
                             "GPU VA span reservation failed (%d), cleanup (%d)", rc, cleanup);
    }
    d->span_count++;
    *out = span;
    return BNR_OK;
}
int bnr_bo_alloc_in_span(bnr_va_span *span, uint64_t offset, uint64_t bytes, uint64_t alignment,
                         enum bnr_domain domain, enum bnr_usage usage, bnr_bo **out, bnr_error *e) {
    if (!span)
        return bnr_error_set(e, BNR_GATE_FAILED, EINVAL, "GPU VA span is required");
    return bo_alloc_at(span->device, span, offset, bytes, alignment, domain, usage, out, e);
}
int bnr_va_span_free(bnr_va_span *span, bnr_error *e) {
    if (!span)
        return BNR_OK;
    if (!span->device || !span->va_handle)
        return bnr_error_set(e, BNR_INFRA, EINVAL, "invalid GPU VA span");
    if (span->bo_count || span->children)
        return bnr_error_set(e, BNR_INFRA, EBUSY, "GPU VA span still owns live BO mappings");
    int rc = span->device->ops->va_free(span->va_handle);
    if (rc) {
        span->device->poisoned = true;
        return bnr_error_set(e, BNR_INFRA, rc, "GPU VA span free failed; reservation retained");
    }
    span->device->span_count--;
    free(span);
    return BNR_OK;
}
uint64_t bnr_va_span_size(const bnr_va_span *span) {
    return span ? span->size : 0;
}
size_t bnr_va_span_bo_count(const bnr_va_span *span) {
    return span ? span->bo_count : 0;
}
bnr_bo *bnr_va_span_bo_at(const bnr_va_span *span, size_t index) {
    if (!span)
        return NULL;
    for (bnr_bo *b = span->children; b;) {
        if (!index--)
            return b;
        b = ((struct bnr_bo_private *)b->private_data)->span_next;
    }
    return NULL;
}
static bnr_bo *span_covering(const bnr_va_span *span, uint64_t offset) {
    for (bnr_bo *b = span->children; b;) {
        struct bnr_bo_private *p = b->private_data;
        if (p->gpu_mapped && offset >= p->span_offset && offset - p->span_offset < b->size)
            return b;
        b = p->span_next;
    }
    return NULL;
}
int bnr_va_span_address(const bnr_va_span *span, uint64_t offset, uint64_t bytes, uint64_t *address,
                        bnr_error *e) {
    if (!span || !address || !bytes || offset > span->size || bytes > span->size - offset)
        return bnr_error_set(e, BNR_GATE_FAILED, ERANGE, "binding extent is outside GPU VA span");
    uint64_t current = offset, end = offset + bytes;
    while (current < end) {
        bnr_bo *b = span_covering(span, current);
        if (!b)
            return bnr_error_set(e, BNR_GATE_FAILED, ERANGE,
                                 "binding extent crosses an unmapped GPU VA hole");
        struct bnr_bo_private *p = b->private_data;
        uint64_t stop = p->span_offset + b->size;
        current = stop < end ? stop : end;
    }
    *address = span->gpu_va + offset;
    return BNR_OK;
}
int bnr_va_span_resources(const bnr_va_span *span, uint64_t offset, uint64_t bytes,
                          bnr_bo *const *resources, size_t count, bnr_error *e) {
    uint64_t address;
    int rc = bnr_va_span_address(span, offset, bytes, &address, e);
    if (rc)
        return rc;
    if (!resources)
        return bnr_error_set(e, BNR_GATE_FAILED, EINVAL, "GPU VA span requires backing resources");
    uint64_t current = offset, end = offset + bytes;
    while (current < end) {
        bnr_bo *b = span_covering(span, current);
        bool found = false;
        for (size_t i = 0; i < count; i++)
            if (resources[i] == b) {
                found = true;
                break;
            }
        if (!found)
            return bnr_error_set(e, BNR_GATE_FAILED, EINVAL,
                                 "GPU VA span backing BO missing from submission resources");
        struct bnr_bo_private *p = b->private_data;
        uint64_t stop = p->span_offset + b->size;
        current = stop < end ? stop : end;
    }
    return BNR_OK;
}
/* A serial reservation owns at most one libdrm list. The handles are a
 * snapshot, never a borrowed caller array. libdrm retains its list on a
 * failed destroy, so keep the snapshot for teardown and refuse new work. */
static int drop_list(bnr_device *d, bnr_error *e) {
    int rc = d->ops->list_destroy(d->reserved_list);
    if (rc) {
        d->poisoned = true;
        return bnr_error_set(e, BNR_INFRA, rc, "destroying BO list failed; resources retained");
    }
    free(d->list_handles);
    d->list_handles = NULL;
    d->reserved_list = NULL;
    d->list_count = 0;
    return BNR_OK;
}
int bnr_bo_free(bnr_bo *b, bnr_error *e) {
    if (!b)
        return BNR_OK;
    struct bnr_bo_private *p = b->private_data;
    if (!p || !p->device)
        return bnr_error_set(e, BNR_INFRA, EINVAL, "invalid BO");
    bnr_device *d = p->device;
    if (p->references)
        return bnr_error_set(e, BNR_INFRA, EBUSY, "BO retained by an outstanding fence");
    int rc = 0;
    /* Invalidate before unmapping, even if a future BO reuses the handle. */
    for (size_t i = 0; i < d->list_count; i++)
        if (d->list_handles[i] == p->handle) {
            rc = drop_list(d, e);
            if (rc)
                return rc;
            break;
        }
    if (p->gpu_mapped) {
        rc = d->ops->va_unmap(p->handle, b->size, b->gpu_va);
        if (rc)
            return bnr_error_set(e, BNR_INFRA, rc, "unmapping GPU VA failed; BO retained");
        p->gpu_mapped = false;
    }
    if (p->va_handle) {
        rc = d->ops->va_free(p->va_handle);
        if (rc) {
            d->poisoned = true;
            return bnr_error_set(e, BNR_INFRA, rc, "freeing GPU VA failed; device retained");
        }
        p->va_handle = NULL;
    }
    if (p->cpu_mapped) {
        rc = d->ops->cpu_unmap(p->handle);
        if (rc) {
            d->poisoned = true;
            return bnr_error_set(e, BNR_INFRA, rc, "unmapping CPU BO failed; device retained");
        }
        p->cpu_mapped = false;
        b->cpu = NULL;
    }
    rc = d->ops->free(p->handle);
    if (rc) {
        d->poisoned = true;
        return bnr_error_set(e, BNR_INFRA, rc, "freeing BO failed; device retained");
    }
    d->allocated_bytes -= b->size;
    d->bo_count--;
    if (b->domain == BNR_VRAM)
        d->vram_bytes -= b->size;
    else
        d->gtt_bytes -= b->size;
    if (p->span) {
        bnr_bo **link = &p->span->children;
        while (*link && *link != b)
            link = &((struct bnr_bo_private *)(*link)->private_data)->span_next;
        if (*link == b)
            *link = p->span_next;
        p->span->bo_count--;
    }
    free(p);
    free(b);
    return BNR_OK;
}
int bnr_bo_cpu_write_begin(bnr_bo *b, bnr_error *e) {
    struct bnr_bo_private *p = b ? b->private_data : NULL;
    if (!p || !p->device || !p->cpu_mapped || !b->cpu || !p->gpu_mapped)
        return bnr_error_set(e, BNR_INFRA, EINVAL, "BO has no live writable CPU/GPU mapping");
    if (p->references)
        return bnr_error_set(e, BNR_INFRA, EBUSY, "CPU write would race outstanding GPU work");
    if (p->device->poisoned)
        return bnr_error_set(e, BNR_INFRA, EIO, "device is poisoned; refusing model writes");
    return BNR_OK;
}
int bnr_bo_address(const bnr_bo *b, uint64_t offset, uint64_t bytes, uint64_t *va, bnr_error *e) {
    if (!b || !va || offset > b->size || bytes > b->size - offset ||
        b->gpu_va > UINT64_MAX - offset)
        return bnr_error_set(e, BNR_GATE_FAILED, ERANGE, "buffer binding is outside BO");
    *va = b->gpu_va + offset;
    return BNR_OK;
}
static bool resource_has(bnr_bo *const *resources, size_t n, uint64_t address, uint64_t bytes,
                         enum bnr_usage usage) {
    for (size_t i = 0; i < n; i++) {
        const bnr_bo *b = resources[i];
        if (b->usage == usage && address >= b->gpu_va && address - b->gpu_va <= b->size &&
            bytes <= b->size - (address - b->gpu_va))
            return true;
    }
    return false;
}
/* Reject accidental CPU pointers, omitted BOs, unsupported registers and
 * broken barriers before any ioctl can make an invalid stream a GPU fault.
 * Kernarg pointer schemas are separately checked by the package/graph layer. */
static int validate_stream(const bnr_pm4 *ib, bnr_bo *const *resources, size_t n, bnr_error *e) {
    bool program = false, rsrc = false, local = false, user = false, label = false;
    unsigned dependency = 0;
    for (size_t at = 0; at < ib->used_dw;) {
        uint32_t header = ib->words[at];
        size_t payload = ((header >> 16) & 0x3fffu) + 1;
        uint32_t op = (header >> 8) & 255u;
        if ((header >> 30) != 3 || (header & 0xfdu) || payload > ib->used_dw - at - 1 || label)
            return bnr_error_set(e, BNR_GATE_FAILED, EINVAL,
                                 "malformed/unsupported packet at dword %zu", at);
        const uint32_t *v = ib->words + at + 1;
        if (dependency == 1 && op != 0x46)
            return bnr_error_set(e, BNR_GATE_FAILED, EINVAL,
                                 "dispatch lacks immediate CS_PARTIAL_FLUSH");
        if (dependency == 2 && op != 0x58)
            return bnr_error_set(e, BNR_GATE_FAILED, EINVAL, "CS_PARTIAL_FLUSH lacks ACQUIRE_MEM");
        switch (op) {
        case 0x76: {
            if (header & 2u || payload < 2)
                goto invalid_packet;
            uint32_t reg = v[0];
            if ((reg == 0x204 || reg == 0x21b) && payload == 4) {
                if (v[1] || v[2] || v[3])
                    goto invalid_packet;
            } else if ((reg == 0x215 || reg == 0x218) && payload == 2) {
                if (v[1])
                    goto invalid_packet;
            } else if (reg == 0x216 && payload == 3) {
                if (v[1] != 0xffffffff || v[2] != 0xffffffff)
                    goto invalid_packet;
            } else if (reg == 0x20c && payload == 3) {
                if (v[2] > 255u)
                    goto invalid_packet;
                uint64_t address = ((uint64_t)v[1] << 8) | ((uint64_t)v[2] << 40);
                if (!resource_has(resources, n, address, 1, BNR_CODE))
                    return bnr_error_set(e, BNR_GATE_FAILED, EINVAL,
                                         "program address is not in a submitted code BO");
                program = true;
            } else if (reg == 0x212 && payload == 3) {
                if ((v[2] & 1u) || ((v[2] >> 1) & 31u) != 6 || ((v[2] >> 15) & 511u) > 64)
                    goto invalid_packet;
                rsrc = true;
            } else if (reg == 0x207 && payload == 4) {
                if (!v[1] || !v[2] || !v[3] || v[1] > 1024 || v[2] > 1024 || v[3] > 1024 ||
                    (uint64_t)v[1] * v[2] * v[3] > 1024)
                    goto invalid_packet;
                local = true;
            } else if (reg == 0x240 && payload == 7) {
                if (v[1] || v[2] || v[3] || v[4])
                    goto invalid_packet;
                uint64_t address = v[5] | ((uint64_t)v[6] << 32);
                if ((address & 63u) || !resource_has(resources, n, address, 1, BNR_KERNARGS))
                    return bnr_error_set(e, BNR_GATE_FAILED, EINVAL,
                                         "kernarg address is not in a submitted kernarg BO");
                user = true;
            } else
                goto invalid_packet;
            break;
        }
        case 0x15:
            if (!(header & 2u) || payload != 4 || !v[0] || !v[1] || !v[2] || v[3] != 1 ||
                !program || !rsrc || !local || !user)
                goto invalid_packet;
            program = rsrc = local = user = false;
            dependency = 1;
            break;
        case 0x46:
            if ((header & 2u) || payload != 1 || v[0] != 0x407)
                goto invalid_packet;
            dependency = 2;
            break;
        case 0x58:
            if ((header & 2u) || payload != 6 || (v[0] != 0x28c00000 && v[0] != 0x08400000) ||
                v[1] != 0xffffffff || v[2] || v[3] || v[4] || v[5] != 10)
                goto invalid_packet;
            if (dependency == 2 && v[0] != 0x08400000)
                goto invalid_packet;
            dependency = 0;
            break;
        case 0x47: {
            if ((header & 2u) || payload != 5 || (v[2] & 0x1fff0000u))
                goto invalid_packet;
            uint64_t address = v[1] | ((uint64_t)(v[2] & 0xffffu) << 32);
            uint32_t selector = v[2] >> 29;
            bool stamp = selector == 3 && (v[0] == 0x528 || v[0] == 0x514);
            bool end = selector == 1 && v[0] == 0x38514;
            if ((!stamp && !end) || (stamp && (address & 7u)) || (end && (address & 3u)) || v[4] ||
                !resource_has(resources, n, address, stamp ? 8 : 4, BNR_READBACK))
                return bnr_error_set(e, BNR_GATE_FAILED, EINVAL,
                                     "EOP address/event is not a valid submitted readback binding");
            if (end)
                label = true;
            break;
        }
        default:
            goto invalid_packet;
        }
        at += payload + 1;
        continue;
    invalid_packet:
        return bnr_error_set(e, BNR_GATE_FAILED, EINVAL,
                             "unsupported packet/register encoding at dword %zu", at);
    }
    if (!label || dependency)
        return bnr_error_set(e, BNR_GATE_FAILED, EINVAL,
                             "PM4 stream lacks final EOP label or complete dependency barrier");
    return BNR_OK;
}
static int prepare_list(bnr_device *d, void **handles, size_t count, bnr_error *e) {
    if (d->reserved_list) {
        if (count == d->list_count && !memcmp(handles, d->list_handles, count * sizeof(*handles)))
            return BNR_OK;
        int rc = drop_list(d, e);
        if (rc)
            return rc;
    }
    void *list = NULL;
    int rc = d->ops->list_create(d->backend, handles, count, &list);
    if (rc)
        return bnr_error_set(e, BNR_INFRA, rc, "creating reserved BO list failed");
    d->reserved_list = list;
    d->list_handles = handles;
    d->list_count = count;
    return BNR_OK;
}
int bnr_submit(bnr_device *d, const bnr_pm4 *ib, bnr_bo *const *resources, size_t n,
               uint32_t tokens, uint64_t work, bnr_fence *f, bnr_error *e) {
    if (!d || !ib || !f || !ib->begun || !ib->finished || !ib->used_dw ||
        ib->used_dw > ib->capacity_dw || ib->used_dw > UINT32_MAX / 4 || !n || !resources ||
        n > 4096 || !work || work > MAX_WORK_NS || tokens > 10)
        return bnr_error_set(e, BNR_GATE_FAILED, EINVAL,
                             "invalid submission or work/token cap exceeded");
    if (d->poisoned)
        return bnr_error_set(e, BNR_INFRA, EIO,
                             "device poisoned by timeout/reset; refusing new work");
    if (!d->gated)
        return bnr_error_set(e, BNR_GATE_FAILED, 0, "device ledger was not qualified");
    if (!d->gate.lease_check || d->gate.lease_check(d->gate.lease_userdata))
        return bnr_error_set(e, BNR_GOVERNOR_STOP, 0, "governor lease missing, stale or stopped");
    if (d->fence_count)
        return bnr_error_set(e, BNR_INFRA, EBUSY,
                             "retire previous submission before reusing runtime");
    if (f->private_data)
        return bnr_error_set(e, BNR_INFRA, EBUSY, "fence output is already live");
    for (size_t i = 0; i < n; i++) {
        if (!resources[i] || !resources[i]->private_data ||
            ((struct bnr_bo_private *)resources[i]->private_data)->device != d)
            return bnr_error_set(e, BNR_GATE_FAILED, EINVAL,
                                 "submission resource belongs to another device");
        for (size_t j = 0; j < i; j++)
            if (resources[j] == resources[i])
                return bnr_error_set(e, BNR_GATE_FAILED, EINVAL, "duplicate submission BO");
    }
    int validation = validate_stream(ib, resources, n, e);
    if (validation)
        return validation;
    struct fence_data *p = calloc(1, sizeof(*p));
    void **handles = calloc(n + 1, sizeof(*handles));
    if (!p || !handles) {
        free(p);
        free(handles);
        return bnr_error_set(e, BNR_INFRA, ENOMEM, "allocating fence state");
    }
    p->resources = calloc(n, sizeof(*p->resources));
    if (!p->resources) {
        free(p);
        free(handles);
        return bnr_error_set(e, BNR_INFRA, ENOMEM, "allocating retained BO list");
    }
    uint64_t size_align = d->caps.ib_size_alignment ? d->caps.ib_size_alignment : 32;
    uint64_t start_align = d->caps.ib_start_alignment ? d->caps.ib_start_alignment : 256;
    if (!power2(size_align) || !power2(start_align) || size_align > MAX_BO ||
        start_align > MAX_BO) {
        free(p->resources);
        free(p);
        free(handles);
        return bnr_error_set(e, BNR_UNSUPPORTED, 0, "unsupported kernel IB alignment");
    }
    uint64_t padded = align_up(ib->used_dw * 4, size_align);
    /* The per-device fence check above serializes command-buffer reuse.
     * Keep validation, both lease checks, CPU publication and reference
     * ownership identical to the one-shot IB path. */
    int rc;
    if (d->reserved_ib) {
        p->ib = d->reserved_ib;
        rc = ib->used_dw > d->reserved_ib_dw || padded > p->ib->size
                 ? bnr_error_set(e, BNR_GATE_FAILED, ERANGE, "submission exceeds reserved IB")
                 : bnr_bo_cpu_write_begin(p->ib, e);
    } else {
        rc = bnr_bo_alloc(d, padded, start_align, BNR_GTT_USWC, BNR_IB, &p->ib, e);
    }
    if (rc) {
        free(p->resources);
        free(p);
        free(handles);
        return rc;
    }
    memcpy(p->ib->cpu, ib->words, ib->used_dw * 4);
    uint32_t *words = p->ib->cpu;
    for (size_t j = ib->used_dw; j < padded / 4; j++)
        words[j] = 0xffff1000; /* type-3 one-DW NOP */
    for (size_t i = 0; i < n; i++) {
        p->resources[i] = resources[i];
        handles[i] = ((struct bnr_bo_private *)resources[i]->private_data)->handle;
    }
    handles[n] = ((struct bnr_bo_private *)p->ib->private_data)->handle;
    bnr_cpu_write_complete();
    if (d->reserved_ib) {
        rc = prepare_list(d, handles, n + 1, e);
        if (handles != d->list_handles)
            free(handles);
        if (rc) {
            free(p->resources);
            free(p);
            return rc;
        }
        handles = d->list_handles;
    }
    /* Stream validation and IB allocation/mapping can block. A lease that
     * was fresh before that work may have expired or been revoked by now.
     * Nothing is in flight yet, so refuse and release only this private IB. */
    if (d->gate.lease_check(d->gate.lease_userdata)) {
        bnr_error cleanup_error = {0};
        int cleanup = d->reserved_ib ? 0 : bnr_bo_free(p->ib, &cleanup_error);
        if (!d->reserved_ib)
            free(handles);
        free(p->resources);
        free(p);
        if (d->reserved_list && drop_list(d, e))
            return BNR_INFRA;
        if (cleanup) {
            d->poisoned = true;
            return bnr_error_set(e, BNR_INFRA, cleanup,
                                 "governor stopped before submit; IB cleanup failed: %s",
                                 cleanup_error.message);
        }
        return bnr_error_set(e, BNR_GOVERNOR_STOP, 0,
                             "governor lease changed during submission preparation");
    }
    rc = d->ops->submit(d->backend, handles[n], p->ib->gpu_va, (uint32_t)(padded / 4), handles,
                        n + 1, d->reserved_list, &f->sequence);
    if (!d->reserved_ib)
        free(handles);
    if (rc) {
        bnr_error cleanup_error = {0};
        int cleanup = d->reserved_ib ? 0 : bnr_bo_free(p->ib, &cleanup_error);
        free(p->resources);
        free(p);
        if (d->reserved_list && drop_list(d, e))
            return BNR_INFRA;
        if (cleanup) {
            d->poisoned = true;
            return bnr_error_set(e, BNR_INFRA, rc,
                                 "GFX submission failed (%d); IB cleanup also failed: %s", rc,
                                 cleanup_error.message);
        }
        return bnr_error_set(e, BNR_INFRA, rc, "GFX submission failed (%d)", rc);
    }
    p->count = n;
    p->device = d;
    for (size_t i = 0; i < n; i++)
        ((struct bnr_bo_private *)resources[i]->private_data)->references++;
    ((struct bnr_bo_private *)p->ib->private_data)->references++;
    f->private_data = p;
    f->complete = false;
    d->fence_count++;
    return BNR_OK;
}
int bnr_wait(bnr_device *d, bnr_fence *f, uint64_t timeout, bnr_error *e) {
    struct fence_data *p = f ? f->private_data : NULL;
    if (!d || !p || p->device != d)
        return bnr_error_set(e, BNR_INFRA, EINVAL, "invalid fence/device");
    bool complete = false;
    int rc = d->ops->wait(d->backend, f->sequence, timeout, &complete);
    uint32_t reset = 0, hangs = 0;
    int rr = d->ops->reset(d->backend, &reset, &hangs);
    if (complete) {
        f->complete = true;
        bnr_cpu_read_begin();
    }
    if (rc || rr || reset || hangs || !complete) {
        d->poisoned = true;
        int status =
            bnr_error_set(e, BNR_INFRA,
                          rc          ? rc
                          : rr        ? rr
                          : !complete ? ETIMEDOUT
                                      : EIO,
                          "fence wait failed: complete=%u reset=%u hangs=%u wait=%d reset_query=%d",
                          complete, reset, hangs, rc, rr);
        if (e) {
            e->reset_state = reset;
            e->reset_hangs = hangs;
        }
        return status;
    }
    return BNR_OK;
}
int bnr_fence_release(bnr_device *d, bnr_fence *f, bnr_error *e) {
    struct fence_data *p = f ? f->private_data : NULL;
    if (!d || !p || p->device != d)
        return bnr_error_set(e, BNR_INFRA, EINVAL, "invalid fence/device");
    if (!f->complete)
        return bnr_error_set(e, BNR_INFRA, EBUSY,
                             "GPU completion not established; resources retained");
    ((struct bnr_bo_private *)p->ib->private_data)->references = 0;
    int rc = d->reserved_ib ? 0 : bnr_bo_free(p->ib, e);
    if (rc)
        return rc;
    for (size_t i = 0; i < p->count; i++)
        ((struct bnr_bo_private *)p->resources[i]->private_data)->references--;
    free(p->resources);
    free(p);
    f->private_data = NULL;
    f->complete = false;
    f->sequence = 0;
    d->fence_count--;
    return BNR_OK;
}
