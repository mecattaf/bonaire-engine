/* SPDX-License-Identifier: GPL-3.0-only
 * Bonaire allocation/load adapter for the unchanged Garlic control recipe.
 * No Orbis allocator, server, UI, controller or audio application is retained.
 */
#define _POSIX_C_SOURCE 200809L
#include "package.h"
#include "hash.h"
#include "pkrn.h"
#include <errno.h>
#include <fcntl.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>
#define MAX_OWNED 128
#define MAX_BINDINGS 96
#define WEIGHT_PIECES 32
#define COMMAND_BYTES (4u << 20)
#define ROW_CACHE 4096u
struct bq_package {
    bnr_device *device;
    bq_descriptor descriptor;
    bq_package_plan plan;
    bq_control control;
    bq_spec spec;
    bne_kernel spec_kernels[BQ_SPEC_KERNEL_COUNT];
    bnr_bo *mtp_model, *mtp_table, *mtp_cache, *mtp_workspace[BQS_WORKSPACE_COUNT];
    bne_load_piece mtp_pieces[2];
    bne_piece_receipt mtp_piece_receipts[2];
    bne_load_receipt mtp_load;
    int mtp_fd;
    struct stat mtp_identity;
    bool mtp_loaded, mtp_drafted;
    uint64_t mtp_cycles, mtp_gpu_ticks;
    bne_kernel kernels[BQ_KERNEL_COUNT];
    bnr_bundle bundle;
    bnr_va_span *weights;
    bnr_bo *owned[MAX_OWNED], *workspace[BQ_WORKSPACE_COUNT], *code, *args, *readback, *kv;
    size_t owned_count, binding_count, piece_count;
    bne_buffer bindings[MAX_BINDINGS];
    bne_load_piece pieces[WEIGHT_PIECES];
    bne_piece_receipt piece_receipts[WEIGHT_PIECES];
    bne_load_receipt load;
    bne_executor executor;
    bne_session session;
    bq_swar_tuning tuning[24];
    uint32_t *commands, *ids;
    unsigned char *row_cache;
    int32_t *row_tags;
    int weights_fd;
    struct stat weights_identity;
    bool executor_initialized, host_loaded, tuning_imported, rope_verified, destroying,
        linux_trial_inputs;
    char package_sha256[65], rope_sha256[65], tuning_source_sha256[65], tuning_binary_sha256[65];
    uint32_t last_row;
};
static int failure(bnr_error *e, int status, const char *msg) {
    if (e) {
        memset(e, 0, sizeof(*e));
        e->status = status;
        snprintf(e->message, sizeof(e->message), "%s", msg);
    }
    return status;
}
static int own(bq_package *p, uint64_t bytes, enum bnr_domain domain, enum bnr_usage usage,
               bnr_bo **out, bnr_error *e) {
    if (p->owned_count == MAX_OWNED)
        return failure(e, 20, "control BO table exhausted");
    int rc = bnr_bo_alloc(p->device, bytes, 4096, domain, usage, out, e);
    if (rc)
        return rc;
    p->owned[p->owned_count++] = *out;
    if (usage != BNR_WEIGHTS)
        memset((*out)->cpu, 0, (size_t)(*out)->size);
    return 0;
}
static int binding(bq_package *p, uint32_t id, bnr_bo *bo, bnr_va_span *span, uint64_t bytes,
                   bnr_error *e) {
    if (p->binding_count == MAX_BINDINGS)
        return failure(e, 20, "control symbolic binding table exhausted");
    p->bindings[p->binding_count++] =
        (bne_buffer){.id = id, .bo = bo, .span = span, .bytes = bytes};
    return 0;
}
static bnr_bo *workspace_bo(bq_package *p, enum bq_workspace id) {
    return p->workspace[id];
}
static int read_at(int fd, void *data, size_t bytes, uint64_t offset) {
    unsigned char *out = data;
    size_t done = 0;
    while (done < bytes) {
        ssize_t n = pread(fd, out + done, bytes - done, (off_t)(offset + done));
        if (n < 0 && errno == EINTR)
            continue;
        if (n <= 0)
            return -1;
        done += (size_t)n;
    }
    return 0;
}
static int source_unchanged(bq_package *p, bnr_error *e) {
    struct stat now;
    if (p->weights_fd < 0 || fstat(p->weights_fd, &now) ||
        now.st_size != p->weights_identity.st_size ||
        now.st_mtim.tv_sec != p->weights_identity.st_mtim.tv_sec ||
        now.st_mtim.tv_nsec != p->weights_identity.st_mtim.tv_nsec)
        return failure(e, 10, "control weights changed after pinned load");
    return 0;
}
static void identity(bq_package *p) {
    bnr_sha256 s;
    unsigned char digest[32];
    bnr_sha256_init(&s);
    const char *parts[] = {
        p->load.file_sha256,          p->rope_sha256,
        p->tuning_source_sha256,      p->tuning_binary_sha256,
        BQ_CONTROL_INDEX_SHA256,      p->bundle.sha256,
        bq_control_manifest_sha256(), "raw-token-ids-v1;TQ4;FP32-state;int8-SWAR;garlic-control"};
    for (unsigned i = 0; i < sizeof(parts) / sizeof(parts[0]); ++i)
        bnr_sha256_update(&s, parts[i], strlen(parts[i]) + 1);
    if (p->plan.options.mtp_index_path) {
        static const char mtp[] = "garlic-mtp;K2;theta0.5;source-0dbdb78;unqualified";
        bnr_sha256_update(&s, mtp, sizeof(mtp));
        bnr_sha256_update(&s, BQ_MTP_INDEX_SHA256, 65);
        bnr_sha256_update(&s, p->mtp_load.file_sha256, 65);
    }
    if (p->linux_trial_inputs) {
        static const char origin[] = "linux-source-formula;donor-default-swar;unqualified";
        bnr_sha256_update(&s, origin, sizeof(origin));
    }
    uint32_t options[] = {p->plan.options.context_cap, p->plan.options.prefill_rows,
                          (uint32_t)p->control.tuning_count};
    bnr_sha256_update(&s, options, sizeof(options));
    for (size_t i = 0; i < p->control.tuning_count; ++i) {
        const bq_swar_tuning *t = &p->tuning[i];
        uint32_t shape[] = {t->rows, t->columns, t->format};
        bnr_sha256_update(&s, shape, sizeof(shape));
        bnr_sha256_update(&s, t->variant, 4);
    }
    bnr_sha256_final(&s, digest);
    bnr_sha256_hex(digest, p->package_sha256);
}
int bq_package_allocate(bnr_device *device, const char *index, const char *bundle,
                        const char *manifest, const bq_package_options *options,
                        bne_policy_fn policy, void *policy_userdata, bq_package **out,
                        bnr_error *e) {
    if (!device || !index || !bundle || !manifest || !options || !policy || !out)
        return failure(e, 20, "control allocation inputs missing");
    *out = NULL;
    bq_package *p = calloc(1, sizeof(*p));
    if (!p)
        return failure(e, 20, "control package allocation failed");
    p->device = device;
    p->weights_fd = -1;
    p->mtp_fd = -1;
    int rc = bq_read_control_index(index, &p->descriptor, e);
    if (rc)
        goto failed;
    rc = bq_plan_control(&p->descriptor, options, &p->plan, e);
    if (rc)
        goto failed;
    char manifest_hash[65];
    if (bnr_sha256_file(manifest, manifest_hash)) {
        rc = failure(e, 20, "cannot hash control kernel manifest");
        goto failed;
    }
    if (strcmp(manifest_hash, bq_control_manifest_sha256())) {
        rc = failure(e, 10, "control kernel manifest differs from compiled recipe");
        goto failed;
    }
    rc = bnr_bundle_load(
        bundle, options->linux_vm ? BNR_CONTROL_LINUX_BUNDLE_SHA256 : BQ_CONTROL_BUNDLE_SHA256,
        &p->bundle, e);
    if (rc)
        goto failed;
    if (p->bundle.count != 130 || p->bundle.text_bytes != 411460 ||
        strcmp(p->bundle.text_sha256,
               options->linux_vm ? BNR_CONTROL_LINUX_TEXT_SHA256 : BNR_CONTROL_TEXT_SHA256)) {
        rc = failure(e, 10, "control kernel payload differs from pinned text");
        goto failed;
    }
    rc = bnr_va_span_alloc(device, p->plan.resident_weights, 4096, &p->weights, e);
    if (rc)
        goto failed;
    for (uint64_t offset = 0; offset < p->plan.resident_weights;) {
        if (p->piece_count == WEIGHT_PIECES || p->owned_count == MAX_OWNED) {
            rc = failure(e, 20, "control weight chunk table exhausted");
            goto failed;
        }
        uint64_t bytes = p->plan.resident_weights - offset;
        if (bytes > (UINT64_C(256) << 20))
            bytes = UINT64_C(256) << 20;
        enum bnr_domain domain = options->weight_domain;
        if (offset < options->weight_vram_bytes) {
            domain = BNR_VRAM;
            if (bytes > options->weight_vram_bytes - offset)
                bytes = options->weight_vram_bytes - offset;
        }
        bnr_bo *bo = NULL;
        rc = bnr_bo_alloc_in_span(p->weights, offset, bytes, 4096, domain, BNR_WEIGHTS, &bo, e);
        if (rc)
            goto failed;
        p->owned[p->owned_count++] = bo;
        p->pieces[p->piece_count++] = (bne_load_piece){.destination = bo, .file_offset = offset};
        offset += bytes;
    }
    rc = binding(p, 1, NULL, p->weights, p->plan.resident_weights, e);
    if (rc)
        goto failed;
    rc = own(p, p->plan.tq_low_plane + p->plan.tq_high_plane, options->working_domain, BNR_STATE,
             &p->kv, e);
    if (rc)
        goto failed;
    rc = binding(p, 90, p->kv, NULL, p->kv->size, e);
    if (rc)
        goto failed;
    for (unsigned i = 0; i < BQ_WORKSPACE_COUNT; ++i) {
        bool readback = i == BQ_LOGITS || i == BQ_LAST || i == BQ_HISTORY;
        rc = own(p, p->plan.workspace_bytes[i], readback ? BNR_GTT_CACHED : options->working_domain,
                 readback ? BNR_READBACK : BNR_WORKSPACE, &p->workspace[i], e);
        if (rc)
            goto failed;
        rc = binding(p, 2 + i, p->workspace[i], NULL, p->workspace[i]->size, e);
        if (rc)
            goto failed;
    }
    rc = own(p, p->plan.kernel_code_bytes, BNR_GTT_USWC, BNR_CODE, &p->code, e);
    if (rc)
        goto failed;
    rc = own(p, p->plan.kernarg_bytes, BNR_GTT_USWC, BNR_KERNARGS, &p->args, e);
    if (rc)
        goto failed;
    rc = own(p, p->plan.readback_bytes, BNR_GTT_CACHED, BNR_READBACK, &p->readback, e);
    if (rc)
        goto failed;
    p->descriptor.context_cap = options->context_cap;
    if (bq_kernel_templates(p->kernels, BQ_KERNEL_COUNT) != BQ_KERNEL_COUNT) {
        rc = failure(e, 20, "control schema recipe is inconsistent");
        goto failed;
    }
    memcpy(p->code->cpu, p->bundle.text, p->bundle.text_bytes);
    for (unsigned i = 0; i < BQ_KERNEL_COUNT; ++i) {
        if (!p->kernels[i].bundle_sha256[0])
            continue;
        bnr_kernel actual;
        bnr_kernel expected = p->kernels[i].device;
        rc = bnr_bundle_kernel(&p->bundle, p->kernels[i].symbol, p->code->gpu_va,
                               expected.kernarg_size, expected.local, &actual, e);
        if (rc)
            goto failed;
        if (actual.rsrc1 != expected.rsrc1 || actual.rsrc2 != expected.rsrc2 ||
            actual.user_sgprs != expected.user_sgprs ||
            actual.kernarg_sgpr != expected.kernarg_sgpr ||
            actual.lds_bytes != expected.lds_bytes ||
            actual.gpu_entry - p->code->gpu_va != p->kernels[i].entry_offset) {
            rc = failure(e, 10, "control bundle resource record differs from compiled manifest");
            goto failed;
        }
        p->kernels[i].device = actual;
        memcpy(p->kernels[i].bundle_sha256, p->bundle.sha256, 65);
    }
    rc = bq_bind_control(&p->control, &p->descriptor, p->kernels, BQ_KERNEL_COUNT,
                         (bne_sink){bne_executor_emit, &p->executor}, e);
    if (rc)
        goto failed;
    p->control.prefill_rows = options->prefill_rows;
    p->control.staging_rows = p->plan.staging_rows;
    p->control.tq_split = options->context_cap > 8192 ? p->plan.tq_low_plane : 0;
    for (unsigned i = 0; i < BQ_WORKSPACE_COUNT; ++i)
        p->control.workspace[i] = (bne_ref){2 + i, 0};
    for (uint32_t i = 1; i < p->descriptor.tensor_count - 1; ++i) {
        const bq_tensor *t = &p->descriptor.tensors[i];
        if (t->offset > p->plan.resident_weights ||
            t->bytes > p->plan.resident_weights - t->offset) {
            rc = failure(e, 10, "control resident tensor exceeds weight span");
            goto failed;
        }
        p->control.tensors[i] = (bne_ref){1, t->offset};
    }
    uint64_t kb = (uint64_t)p->descriptor.kv_heads * 8192 * (p->descriptor.head_dim / 2 + 4);
    uint32_t full = 0;
    for (uint32_t i = 0; i < p->descriptor.layers; ++i) {
        if (p->descriptor.attention_mask >> i & 1) {
            p->control.key_cache[i] = (bne_ref){90, (uint64_t)full * 2 * kb};
            p->control.value_cache[i] = (bne_ref){90, (uint64_t)full * 2 * kb + kb};
            ++full;
        } else {
            bnr_bo *k = NULL, *v = NULL;
            rc = own(p, p->plan.recurrent_conv_bytes, options->working_domain, BNR_STATE, &k, e);
            if (rc)
                goto failed;
            rc = own(p, p->plan.recurrent_delta_bytes, options->working_domain, BNR_STATE, &v, e);
            if (rc)
                goto failed;
            rc = binding(p, 100 + 2 * i, k, NULL, k->size, e);
            if (rc)
                goto failed;
            rc = binding(p, 101 + 2 * i, v, NULL, v->size, e);
            if (rc)
                goto failed;
            p->control.key_cache[i] = (bne_ref){100 + 2 * i, 0};
            p->control.value_cache[i] = (bne_ref){101 + 2 * i, 0};
        }
    }
    if (options->mtp_index_path) {
        rc = own(p, p->plan.mtp_descriptor.weight_bytes, BNR_GTT_USWC, BNR_WEIGHTS, &p->mtp_model,
                 e);
        if (!rc)
            rc = own(p, p->plan.mtp_descriptor.table_bytes, BNR_GTT_USWC, BNR_WEIGHTS,
                     &p->mtp_table, e);
        if (!rc)
            rc = own(p, p->plan.mtp_cache_bytes, BNR_GTT_USWC, BNR_STATE, &p->mtp_cache, e);
        if (rc)
            goto failed;
        rc = binding(p, 200, p->mtp_model, NULL, p->mtp_model->size, e);
        if (!rc)
            rc = binding(p, 201, p->mtp_table, NULL, p->mtp_table->size, e);
        if (!rc)
            rc = binding(p, 202, p->mtp_cache, NULL, p->mtp_cache->size, e);
        if (rc)
            goto failed;
        for (unsigned i = 0; i < BQS_WORKSPACE_COUNT; ++i) {
            rc = own(p, p->plan.mtp_workspace_bytes[i],
                     i == BQS_STATE ? BNR_GTT_CACHED : BNR_GTT_USWC,
                     i == BQS_STATE ? BNR_READBACK : BNR_WORKSPACE, &p->mtp_workspace[i], e);
            if (!rc)
                rc = binding(p, 203 + i, p->mtp_workspace[i], NULL, p->mtp_workspace[i]->size, e);
            if (rc)
                goto failed;
        }
        if (bq_spec_kernel_templates(p->spec_kernels, BQ_SPEC_KERNEL_COUNT) !=
            BQ_SPEC_KERNEL_COUNT) {
            rc = failure(e, 20, "MTP kernel template inventory differs");
            goto failed;
        }
        for (unsigned i = 0; i < BQ_SPEC_KERNEL_COUNT; ++i) {
            bnr_kernel actual, expected = p->spec_kernels[i].device;
            rc = bnr_bundle_kernel(&p->bundle, p->spec_kernels[i].symbol, p->code->gpu_va,
                                   expected.kernarg_size, expected.local, &actual, e);
            if (rc)
                goto failed;
            if (actual.rsrc1 != expected.rsrc1 || actual.rsrc2 != expected.rsrc2 ||
                actual.user_sgprs != expected.user_sgprs ||
                actual.kernarg_sgpr != expected.kernarg_sgpr ||
                actual.lds_bytes != expected.lds_bytes ||
                actual.scratch_bytes != expected.scratch_bytes ||
                actual.gpu_entry - p->code->gpu_va != p->spec_kernels[i].entry_offset) {
                rc = failure(e, 10, "MTP bundle resources differ from pinned manifest");
                goto failed;
            }
            p->spec_kernels[i].device = actual;
            memcpy(p->spec_kernels[i].bundle_sha256, p->bundle.sha256, 65);
        }
        rc = bq_spec_bind(&p->spec, &p->control, &p->plan.mtp_descriptor, p->spec_kernels,
                          BQ_SPEC_KERNEL_COUNT, e);
        if (rc)
            goto failed;
        for (unsigned i = 0; i < BQ_SPEC_TENSOR_COUNT; ++i)
            p->spec.tensors[i] = (bne_ref){200, p->plan.mtp_descriptor.tensors[i].offset};
        for (unsigned i = 0; i < BQS_WORKSPACE_COUNT; ++i)
            p->spec.workspace[i] = (bne_ref){203 + i, 0};
        p->spec.table = (bne_ref){201, 0};
        p->spec.key_cache = (bne_ref){202, 0};
        p->spec.value_cache = (bne_ref){202, kb};
        p->spec.tq_split = 2 * kb;
        p->mtp_pieces[0] = (bne_load_piece){p->mtp_model, 0};
        p->mtp_pieces[1] = (bne_load_piece){p->mtp_table, p->plan.mtp_descriptor.weight_bytes};
    }
    static const uint32_t tq_table[40] = {
        0xc02d6e45u, 0xc0039f58u, 0xbfce1f1du, 0xbfa0262eu, 0xbf705f2du, 0xbf2790a4u, 0xbec60879u,
        0xbe030d12u, 0x3e030d12u, 0x3ec60879u, 0x3f2790a4u, 0x3f705f2du, 0x3fa0262eu, 0x3fce1f1du,
        0x40039f58u, 0x402d6e45u, 0xc01886ceu, 0xbfeaaee6u, 0xbfb722a6u, 0xbf8c2ae2u, 0xbf4bf7e8u,
        0xbf054a70u, 0xbe83c781u, 0,           0x3e83c781u, 0x3f054a70u, 0x3f4bf7e8u, 0x3f8c2ae2u,
        0x3fb722a6u, 0x3feaaee6u, 0x401886ceu, 0,           0x76452f77u, 0x1d5aee0du, 0xda3d646du,
        0x05d4b13du, 0x9642207cu, 0x5d203182u, 0x0d2a2a6du, 0xb4a5b633u};
    memcpy(workspace_bo(p, BQ_TQ_TABLE)->cpu, tq_table, sizeof(tq_table));
    float *rope = workspace_bo(p, BQ_ROPE)->cpu;
    uint32_t half = p->descriptor.rope_dim / 2;
    for (uint32_t pos = 0; pos < options->context_cap; ++pos)
        for (uint32_t i = 0; i < half; ++i) {
            double angle =
                pos * pow((double)p->descriptor.rope_theta, -2.0 * i / p->descriptor.rope_dim);
            rope[(uint64_t)pos * p->descriptor.rope_dim + i] = (float)cos(angle);
            rope[(uint64_t)pos * p->descriptor.rope_dim + half + i] = (float)sin(angle);
        }
    {
        bnr_sha256 s;
        unsigned char digest[32];
        bnr_sha256_init(&s);
        bnr_sha256_update(&s, rope, (size_t)p->plan.workspace_bytes[BQ_ROPE]);
        bnr_sha256_final(&s, digest);
        bnr_sha256_hex(digest, p->rope_sha256);
    }
    p->commands = calloc(COMMAND_BYTES / 4, sizeof(uint32_t));
    p->ids = malloc((size_t)p->descriptor.vocab * 4);
    size_t row_bytes = p->descriptor.hidden / 2 + p->descriptor.hidden / 16;
    p->row_cache = malloc(ROW_CACHE * row_bytes);
    p->row_tags = malloc(ROW_CACHE * sizeof(int32_t));
    if (!p->commands || !p->ids || !p->row_cache || !p->row_tags) {
        rc = failure(e, 20, "control bounded host workspace allocation failed");
        goto failed;
    }
    for (unsigned i = 0; i < ROW_CACHE; ++i)
        p->row_tags[i] = -1;
    rc = bne_executor_init(&p->executor, device, (bne_buffer_table){p->bindings, p->binding_count},
                           p->args, p->readback, p->owned, p->owned_count, p->commands,
                           COMMAND_BYTES / 4, policy, policy_userdata, e);
    if (rc)
        goto failed;
    p->executor_initialized = true;
    rc = bq_control_validate(&p->control, e);
    if (rc)
        goto failed;
    bnr_cpu_write_complete();
    *out = p;
    return 0;
failed: {
    bnr_error cleanup = {0};
    int closed = bq_package_free(p, &cleanup);
    if (closed) {
        *out = p;
        if (e)
            *e = cleanup;
        return closed;
    }
}
    return rc;
}
int bq_package_load(bq_package *p, const char *path, const char *expected,
                    bne_verify_loaded_fn verify, void *userdata, bnr_error *e) {
    if (!p || !path || !p->executor_initialized || p->host_loaded || p->weights_fd >= 0 ||
        p->destroying)
        return failure(e, 20, "control package is unallocated, already loaded or owns a source FD");
    p->weights_fd = open(path, O_RDONLY | O_CLOEXEC);
    if (p->weights_fd < 0)
        return failure(e, 20, "cannot open control weights");
    if (fstat(p->weights_fd, &p->weights_identity))
        return failure(e, 20, "cannot identify control weights file");
    int rc = bne_load_fd(p->weights_fd, p->plan.file_weights, expected, p->pieces, p->piece_count,
                         p->piece_receipts, &p->load, verify, userdata, e);
    if (rc)
        return rc;
    const bq_tensor *ids = &p->descriptor.tensors[p->descriptor.tensor_count - 1];
    if (read_at(p->weights_fd, p->ids, (size_t)p->descriptor.vocab * 4, ids->offset))
        return failure(e, 20, "cannot load pinned control row-to-token map");
    for (uint32_t i = 0; i < p->descriptor.vocab; ++i)
        if (p->ids[i] >= p->descriptor.tensors[0].rows)
            return failure(e, 10, "control token map refers beyond embedding rows");
    p->host_loaded = true;
    identity(p);
    return bne_session_init(
        &p->session, p->package_sha256, p->descriptor.context_cap,
        bq_recurrent_state_bytes(&p->control, p->plan.options.mtp_index_path != NULL), e);
}
int bq_package_load_mtp(bq_package *p, const char *path, bne_verify_loaded_fn verify,
                        void *userdata, bnr_error *e) {
    if (!p || !path || !p->plan.options.mtp_index_path || !p->host_loaded || p->mtp_loaded ||
        p->mtp_fd >= 0 || p->destroying || p->session.committed || p->session.in_flight ||
        p->executor.fence.private_data)
        return failure(e, 20, "MTP load requires an explicitly allocated fresh control package");
    p->mtp_fd = open(path, O_RDONLY | O_CLOEXEC);
    if (p->mtp_fd < 0 || fstat(p->mtp_fd, &p->mtp_identity))
        return failure(e, 20, "cannot open/identify pinned MTP weights");
    int rc = bne_load_fd(p->mtp_fd, p->plan.mtp_weight_bytes, BQ_MTP_WEIGHTS_SHA256, p->mtp_pieces,
                         2, p->mtp_piece_receipts, &p->mtp_load, verify, userdata, e);
    if (rc)
        return rc;
    p->mtp_loaded = true;
    uint32_t *state = p->mtp_workspace[BQS_STATE]->cpu;
    const uint32_t stops[] = {248046, 248044, 248069, UINT32_MAX};
    for (unsigned i = 0; i < 4; ++i) {
        int32_t row = stops[i] == UINT32_MAX ? -1 : bq_package_row_of_token(p, stops[i]);
        state[BQS_ST_STOPROWS + i] = row < 0 ? UINT32_MAX : (uint32_t)row;
    }
    bnr_cpu_write_complete();
    identity(p);
    return bne_session_init(&p->session, p->package_sha256, p->descriptor.context_cap,
                            bq_recurrent_state_bytes(&p->control, true), e);
}
const bne_load_receipt *bq_package_mtp_load_receipt(const bq_package *p) {
    return p && p->plan.options.mtp_index_path ? &p->mtp_load : NULL;
}
static int mtp_ready(const bq_package *p, bnr_error *e) {
    if (!p->plan.options.mtp_index_path)
        return 0;
    if (!p->mtp_loaded || !p->mtp_load.file_hash_matched || p->mtp_load.pieces_gpu_verified != 2)
        return failure(e, 30, "MTP requires pinned weights and both actual GPU checksums");
    struct stat now;
    if (p->mtp_fd < 0 || fstat(p->mtp_fd, &now) || now.st_size != p->mtp_identity.st_size ||
        now.st_mtim.tv_sec != p->mtp_identity.st_mtim.tv_sec ||
        now.st_mtim.tv_nsec != p->mtp_identity.st_mtim.tv_nsec)
        return failure(e, 10, "MTP source changed after pinned load");
    return bq_spec_validate(&p->spec, e);
}
int bq_package_set_tuning(bq_package *p, const bq_swar_tuning *tuning, size_t count, bnr_error *e) {
    if (!p || p->destroying || count > 24 || (count && !tuning) || p->session.in_flight ||
        p->session.committed || p->executor.fence.private_data)
        return failure(e, 10, "control tuning import requires quiescent fresh state");
    for (size_t i = 0; i < count; ++i) {
        if (!tuning[i].rows || !tuning[i].columns ||
            (tuning[i].format != 6 && tuning[i].format != 8))
            return failure(e, 10, "invalid control tuning shape");
        for (unsigned n = 0; n < 4; ++n)
            if (tuning[i].variant[n] > 4)
                return failure(e, 10, "invalid control tuning variant");
            else if (tuning[i].format == 8 && tuning[i].variant[n] == 2)
                return failure(e, 30, "canonical control bundle has no q3 w16 provider");
    }
    if (count)
        memcpy(p->tuning, tuning, count * sizeof(*tuning));
    p->control.tuning = p->tuning;
    p->control.tuning_count = count;
    p->tuning_imported = true;
    p->control.forced_swar_variant = -1;
    p->control.partial_rows = 12416;
    p->tuning_source_sha256[0] = p->tuning_binary_sha256[0] = 0;
    p->linux_trial_inputs = false;
    if (p->host_loaded) {
        identity(p);
        return bne_session_init(
            &p->session, p->package_sha256, p->descriptor.context_cap,
            bq_recurrent_state_bytes(&p->control, p->plan.options.mtp_index_path != NULL), e);
    }
    return 0;
}
static bool rope_hash_valid(const char *s) {
    if (!s || strlen(s) != 64)
        return false;
    for (unsigned i = 0; i < 64; ++i)
        if (!((s[i] >= '0' && s[i] <= '9') || (s[i] >= 'a' && s[i] <= 'f')))
            return false;
    return true;
}
int bq_package_accept_rope_hash(bq_package *p, const char *expected, bnr_error *e) {
    if (!p || p->destroying || !rope_hash_valid(expected) || p->session.in_flight ||
        p->session.committed || p->executor.fence.private_data)
        return failure(e, 10, "RoPE hash import requires quiescent initial control state");
    if (strcmp(p->rope_sha256, expected))
        return failure(
            e, 10,
            "Linux RoPE table differs from Orbis golden input; exact fixture import required");
    p->rope_verified = true;
    return 0;
}
int bq_package_import_rope(bq_package *p, const char *path, const char *expected, bnr_error *e) {
    if (!p || p->destroying || !path || !rope_hash_valid(expected) || p->session.in_flight ||
        p->session.committed || p->executor.fence.private_data)
        return failure(e, 10, "RoPE fixture import requires quiescent initial control state");
    int fd = open(path, O_RDONLY | O_CLOEXEC);
    if (fd < 0)
        return failure(e, 20, "cannot open Orbis RoPE fixture");
    struct stat st;
    uint64_t bytes = p->plan.workspace_bytes[BQ_ROPE];
    if (fstat(fd, &st) || !S_ISREG(st.st_mode) || (uint64_t)st.st_size != bytes) {
        close(fd);
        return failure(e, 10, "Orbis RoPE fixture dimensions differ from package context");
    }
    unsigned char *data = malloc((size_t)bytes);
    if (!data) {
        close(fd);
        return failure(e, 20, "cannot allocate bounded RoPE fixture staging");
    }
    int rc = read_at(fd, data, (size_t)bytes, 0);
    int closed = close(fd);
    if (rc || closed) {
        free(data);
        return failure(e, 20, "Orbis RoPE fixture read/close failed");
    }
    bnr_sha256 s;
    unsigned char digest[32];
    char hex[65];
    bnr_sha256_init(&s);
    bnr_sha256_update(&s, data, (size_t)bytes);
    bnr_sha256_final(&s, digest);
    bnr_sha256_hex(digest, hex);
    if (strcmp(hex, expected)) {
        free(data);
        return failure(e, 10, "Orbis RoPE fixture SHA256 mismatch");
    }
    bnr_bo *rope = workspace_bo(p, BQ_ROPE);
    rc = bnr_bo_cpu_write_begin(rope, e);
    if (rc) {
        free(data);
        return rc;
    }
    memcpy(rope->cpu, data, (size_t)bytes);
    free(data);
    memcpy(p->rope_sha256, hex, 65);
    p->rope_verified = true;
    bnr_cpu_write_complete();
    if (p->host_loaded) {
        identity(p);
        return bne_session_init(
            &p->session, p->package_sha256, p->descriptor.context_cap,
            bq_recurrent_state_bytes(&p->control, p->plan.options.mtp_index_path != NULL), e);
    }
    return 0;
}
const char *bq_package_rope_sha256(const bq_package *p) {
    return p ? p->rope_sha256 : NULL;
}
int bq_package_import_tuning(bq_package *p, const char *path, const char *binary,
                             const char *source, bnr_error *e) {
    if (!p || p->destroying || p->session.in_flight || p->session.committed ||
        p->executor.fence.private_data)
        return failure(e, 10, "tuning fixture import requires quiescent initial state");
    bq_tuning_fixture fixture;
    int rc = bq_read_tuning_fixture(path, binary, source, &fixture, e);
    if (rc)
        return rc;
    if (fixture.prefill_rows != p->plan.options.prefill_rows)
        return failure(e, 10, "Orbis prefill geometry differs from allocated control recipe");
    if (fixture.mm_count)
        return failure(e, 30, "current q4s control recipe expects no interleaved-MM tuning table");
    rc = bq_package_set_tuning(p, fixture.swar, fixture.swar_count, e);
    if (rc)
        return rc;
    p->control.forced_swar_variant = fixture.swar_fixed;
    p->control.partial_rows = (uint32_t)fixture.partial_rows;
    memcpy(p->tuning_source_sha256, fixture.source_sha256, 65);
    memcpy(p->tuning_binary_sha256, fixture.binary_sha256, 65);
    if (p->host_loaded) {
        identity(p);
        return bne_session_init(
            &p->session, p->package_sha256, p->descriptor.context_cap,
            bq_recurrent_state_bytes(&p->control, p->plan.options.mtp_index_path != NULL), e);
    }
    return 0;
}
const char *bq_package_tuning_sha256(const bq_package *p) {
    return p ? p->tuning_source_sha256 : NULL;
}
int bq_package_ready(const bq_package *p, bnr_error *e) {
    if (p) {
        int rc = mtp_ready(p, e);
        if (rc)
            return rc;
    }
    if (p && p->destroying)
        return failure(e, 20, "control package is being released after a failure");
    if (!p || !p->host_loaded || !p->load.file_hash_matched)
        return failure(e, 30, "control package has not loaded pinned weights");
    if (p->load.pieces_gpu_verified != p->piece_count)
        return failure(e, 30, "control weights still require per-BO GPU checksum verification");
    if (!p->tuning_imported || !p->tuning_source_sha256[0])
        return failure(e, 30,
                       "control SWAR tuning must match the recorded Orbis recipe before execution");
    if (!p->rope_verified)
        return failure(e, 30, "control RoPE table has not matched/imported the Orbis golden input");
    if (bnr_device_caps(p->device)->mock)
        return failure(e, 30, "mock backend cannot execute control inference");
    if (p->session.poisoned || p->executor.poisoned)
        return failure(e, 20, "control state is poisoned by a prior device failure");
    /* A main-model Orbis recipe does not qualify the extra MTP shapes,
     * acceptance/replay or head carry. Only the explicit Linux trial currently
     * drives that path; the qualified prompt API does not feed its head. */
    if (p->plan.options.mtp_index_path)
        return failure(e, 30, "qualified MTP replay/tuning is unverified; explicit Linux trial required");
    return 0;
}
static int stage_row(bq_package *p, uint32_t token, uint32_t slot, bnr_error *e) {
    if (token >= p->descriptor.tensors[0].rows || slot >= p->plan.staging_rows)
        return failure(e, 10, "control embedding token/slot out of range");
    int rc = source_unchanged(p, e);
    if (rc)
        return rc;
    bnr_bo *stage = workspace_bo(p, BQ_STAGING);
    rc = bnr_bo_cpu_write_begin(stage, e);
    if (rc)
        return rc;
    uint32_t columns = p->descriptor.hidden, row_bytes = columns / 2 + columns / 16,
             cache = token & (ROW_CACHE - 1);
    unsigned char *row = p->row_cache + (size_t)cache * row_bytes;
    if (p->row_tags[cache] != (int32_t)token) {
        if (read_at(p->weights_fd, row, row_bytes,
                    p->descriptor.tensors[0].offset + (uint64_t)token * row_bytes))
            return failure(e, 20, "control embedding row read failed");
        p->row_tags[cache] = (int32_t)token;
    }
    float *dst = (float *)((unsigned char *)stage->cpu + (uint64_t)slot * columns * 4);
    for (uint32_t b = 0; b < columns / 32; ++b) {
        uint16_t h;
        memcpy(&h, row + columns / 2 + b * 2, 2);
        uint32_t ex = (h >> 10) & 31;
        uint32_t bits = ex ? ((h & 0x8000u) << 16) | ((ex + 112u) << 23) | ((h & 0x3ffu) << 13)
                           : (h & 0x8000u) << 16;
        float scale;
        memcpy(&scale, &bits, 4);
        const unsigned char *q = row + b * 16;
        for (unsigned j = 0; j < 16; ++j) {
            dst[b * 32 + j] = ((float)(q[j] & 15) - 8.0f) * scale;
            dst[b * 32 + 16 + j] = ((float)(q[j] >> 4) - 8.0f) * scale;
        }
    }
    return 0;
}
int bq_package_linux_trial_inputs(bq_package *p, bnr_error *e) {
    if (!p || p->destroying || !p->plan.options.linux_vm || p->session.committed ||
        p->session.in_flight || p->executor.fence.private_data || !rope_hash_valid(p->rope_sha256))
        return failure(e, 30, "Linux source inputs require a fresh Linux-VM package");
    int rc = bq_package_set_tuning(p, NULL, 0, e);
    if (!rc)
        p->linux_trial_inputs = true;
    if (!rc && p->host_loaded) {
        identity(p);
        rc = bne_session_init(
            &p->session, p->package_sha256, p->descriptor.context_cap,
            bq_recurrent_state_bytes(&p->control, p->plan.options.mtp_index_path != NULL), e);
    }
    return rc;
}
static int trial_ready(const bq_package *p, bnr_error *e) {
    if (p) {
        int rc = mtp_ready(p, e);
        if (rc)
            return rc;
    }
    if (!p || !p->host_loaded || !p->load.file_hash_matched ||
        p->load.pieces_gpu_verified != p->piece_count || !p->linux_trial_inputs ||
        !p->plan.options.linux_vm)
        return failure(
            e, 30, "Linux trial requires pinned weights, GPU checksums and explicit source inputs");
    if (p->destroying || p->session.poisoned || p->executor.poisoned)
        return failure(e, 20, "Linux trial package is retained or poisoned");
    if (bnr_device_caps(p->device)->mock)
        return failure(e, 30, "mock backend cannot execute Linux trial inference");
    return 0;
}
static int execute(bq_package *p, const uint32_t *tokens, uint32_t count, uint32_t position,
                   float inv, uint32_t seed, uint64_t cost, uint32_t *next, bool trial,
                   bool batched, bnr_error *e) {
    int rc = trial ? trial_ready(p, e) : bq_package_ready(p, e);
    if (rc)
        return rc;
    if (!tokens || !count || count > p->plan.options.prefill_rows || (!batched && count != 1) ||
        !next || !cost || cost > UINT64_C(500000000))
        return failure(e, 10, "control decode requires output and qualified bounded work estimate");
    if (p->plan.options.mtp_index_path)
        batched = true;
    for (uint32_t i = 0; i < count; ++i) {
        rc = stage_row(p, tokens[i], i, e);
        if (rc)
            return rc;
    }
    rc = bne_session_begin(&p->session, position, count, e);
    if (rc)
        return rc;
    rc = bne_executor_begin(&p->executor, e);
    if (!rc) {
        if (batched)
            rc = bq_emit_prefill(&p->control, p->control.workspace[BQ_STAGING], tokens, count,
                                 position, true, inv, seed, e);
        else
            rc = bq_emit_step(&p->control, position, tokens[0], 0, true, inv, seed, e);
    }
    if (!rc && p->plan.options.mtp_index_path) {
        rc = bq_spec_emit_prefill(&p->spec, p->control.workspace[BQ_STAGING], count, position, e);
        p->mtp_drafted = false;
    }
    if (!rc)
        rc = bne_executor_submit(&p->executor, count, batched ? count : 0, cost, e);
    if (rc) {
        if (!p->executor.fence.private_data) {
            bnr_error discarded = {0};
            int cleanup = bne_executor_discard(&p->executor, &discarded);
            p->session.in_flight = false;
            p->session.pending = 0;
            if (cleanup) {
                if (e)
                    *e = discarded;
                return cleanup;
            }
        } else
            p->session.poisoned = true;
        return rc;
    }
    rc = bne_executor_wait(&p->executor, UINT64_C(2000000000), e);
    bnr_error committed = {0};
    int state = bne_session_commit(&p->session, rc, &committed);
    if (rc)
        return rc;
    if (state) {
        if (e)
            *e = committed;
        return state;
    }
    uint32_t row;
    memcpy(&row, workspace_bo(p, BQ_LAST)->cpu, 4);
    if (row >= p->descriptor.vocab) {
        p->session.poisoned = true;
        return failure(e, 10, "control GPU sampler returned invalid row");
    }
    p->last_row = row;
    *next = bq_package_token_of_row(p, row);
    return 0;
}
int bq_package_decode(bq_package *p, uint32_t token, uint32_t position, float inv, uint32_t seed,
                      uint64_t cost, uint32_t *next, bnr_error *e) {
    return execute(p, &token, 1, position, inv, seed, cost, next, false, false, e);
}
int bq_package_decode_linux_trial(bq_package *p, uint32_t token, uint32_t position, float inv,
                                  uint32_t seed, uint64_t cost, uint32_t *next, bnr_error *e) {
    return execute(p, &token, 1, position, inv, seed, cost, next, true, false, e);
}
int bq_package_prefill_linux_trial(bq_package *p, const uint32_t *tokens, uint32_t count,
                                   uint32_t position, float inv, uint32_t seed, uint64_t cost,
                                   uint32_t *next, bnr_error *e) {
    return execute(p, tokens, count, position, inv, seed, cost, next, true, true, e);
}
/* Exact per-cycle ownership: D (if absent), V/accept/recurrent commit, carry, D.
 * This engineering path is unqualified until real device numerical evidence. */
static uint32_t *mtp_state(bq_package *p) {
    return p->mtp_workspace[BQS_STATE]->cpu;
}
int bq_mtp_fail_stage(bne_session *session, bne_executor *executor, int status, bnr_error *e) {
    if (!session || !executor || !status)
        return failure(e, 10, "MTP failure requires session, executor and nonzero status");
    session->poisoned = true;
    if (!executor->fence.private_data) {
        bnr_error discarded = {0};
        int rc = bne_executor_discard(executor, &discarded);
        if (rc) {
            if (e)
                *e = discarded;
            return rc;
        }
    }
    return status;
}
static int mtp_submit(bq_package *p, uint32_t rows, uint64_t cost, bnr_error *e) {
    int rc = bne_executor_submit(&p->executor, rows, rows, cost, e);
    if (!rc)
        rc = bne_executor_wait(&p->executor, UINT64_C(2000000000), e);
    if (!rc) {
        uint64_t before, after;
        memcpy(&before, p->readback->cpu, 8);
        memcpy(&after, (const unsigned char *)p->readback->cpu + 8, 8);
        if (after <= before || after - before > UINT64_C(50000000))
            rc = failure(e, 30, "MTP submission exceeds calibrated 500ms cap or has no timestamp");
        else
            p->mtp_gpu_ticks += after - before;
    }
    if (rc)
        return bq_mtp_fail_stage(&p->session, &p->executor, rc, e);
    return rc;
}
static int mtp_draft(bq_package *p, const uint32_t *rows, uint32_t n, uint32_t first,
                     uint32_t token, bool staged, float inv, uint32_t seed, uint64_t cost,
                     bnr_error *e) {
    int rc = staged ? stage_row(p, token, 0, e) : 0;
    if (!rc)
        rc = bnr_bo_cpu_write_begin(p->mtp_workspace[BQS_STATE], e);
    if (rc)
        return rc;
    /* Do not let a draft-chain position index the RoPE table beyond context. */
    if (first >= p->descriptor.context_cap || n > p->descriptor.context_cap - first)
        return failure(e, 10, "MTP pair-cache context exhausted");
    uint32_t room = p->descriptor.context_cap - first - n;
    p->spec.kmax = room ? 2 : 1;
    uint32_t *st = mtp_state(p);
    st[BQS_ST_STOP] = p->spec.kmax ? 0 : 1;
    st[BQS_ST_K] = 0;
    bnr_cpu_write_complete();
    rc = bne_executor_begin(&p->executor, e);
    if (!rc)
        rc = bq_spec_emit_draft(&p->spec, rows, n, first, staged, inv,
                                seed * UINT32_C(2654435761) + 17, e);
    if (!rc)
        rc = mtp_submit(p, n, cost, e);
    if (!rc)
        p->mtp_drafted = true;
    return rc;
}
int bq_mtp_commit_acceptance(bne_session *session, uint32_t proposed, uint32_t vocab,
                             const uint32_t *state, uint32_t *accepted, uint32_t *next_row,
                             bnr_error *e) {
    if (!session || !state || !accepted || !next_row || !vocab || proposed > 2 ||
        !session->in_flight || session->poisoned || session->pending != proposed + 1)
        return failure(e, 10, "MTP acceptance requires an aligned in-flight K2 session");
    uint32_t kept = state[BQS_ST_J], row = state[BQS_ST_NEXT];
    if (kept > proposed || row >= vocab || state[BQS_ST_COMMIT] != kept + 1) {
        session->poisoned = true;
        return failure(e, 10, "MTP acceptance/frontier receipt is invalid");
    }
    session->pending = kept + 1;
    int rc = bne_session_commit(session, 0, e);
    if (!rc) {
        *accepted = kept;
        *next_row = row;
    }
    return rc;
}
int bq_package_mtp_step_linux_trial(bq_package *p, uint32_t token, uint32_t position, float inv,
                                    uint32_t seed, uint32_t max_new, uint64_t cost,
                                    bq_mtp_step_receipt *receipt, bnr_error *e) {
    if (!receipt)
        return failure(e, 10, "MTP cycle receipt is required");
    memset(receipt, 0, sizeof(*receipt));
    int rc = trial_ready(p, e);
    if (rc)
        return rc;
    if (!p->plan.options.mtp_index_path || !max_new || !cost || cost > UINT64_C(500000000) ||
        !isfinite(inv) || inv < 0 || !position || position != p->session.committed ||
        position >= p->descriptor.context_cap || p->session.in_flight)
        return failure(e, 10, "MTP requires an aligned, bounded, nonempty prompt frontier");
    rc = source_unchanged(p, e);
    if (rc)
        return rc;
    p->mtp_gpu_ticks = 0;
    int32_t row0 = bq_package_row_of_token(p, token);
    bool staged = row0 < 0 || (uint32_t)row0 >= p->plan.mtp_descriptor.draft_rows;
    uint32_t rr = row0 < 0 ? 0 : (uint32_t)row0;
    if (!p->mtp_drafted)
        rc = mtp_draft(p, &rr, 1, position - 1, token, staged, inv, seed, cost, e);
    if (rc)
        goto poisoned;
    uint32_t *st = mtp_state(p);
    uint32_t proposed = st[BQS_ST_STOP] && !st[BQS_ST_K] ? 0 : st[BQS_ST_K];
    if (proposed > 2 || proposed > BQ_SPEC_KMAX) {
        rc = failure(e, 10, "MTP draft count exceeds base-console K2");
        goto poisoned;
    }
    uint32_t room = p->descriptor.context_cap - position - 1;
    if (proposed > room)
        proposed = room;
    if (proposed >= max_new)
        proposed = max_new - 1;
    uint32_t draft[BQ_SPEC_KMAX] = {0};
    for (uint32_t i = 0; i < proposed; ++i) {
        draft[i] = st[BQS_ST_D + i];
        if (draft[i] >= p->plan.mtp_descriptor.draft_rows) {
            rc = failure(e, 10, "MTP draft row exceeds pinned draft table");
            goto poisoned;
        }
    }
    if (staged)
        rc = stage_row(p, token, 0, e);
    if (!rc)
        rc = bnr_bo_cpu_write_begin(p->mtp_workspace[BQS_STATE], e);
    if (rc)
        goto poisoned;
    st[BQS_ST_K] = proposed;
    st[BQS_ST_J] = st[BQS_ST_NEXT] = UINT32_MAX;
    st[BQS_ST_COMMIT] = 0;
    bnr_cpu_write_complete();
    rc = bne_session_begin(&p->session, position, proposed + 1, e);
    if (!rc)
        rc = bne_executor_begin(&p->executor, e);
    if (!rc)
        rc = bq_spec_emit_verify(&p->spec, rr, staged, position, proposed, inv, seed, e);
    if (!rc)
        rc = mtp_submit(p, proposed + 1, cost, e);
    if (rc)
        goto poisoned;
    uint32_t accepted = 0, next_row = 0;
    rc = bq_mtp_commit_acceptance(&p->session, proposed, p->descriptor.vocab, st, &accepted,
                                  &next_row, e);
    if (rc)
        goto poisoned;
    uint32_t next = bq_package_token_of_row(p, next_row);
    bool stop = false;
    for (unsigned i = 0; i < 4; ++i)
        stop |= st[BQS_ST_STOPROWS + i] == next_row;
    if (stop) {
        rc = bne_executor_begin(&p->executor, e);
        if (!rc)
            rc = bq_spec_emit_stop_carry(&p->spec, draft, accepted, position, e);
        if (!rc)
            rc = mtp_submit(p, accepted + 1, cost, e);
        p->mtp_drafted = false;
    } else {
        rc = bne_executor_begin(&p->executor, e);
        if (!rc)
            rc = bq_spec_emit_shift_carry(&p->spec, accepted, e);
        if (!rc)
            rc = mtp_submit(p, accepted + 1, cost, e);
        uint32_t rows[BQ_SPEC_KMAX + 1];
        for (uint32_t i = 0; i < accepted; ++i)
            rows[i] = draft[i];
        rows[accepted] = next_row;
        if (!rc)
            rc = mtp_draft(p, rows, accepted + 1, position, next,
                           next_row >= p->plan.mtp_descriptor.draft_rows, inv, seed, cost, e);
    }
    if (rc)
        goto poisoned;
    p->last_row = next_row;
    receipt->proposed = proposed;
    receipt->accepted = accepted;
    receipt->committed = accepted + 1;
    receipt->next_token = next;
    for (uint32_t i = 0; i < accepted; ++i)
        receipt->accepted_tokens[i] = bq_package_token_of_row(p, draft[i]);
    receipt->gpu_ticks = p->mtp_gpu_ticks;
    receipt->cycles = ++p->mtp_cycles;
    return 0;
poisoned:
    /* A later D/carry failure poisons even an already committed main frontier. */
    return bq_mtp_fail_stage(&p->session, &p->executor, rc, e);
}

static void add_stream_stats(bne_stream_stats *total, const bne_stream_stats *part) {
    total->calls += part->calls;
    total->submissions += part->submissions;
    total->estimated_ns += part->estimated_ns;
    if (part->max_submission_ns > total->max_submission_ns)
        total->max_submission_ns = part->max_submission_ns;
}
int bq_package_run(bq_package *p, const uint32_t *tokens, uint32_t n, uint32_t first, float inv,
                   uint32_t seed, const bne_cost_profile *profile, uint32_t *next,
                   bq_run_receipt *receipt, bnr_error *e) {
    if (!receipt)
        return failure(e, 10, "control prompt requires a run receipt");
    memset(receipt, 0, sizeof(*receipt));
    if (p && p->plan.options.mtp_index_path)
        return failure(e, 30, "MTP requires the explicit native batched prefill/trial API");
    int rc = bq_package_ready(p, e);
    if (rc)
        return rc;
    if (!tokens || !next || !n || first != p->session.committed ||
        first >= p->descriptor.context_cap || n > p->descriptor.context_cap - first ||
        !isfinite(inv) || inv < 0)
        return failure(e, 10, "control prompt token bounds/frontier or sampling invalid");
    for (uint32_t i = 0; i < n; ++i)
        if (tokens[i] >= p->descriptor.tensors[0].rows)
            return failure(e, 10, "control prompt token exceeds embedding vocabulary");
    /* Every native batch is preflighted before any of its state is changed.
     * Call costs must be stable for this hash-identified qualified profile. */
    for (uint32_t offset = 0; offset < n;) {
        bq_prompt_chunk chunk;
        rc = bq_prompt_next(n, offset, p->plan.options.prefill_rows, &chunk, e);
        if (rc)
            return rc;
        bne_stream_options options = {UINT64_C(500000000), UINT64_C(2000000000),
                                      chunk.batched ? chunk.count : 0, chunk.sample ? 1 : 0};
        bne_stream planned;
        rc = bne_stream_init(&planned, &p->executor, profile, &options, true, e);
        if (rc)
            return rc;
        memcpy(receipt->cost_profile_sha256, profile->sha256, 65);
        bq_control control = p->control;
        control.sink = (bne_sink){bne_stream_emit, &planned};
        rc = bq_emit_prompt_chunk(&control, &chunk, tokens, first, inv, seed, e);
        if (!rc)
            rc = bne_stream_finish(&planned, e);
        if (rc)
            return rc;
        for (uint32_t i = 0; i < chunk.count; ++i) {
            rc = stage_row(p, tokens[offset + i], chunk.staging_row + i, e);
            if (rc)
                return rc;
        }
        rc = bne_session_begin(&p->session, first + offset, chunk.count, e);
        if (rc)
            return rc;
        bne_stream actual;
        rc = bne_stream_init(&actual, &p->executor, profile, &options, false, e);
        if (rc) {
            p->session.in_flight = false;
            p->session.pending = 0;
            return rc;
        }
        control.sink = (bne_sink){bne_stream_emit, &actual};
        rc = bq_emit_prompt_chunk(&control, &chunk, tokens, first, inv, seed, e);
        if (!rc)
            rc = bne_stream_finish(&actual, e);
        add_stream_stats(&receipt->stream, &actual.stats);
        if (!rc && memcmp(&actual.stats, &planned.stats, sizeof(actual.stats)))
            rc = failure(e, 10, "qualified profile changed between preflight and execution");
        if (rc) {
            if (p->executor.fence.private_data) {
                p->session.poisoned = true;
                return rc;
            }
            bnr_error cleanup_error = {0};
            int cleanup = bne_executor_discard(&p->executor, &cleanup_error);
            if (actual.stats.submissions || p->executor.poisoned) {
                bnr_error state_error = {0};
                (void)bne_session_commit(&p->session, rc, &state_error);
            } else {
                p->session.in_flight = false;
                p->session.pending = 0;
            }
            if (cleanup && e)
                *e = cleanup_error;
            return cleanup ? cleanup : rc;
        }
        rc = bne_session_commit(&p->session, 0, e);
        if (rc)
            return rc;
        ++receipt->original_batches;
        receipt->committed_input_tokens += chunk.count;
        offset += chunk.count;
    }
    uint32_t row;
    memcpy(&row, workspace_bo(p, BQ_LAST)->cpu, 4);
    if (row >= p->descriptor.vocab) {
        p->session.poisoned = true;
        return failure(e, 10, "control GPU sampler returned invalid prompt row");
    }
    p->last_row = row;
    *next = bq_package_token_of_row(p, row);
    return 0;
}
int bq_package_free(bq_package *p, bnr_error *e) {
    if (!p)
        return 0;
    if (p->executor.fence.private_data)
        return failure(e, 20, "control package retained by outstanding GPU fence");
    p->destroying = true;
    for (size_t i = p->owned_count; i > 0; --i)
        if (p->owned[i - 1]) {
            int rc = bnr_bo_free(p->owned[i - 1], e);
            if (rc)
                return rc;
            p->owned[i - 1] = NULL;
        }
    int rc = bnr_va_span_free(p->weights, e);
    if (rc)
        return rc;
    p->weights = NULL;
    if (p->weights_fd >= 0) {
        int fd = p->weights_fd;
        p->weights_fd = -1;
        if (close(fd))
            return failure(e, 20, "closing control weights FD failed");
    }
    if (p->mtp_fd >= 0) {
        int fd = p->mtp_fd;
        p->mtp_fd = -1;
        if (close(fd))
            return failure(e, 20, "closing pinned MTP weights failed");
    }
    bnr_bundle_free(&p->bundle);
    free(p->commands);
    free(p->ids);
    free(p->row_cache);
    free(p->row_tags);
    free(p);
    return 0;
}
const bq_package_plan *bq_package_memory_plan(const bq_package *p) {
    return p ? &p->plan : NULL;
}
const bne_load_receipt *bq_package_load_receipt(const bq_package *p) {
    return p ? &p->load : NULL;
}
uint64_t bq_package_last_gpu_ticks(const bq_package *p) {
    if (!p || p->destroying || !p->session.committed || p->session.in_flight ||
        p->session.poisoned || p->executor.poisoned || p->executor.fence.private_data)
        return 0;
    uint64_t before, after;
    memcpy(&before, p->readback->cpu, sizeof(before));
    memcpy(&after, (const unsigned char *)p->readback->cpu + 8, sizeof(after));
    return after > before ? after - before : 0;
}
uint32_t bq_package_token_of_row(const bq_package *p, uint32_t row) {
    return p && p->host_loaded && row < p->descriptor.vocab ? p->ids[row] : row;
}
int32_t bq_package_row_of_token(const bq_package *p, uint32_t token) {
    if (!p || !p->host_loaded)
        return -1;
    if (p->last_row < p->descriptor.vocab && p->ids[p->last_row] == token)
        return (int32_t)p->last_row;
    for (uint32_t row = 0; row < p->descriptor.vocab; ++row)
        if (p->ids[row] == token)
            return (int32_t)row;
    return -1;
}
