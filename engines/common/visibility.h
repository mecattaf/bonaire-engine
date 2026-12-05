/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef BONAIRE_ENGINE_VISIBILITY_H
#define BONAIRE_ENGINE_VISIBILITY_H
#include "load.h"
#include "stream.h"
#define BNE_VISIBILITY_BUNDLE_SHA256                                                               \
    "fcabd3b377c3dcdda3be23233270d5dc0b63cac4267a0181468c971459c877a5"
#define BNE_VISIBILITY_SCRATCH_BYTES UINT64_C(12288)
#define BNE_VISIBILITY_AUX_RESERVE_BYTES UINT64_C(65536)
typedef struct bne_visibility bne_visibility;
enum { BNE_VISIBILITY_SOURCE_GTT = 1, BNE_VISIBILITY_SOURCE_VRAM = 3 };
typedef struct {
    char kernel_bundle_sha256[65], cost_profile_sha256[65], piece_sha256[65];
    uint64_t file_offset, bytes, pieces_verified, bytes_verified;
    enum bnr_domain source_domain;
    uint32_t expected_sum, expected_xor, observed_sum, observed_xor;
    bne_stream_stats stream;
    int status;
    bool mock, gpu_verified, fence_retained;
} bne_visibility_receipt;
/* Create before reading weights. Exactly three4KiB GTT scratch BOs are charged
 * to the device ledger. Reserve64KiB including transient IB, bundle and host
 * context; the control's existing8MiB runtime reserve covers this amount.
 * The profile must cover checksum_u32, including its placement/size-dependent
 * bound and submission overhead; argument0's buffer ID distinguishes GTT/VRAM
 * using the constants above. Absent measurements must fail closed.
 * Policy/profile userdata must outlive this context. Failed cleanup may return
 * a non-NULL context to preserve ownership; destroy can be retried. */
int bne_visibility_create(bnr_device *device, const char *diagnostic_bundle_path,
                          bne_policy_fn policy, void *policy_userdata,
                          const bne_cost_profile *profile, bne_visibility **context,
                          bnr_error *error);
/* Same visibility contract, pinned to the Linux-VM descriptor adaptation. */
int bne_visibility_create_linux_vm(bnr_device *device, const char *diagnostic_bundle_path,
                                   bne_policy_fn policy, void *policy_userdata,
                                   const bne_cost_profile *profile, bne_visibility **context,
                                   bnr_error *error);
/* Direct bne_verify_loaded_fn adapter. No CPU checksum fallback. Mock calls may
 * exercise the submission path but always return unsupported, even if their
 * synthetic readback happens to equal the expected checksum. */
int bne_visibility_verify(void *context, bnr_bo *source, const bne_piece_receipt *expected,
                          bnr_error *error);
const bne_visibility_receipt *bne_visibility_last_receipt(const bne_visibility *context);
/* Retire after an accepted timeout; this never establishes visibility or
 * clears poison. Destroy refuses live fences and retains all scratch storage. */
int bne_visibility_retire(bne_visibility *context, uint64_t timeout_ns, bnr_error *error);
int bne_visibility_destroy(bne_visibility *context, bnr_error *error);
#endif
