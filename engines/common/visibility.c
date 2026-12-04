/* SPDX-License-Identifier: GPL-3.0-only
 * Checksum dispatch/reduction re-expressed from diag/probes.c. No CLI dependency.
 */
#include "visibility.h"
#include "pkrn.h"
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
struct bne_visibility {
    bnr_device *device;
    bnr_bundle bundle;
    bnr_bo *code, *args, *readback, *resources[4];
    bne_buffer buffers[2];
    bne_executor executor;
    bne_kernel kernel;
    bne_cost_profile profile;
    bne_policy_fn policy;
    void *policy_userdata;
    char profile_sha256[65];
    uint32_t commands[256];
    bne_visibility_receipt receipt;
    bool destroying;
};
_Static_assert(sizeof(struct bne_visibility) + 3836 + BNE_VISIBILITY_SCRATCH_BYTES + 8192 <
                   BNE_VISIBILITY_AUX_RESERVE_BYTES,
               "visibility context exceeds declared auxiliary reserve");
static int failure(bnr_error *e, int status, const char *message) {
    if (e) {
        memset(e, 0, sizeof(*e));
        e->status = status;
        snprintf(e->message, sizeof(e->message), "%s", message);
    }
    return status;
}
static bool hash_valid(const char *s) {
    if (!s || strlen(s) != 64)
        return false;
    for (unsigned i = 0; i < 64; ++i)
        if (!((s[i] >= '0' && s[i] <= '9') || (s[i] >= 'a' && s[i] <= 'f')))
            return false;
    return true;
}
int bne_visibility_destroy(bne_visibility *c, bnr_error *e) {
    if (!c)
        return 0;
    if (c->executor.fence.private_data)
        return failure(e, 20, "visibility scratch retained by outstanding GPU fence");
    c->destroying = true;
    bnr_bo **buffers[] = {&c->readback, &c->args, &c->code};
    int result = 0;
    for (unsigned i = 0; i < 3; ++i)
        if (*buffers[i]) {
            bnr_error local = {0};
            int rc = bnr_bo_free(*buffers[i], &local);
            if (!rc)
                *buffers[i] = NULL;
            else if (!result) {
                result = rc;
                if (e)
                    *e = local;
            }
        }
    if (result)
        return result;
    bnr_bundle_free(&c->bundle);
    free(c);
    return 0;
}
static int create(bnr_device *d, const char *path, bne_policy_fn policy, void *userdata,
                  const bne_cost_profile *profile, bne_visibility **out, bool linux_vm,
                  bnr_error *e) {
    if (!out)
        return failure(e, 20, "visibility context output is required");
    *out = NULL;
    if (!d || !path || !policy || !profile || !hash_valid(profile->sha256) || !profile->estimate ||
        !profile->submission_overhead_ns || profile->submission_overhead_ns >= UINT64_C(500000000))
        return failure(e, 30, "visibility requires a qualified cost profile and policy");
    bne_visibility *c = calloc(1, sizeof(*c));
    if (!c)
        return failure(e, 20, "visibility context allocation failed");
    c->device = d;
    c->policy = policy;
    c->policy_userdata = userdata;
    c->profile = *profile;
    memcpy(c->profile_sha256, profile->sha256, 65);
    c->profile.sha256 = c->profile_sha256;
    struct stat statbuf;
    if (stat(path, &statbuf) || !S_ISREG(statbuf.st_mode) || statbuf.st_size != 3836) {
        free(c);
        return failure(e, 10, "diagnostic bundle extent/type differs from pinned artifact");
    }
    int rc = bnr_bundle_load(path,
                             linux_vm ? BNR_DIAG_LINUX_BUNDLE_SHA256 : BNE_VISIBILITY_BUNDLE_SHA256,
                             &c->bundle, e);
    if (rc)
        goto failed;
    if (c->bundle.text_bytes != 3668) {
        rc = failure(e, 10, "diagnostic text extent differs from pinned checksum package");
        goto failed;
    }
    rc = bnr_bo_alloc(d, 4096, 4096, BNR_GTT_USWC, BNR_CODE, &c->code, e);
    if (!rc)
        rc = bnr_bo_alloc(d, 4096, 4096, BNR_GTT_USWC, BNR_KERNARGS, &c->args, e);
    if (!rc)
        rc = bnr_bo_alloc(d, 4096, 4096, BNR_GTT_CACHED, BNR_READBACK, &c->readback, e);
    if (rc)
        goto failed;
    if (c->code->size + c->args->size + c->readback->size != BNE_VISIBILITY_SCRATCH_BYTES) {
        rc = failure(e, 20, "visibility scratch differs from its declared ledger extent");
        goto failed;
    }
    memcpy(c->code->cpu, c->bundle.text, c->bundle.text_bytes);
    const uint32_t local[] = {256, 1, 1};
    bnr_kernel actual;
    rc = bnr_bundle_kernel(&c->bundle, "checksum_u32", c->code->gpu_va, 20, local, &actual, e);
    if (rc)
        goto failed;
    if (actual.gpu_entry - c->code->gpu_va != 256 || actual.rsrc1 != 11272258 ||
        actual.rsrc2 != 131212 || actual.user_sgprs != 6 || actual.kernarg_sgpr != 4 ||
        actual.lds_bytes != 2048 || actual.scratch_bytes) {
        rc = failure(e, 10, "checksum resource facts differ from canonical diagnostic bundle");
        goto failed;
    }
    c->kernel = (bne_kernel){.symbol = "checksum_u32",
                             .argument_spec = "ppu",
                             .interface_name = "memory.checksum/u32/u32.mix-sum32-xor32-v1",
                             .entry_offset = 256,
                             .source_sha256 =
                                 "07f5d70a3ff696276a4a9b18ee6731bb2fe48f67f18617e8ee8857c89902c03b",
                             .device = actual};
    memcpy(c->kernel.bundle_sha256, c->bundle.sha256, 65);
    *out = c;
    return 0;
failed: {
    bnr_error cleanup = {0};
    int closed = bne_visibility_destroy(c, &cleanup);
    if (closed) {
        *out = c;
        if (e)
            *e = cleanup;
        return closed;
    }
    return rc;
}
}
int bne_visibility_create(bnr_device *d, const char *path, bne_policy_fn policy, void *userdata,
                          const bne_cost_profile *profile, bne_visibility **out, bnr_error *e) {
    return create(d, path, policy, userdata, profile, out, false, e);
}
int bne_visibility_create_linux_vm(bnr_device *d, const char *path, bne_policy_fn policy,
                                   void *userdata, const bne_cost_profile *profile,
                                   bne_visibility **out, bnr_error *e) {
    return create(d, path, policy, userdata, profile, out, true, e);
}
int bne_visibility_retire(bne_visibility *c, uint64_t timeout, bnr_error *e) {
    if (!c || !timeout || timeout > UINT64_C(2000000000))
        return failure(e, 20, "visibility retirement requires a bounded context wait");
    int rc = c->executor.fence.private_data ? bne_executor_wait(&c->executor, timeout, e) : 0;
    c->receipt.fence_retained = c->executor.fence.private_data != NULL;
    return rc;
}
static int verify(bne_visibility *c, bnr_bo *source, const bne_piece_receipt *expected,
                  bnr_error *e) {
    if (!source || !expected || source->usage != BNR_WEIGHTS || source->size != expected->bytes ||
        !source->size || source->size & 3 || source->size > (UINT64_C(256) << 20) ||
        !hash_valid(expected->sha256))
        return failure(e, 10, "visibility source or expected piece extent/hash is invalid");
    if (c->destroying || c->executor.fence.private_data || c->executor.poisoned)
        return failure(e, 20, "visibility executor is retained or poisoned");
    c->resources[0] = c->code;
    c->resources[1] = c->args;
    c->resources[2] = c->readback;
    c->resources[3] = source;
    uint32_t source_id =
        source->domain == BNR_VRAM ? BNE_VISIBILITY_SOURCE_VRAM : BNE_VISIBILITY_SOURCE_GTT;
    c->buffers[0] = (bne_buffer){.id = source_id, .bo = source, .bytes = source->size};
    c->buffers[1] = (bne_buffer){.id = 2, .bo = c->readback, .offset = 256, .bytes = 512};
    int rc = bne_executor_init(&c->executor, c->device, (bne_buffer_table){c->buffers, 2}, c->args,
                               c->readback, c->resources, 4, c->commands, 256, c->policy,
                               c->policy_userdata, e);
    if (rc)
        return rc;
    bne_stream_options options = {UINT64_C(500000000), UINT64_C(2000000000), 0, 0};
    bne_stream plan = {0}, actual = {0};
    bne_arg args[] = {bne_ptr((bne_ref){source_id, 0}), bne_ptr((bne_ref){2, 0}),
                      bne_u32((uint32_t)(source->size / 4))};
    rc = bne_stream_init(&plan, &c->executor, &c->profile, &options, true, e);
    if (!rc)
        rc = bne_call_emit((bne_sink){bne_stream_emit, &plan}, &c->kernel, -1, 0, 64, 256, args, 3,
                           e);
    if (!rc)
        rc = bne_stream_finish(&plan, e);
    if (rc)
        return rc;
    rc = bnr_bo_cpu_write_begin(c->readback, e);
    if (!rc)
        rc = bnr_bo_cpu_write_begin(c->args, e);
    if (rc)
        return rc;
    memset(c->readback->cpu, 0, (size_t)c->readback->size);
    memset((unsigned char *)c->readback->cpu + 256, 0xff, 512);
    rc = bne_stream_init(&actual, &c->executor, &c->profile, &options, false, e);
    if (!rc)
        rc = bne_call_emit((bne_sink){bne_stream_emit, &actual}, &c->kernel, -1, 0, 64, 256, args,
                           3, e);
    if (!rc)
        rc = bne_stream_finish(&actual, e);
    c->receipt.stream = actual.stats;
    if (rc) {
        if (rc == BNR_INFRA)
            c->executor.poisoned = true;
        if (!c->executor.fence.private_data) {
            bnr_error local = {0};
            int cleanup = bne_executor_discard(&c->executor, &local);
            if (cleanup) {
                if (e)
                    *e = local;
                return cleanup;
            }
        }
        return rc;
    }
    if (memcmp(&plan.stats, &actual.stats, sizeof(plan.stats)))
        return failure(e, 10, "visibility profile changed after preflight");
    const uint32_t *partials = (const uint32_t *)((unsigned char *)c->readback->cpu + 256);
    for (unsigned i = 0; i < 64; ++i) {
        c->receipt.observed_sum += partials[i * 2];
        c->receipt.observed_xor ^= partials[i * 2 + 1];
    }
    if (c->receipt.mock)
        return failure(e, 30, "mock dispatch never establishes GPU weight visibility");
    uint32_t label;
    uint64_t start, end;
    memcpy(&start, c->readback->cpu, 8);
    memcpy(&end, (unsigned char *)c->readback->cpu + 8, 8);
    memcpy(&label, (unsigned char *)c->readback->cpu + 16, 4);
    if (label != 0x600df00d || !start || end <= start)
        return failure(e, 10, "visibility EOP completion/timestamp receipt missing");
    if (c->receipt.observed_sum != expected->mixed_sum ||
        c->receipt.observed_xor != expected->mixed_xor)
        return failure(e, 10, "GPU weight mix-sum32-xor32-v1 differs from pinned CPU receipt");
    c->receipt.gpu_verified = true;
    return 0;
}
int bne_visibility_verify(void *userdata, bnr_bo *source, const bne_piece_receipt *expected,
                          bnr_error *e) {
    bne_visibility *c = userdata;
    if (!c)
        return failure(e, 20, "visibility context is required");
    uint64_t pieces = c->receipt.pieces_verified, bytes = c->receipt.bytes_verified;
    c->receipt = (bne_visibility_receipt){.mock = bnr_device_caps(c->device)->mock,
                                          .pieces_verified = pieces,
                                          .bytes_verified = bytes};
    memcpy(c->receipt.kernel_bundle_sha256, c->bundle.sha256, 65);
    memcpy(c->receipt.cost_profile_sha256, c->profile_sha256, 65);
    if (source) {
        c->receipt.bytes = source->size;
        c->receipt.source_domain = source->domain;
    }
    if (expected) {
        c->receipt.file_offset = expected->file_offset;
        if (hash_valid(expected->sha256))
            memcpy(c->receipt.piece_sha256, expected->sha256, 65);
        c->receipt.expected_sum = expected->mixed_sum;
        c->receipt.expected_xor = expected->mixed_xor;
    }
    int rc = verify(c, source, expected, e);
    c->receipt.status = rc;
    c->receipt.fence_retained = c->executor.fence.private_data != NULL;
    if (!rc) {
        ++c->receipt.pieces_verified;
        c->receipt.bytes_verified += source->size;
    }
    return rc;
}
const bne_visibility_receipt *bne_visibility_last_receipt(const bne_visibility *c) {
    return c ? &c->receipt : NULL;
}
