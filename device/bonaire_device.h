/* SPDX-License-Identifier: GPL-3.0-or-later */
#ifndef BONAIRE_DEVICE_H
#define BONAIRE_DEVICE_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

enum bnr_status {
    BNR_OK = 0,
    BNR_GATE_FAILED = 10,
    BNR_INFRA = 20,
    BNR_UNSUPPORTED = 30,
    BNR_GOVERNOR_STOP = 40
};
typedef struct bnr_error {
    int status, system_errno;
    uint32_t reset_state, reset_hangs;
    char message[256];
} bnr_error;
typedef struct bnr_caps {
    uint32_t pci_id, gfx_major, gfx_minor, active_cu;
    uint32_t drm_major, drm_minor, timestamp_khz;
    uint64_t gtt_total, vram_total, visible_vram, vram_used_snapshot;
    uint64_t ib_start_alignment, ib_size_alignment;
    bool mock;
} bnr_caps;
typedef int (*bnr_lease_check)(void *userdata); /* zero permits, otherwise stops */
typedef struct bnr_gate {
    uint64_t expected_gtt_bytes, memtotal_bytes, os_reserve_bytes, package_bytes;
    bnr_lease_check lease_check;
    void *lease_userdata;
    /* Legacy (false/zero): package_bytes is an all-GTT budget. Placement-aware
     * packages count carveout VRAM separately from Linux MemTotal, which has
     * already excluded that carveout. Host staging/cache bytes cannot be spent
     * by GPU BO allocations. All figures are byte counts, rounded by producer. */
    bool placement_aware;
    uint64_t gtt_package_bytes, vram_package_bytes, host_package_bytes, vram_reserve_bytes;
} bnr_gate;
typedef struct bnr_device bnr_device;
typedef struct bnr_va_span bnr_va_span;
enum bnr_domain { BNR_GTT_USWC = 1, BNR_VRAM = 2, BNR_GTT_CACHED = 3 };
enum bnr_usage {
    BNR_WEIGHTS = 1,
    BNR_STATE,
    BNR_WORKSPACE,
    BNR_CODE,
    BNR_KERNARGS,
    BNR_IB,
    BNR_READBACK
};
typedef struct bnr_bo {
    void *cpu;
    uint64_t gpu_va, size;
    enum bnr_domain domain;
    enum bnr_usage usage;
    uint64_t flags;
    void *private_data;
} bnr_bo;
typedef struct bnr_kernel {
    uint64_t gpu_entry;
    uint32_t rsrc1, rsrc2, user_sgprs, kernarg_sgpr;
    uint32_t kernarg_size, lds_bytes, scratch_bytes;
    uint32_t local[3];
} bnr_kernel;
typedef struct bnr_pm4 {
    uint32_t *words;
    size_t capacity_dw, used_dw;
    bool begun, finished;
} bnr_pm4;
typedef struct bnr_fence {
    uint64_t sequence;
    bool complete;
    void *private_data;
} bnr_fence;

/* Queries never submit PM4. Actual execution is only supported on Liverpool. */
int bnr_query_caps(const char *render_node, bnr_caps *caps, bnr_error *error);
int bnr_device_open(const char *render_node, const bnr_gate *gate, bnr_device **device,
                    bnr_error *error);
const bnr_caps *bnr_device_caps(const bnr_device *device);
int bnr_device_set_gate(bnr_device *device, const bnr_gate *gate, bnr_error *error);
int bnr_check_ledger(const bnr_caps *caps, const bnr_gate *gate, bnr_error *error);
/* Close/free refuse outstanding fences instead of releasing GPU-owned memory. */
int bnr_device_close(bnr_device *device, bnr_error *error);
/* Optional private command storage for a serial Linux session. Must be
 * reserved once on a gated, idle device, in dwords. Charged against GTT.
 * Submit fails on excess length. The storage lives until device close.
 * The last ordered resource list can be reused until a member retires
 * or a different resource list replaces it. Fences still retain every BO. */
int bnr_device_reserve_ib(bnr_device *device, size_t max_dw, bnr_error *error);
int bnr_bo_alloc(bnr_device *device, uint64_t bytes, uint64_t alignment, enum bnr_domain domain,
                 enum bnr_usage usage, bnr_bo **buffer, bnr_error *error);
/* One reserved GPU VA span can be backed by several ordinary <=256MiB BOs.
 * This preserves unchanged matrix dispatches without requiring one huge BO.
 * CPU mappings remain per BO; the span is only a GPU-address-space object. */
int bnr_va_span_alloc(bnr_device *device, uint64_t bytes, uint64_t alignment, bnr_va_span **span,
                      bnr_error *error);
int bnr_bo_alloc_in_span(bnr_va_span *span, uint64_t offset, uint64_t bytes, uint64_t alignment,
                         enum bnr_domain domain, enum bnr_usage usage, bnr_bo **buffer,
                         bnr_error *error);
int bnr_va_span_free(bnr_va_span *span, bnr_error *error);
uint64_t bnr_va_span_size(const bnr_va_span *span);
size_t bnr_va_span_bo_count(const bnr_va_span *span);
bnr_bo *bnr_va_span_bo_at(const bnr_va_span *span, size_t index);
/* Bind only fully mapped extents; reserved holes never count as model bytes. */
int bnr_va_span_address(const bnr_va_span *span, uint64_t offset, uint64_t bytes, uint64_t *gpu_va,
                        bnr_error *error);
int bnr_va_span_resources(const bnr_va_span *span, uint64_t offset, uint64_t bytes,
                          bnr_bo *const *resources, size_t resource_count, bnr_error *error);
int bnr_bo_free(bnr_bo *buffer, bnr_error *error);
int bnr_bo_cpu_write_begin(bnr_bo *buffer, bnr_error *error);
int bnr_bo_address(const bnr_bo *buffer, uint64_t offset, uint64_t bytes, uint64_t *gpu_va,
                   bnr_error *error);
void bnr_cpu_write_complete(void);
void bnr_cpu_read_begin(void);

void bnr_pm4_init(bnr_pm4 *ib, uint32_t *storage, size_t capacity_dw);
int bnr_pm4_begin(bnr_pm4 *ib, uint64_t timestamp_va, bnr_error *error);
int bnr_pm4_dispatch(bnr_pm4 *ib, const bnr_kernel *kernel, uint64_t kernarg_va,
                     const uint32_t groups[3], bnr_error *error);
int bnr_pm4_barrier(bnr_pm4 *ib, bnr_error *error);
int bnr_pm4_finish(bnr_pm4 *ib, uint64_t timestamp_va, uint64_t label_va, uint32_t label,
                   bnr_error *error);

/* All code, kernarg, data and EOP BOs must occur in resources. GPU work is
 * capped at 500000000 ns and token_count at 10 until a later qualified API. */
int bnr_submit(bnr_device *device, const bnr_pm4 *ib, bnr_bo *const *resources,
               size_t resource_count, uint32_t token_count, uint64_t estimated_work_ns,
               bnr_fence *fence, bnr_error *error);
int bnr_wait(bnr_device *device, bnr_fence *fence, uint64_t timeout_ns, bnr_error *error);
/* Timeout/reset leaves resources retained; this call only releases them after
 * the kernel reports completion. No automatic context restart is performed. */
int bnr_fence_release(bnr_device *device, bnr_fence *fence, bnr_error *error);

#ifdef __cplusplus
}
#endif
#endif
