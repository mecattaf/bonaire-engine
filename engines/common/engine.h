/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef BONAIRE_ENGINE_COMMON_H
#define BONAIRE_ENGINE_COMMON_H
#include "bonaire_device.h"
#include <stdio.h>

#define BNE_MAX_ARGS 16
#define BNE_SYMBOL_BYTES 32
#define BNE_INTERFACE_BYTES 128
#define BNE_MAX_KERNARG_BYTES 256

/* Portable references are IDs and offsets. They are never CPU or GPU pointers. */
typedef struct {
    uint32_t buffer;
    uint64_t offset;
} bne_ref;
enum bne_arg_kind { BNE_POINTER = 'p', BNE_U32 = 'u', BNE_F32 = 'f', BNE_U64 = 'q' };
typedef struct {
    enum bne_arg_kind kind;
    bool allow_null;
    union {
        bne_ref ref;
        uint32_t u32;
        uint64_t u64;
        float f32;
    } value;
} bne_arg;
typedef struct {
    char symbol[BNE_SYMBOL_BYTES];
    char interface_name[BNE_INTERFACE_BYTES];
    char argument_spec[BNE_MAX_ARGS + 1];
    char bundle_sha256[65], source_sha256[65];
    uint32_t entry_offset;
    bnr_kernel device;
} bne_kernel;
enum bne_dependency { BNE_GARLIC_FLUSH_ACQUIRE = 1 };
typedef struct {
    const bne_kernel *kernel; /* Bound once at package construction. */
    uint32_t groups[3], local[3], position, position_count;
    int32_t layer;
    enum bne_dependency dependency;
    unsigned argument_count;
    bne_arg arguments[BNE_MAX_ARGS];
} bne_call;
typedef int (*bne_emit_fn)(void *userdata, const bne_call *call, bnr_error *error);
typedef struct {
    bne_emit_fn emit;
    void *userdata;
} bne_sink;
typedef struct {
    uint32_t id;
    bnr_bo *bo;
    bnr_va_span *span; /* Mutually exclusive with bo; lists all physical backing. */
    uint64_t offset, bytes;
} bne_buffer;

bne_ref bne_ref_add(bne_ref ref, uint64_t bytes);
bne_arg bne_ptr(bne_ref ref);
bne_arg bne_nullable_ptr(bne_ref ref);
bne_arg bne_u32(uint32_t value);
bne_arg bne_u64(uint64_t value);
bne_arg bne_f32(float value);
int bne_call_emit(bne_sink sink, const bne_kernel *kernel, int32_t layer, uint32_t position,
                  uint32_t groups, uint32_t threads, const bne_arg *arguments, unsigned count,
                  bnr_error *error);
int bne_call_emit_range(bne_sink sink, const bne_kernel *kernel, int32_t layer, uint32_t position,
                        uint32_t position_count, uint32_t groups, uint32_t threads,
                        const bne_arg *arguments, unsigned count, bnr_error *error);
int bne_call_size(const bne_call *call, size_t *bytes, bnr_error *error);
typedef int (*bne_resolve_fn)(void *userdata, bne_ref ref, uint64_t *address, bnr_error *error);
int bne_call_pack(const bne_call *call, bne_resolve_fn resolve, void *userdata,
                  unsigned char *bytes, size_t capacity, size_t *used, bnr_error *error);
int bne_resolve_buffer(void *userdata, bne_ref ref, uint64_t *address, bnr_error *error);
typedef struct {
    const bne_buffer *buffers;
    size_t count;
} bne_buffer_table;
int bne_trace_json(FILE *file, const bne_call *call, bnr_error *error);
typedef struct {
    const char *engine_commit, *source_repo, *source_pin, *source_sha256;
    const char *bundle_sha256, *text_sha256, *descriptor_sha256;
    const char *target, *provenance;
} bne_trace_identity;
int bne_trace_header(FILE *file, const bne_trace_identity *identity, bnr_error *error);

/* The family engine chooses static kernels and emits calls; this adapter only
 * binds bytes/resources to the existing Bonaire device. No provider selection
 * or numerical graph interpretation occurs inside the device adapter. */
typedef struct {
    unsigned level, max_prefill_tokens, idle_gap_ms;
} bne_submission_policy;
typedef int (*bne_policy_fn)(void *userdata, bne_submission_policy *policy, bnr_error *error);
typedef struct {
    bnr_device *device;
    bne_buffer_table table;
    bnr_bo *kernargs, *readback;
    bnr_bo *const *resources;
    size_t resource_count;
    bnr_pm4 ib;
    size_t kernargs_used;
    bnr_fence fence;
    bne_policy_fn policy;
    void *policy_userdata;
    bool active, poisoned;
    /* Opt-in only after independent 100 MHz EOP clock calibration.
     * Counts retired submissions, excluding all host time between them. */
    bool measure_eop;
    uint64_t eop_ticks, eop_count;
    /* Optional stream-only extension, registered by a trusted cost owner. */
    const struct bne_packed_estimator *packed_estimator;
} bne_executor;
int bne_executor_init(bne_executor *executor, bnr_device *device, bne_buffer_table table,
                      bnr_bo *kernargs, bnr_bo *readback, bnr_bo *const *resources,
                      size_t resource_count, uint32_t *ib_storage, size_t ib_capacity_dw,
                      bne_policy_fn policy, void *policy_userdata, bnr_error *error);
int bne_executor_begin(bne_executor *executor, bnr_error *error);
int bne_executor_emit(void *executor, const bne_call *call, bnr_error *error);
int bne_executor_submit(bne_executor *executor, uint32_t tokens, uint32_t prefill_tokens,
                        uint64_t estimated_gpu_ns, bnr_error *error);
int bne_executor_wait(bne_executor *executor, uint64_t timeout_ns, bnr_error *error);
int bne_executor_discard(bne_executor *executor, bnr_error *error);

/* State ownership belongs to a package. These guards track the committed
 * frontier; the caller only commits after bne_executor_wait established success.
 * A reset or partial state mutation poisons the session until explicit reset. */
typedef struct {
    char package_sha256[65];
    uint32_t context_cap, committed, pending;
    uint64_t state_bytes;
    bool in_flight, poisoned;
} bne_session;
typedef struct {
    char package_sha256[65];
    uint32_t committed;
    uint64_t state_bytes;
} bne_snapshot;
int bne_session_init(bne_session *session, const char *package_sha256, uint32_t context_cap,
                     uint64_t state_bytes, bnr_error *error);
int bne_session_begin(bne_session *session, uint32_t first, uint32_t count, bnr_error *error);
int bne_session_commit(bne_session *session, int completion_status, bnr_error *error);
int bne_session_snapshot(const bne_session *session, bne_snapshot *snapshot, bnr_error *error);
int bne_session_restore(bne_session *session, const bne_snapshot *snapshot, bnr_error *error);
int bne_session_reset(bne_session *session, bnr_error *error);
#endif
