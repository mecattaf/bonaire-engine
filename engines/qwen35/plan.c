/* SPDX-License-Identifier: GPL-3.0-only
 * Allocation geometry re-expressed from Garlic e8263d9 engine_init. Unused
 * Orbis voice-lending reservation is omitted, retaining every accessed TQ
 * address offset, scalar split, kernel, weight and numerical representation.
 */
#include "hash.h"
#include "package.h"
#include <inttypes.h>
#include <stdio.h>
#include <string.h>
#define MIB (UINT64_C(1) << 20)
static uint64_t pages(uint64_t n) {
    return (n + 4095) & ~UINT64_C(4095);
}
static int failure(bnr_error *e, int status, const char *msg) {
    if (e) {
        memset(e, 0, sizeof(*e));
        e->status = status;
        snprintf(e->message, sizeof(e->message), "%s", msg);
    }
    return status;
}
static uint32_t mtp_u32(const unsigned char *p) {
    return (uint32_t)p[0] | (uint32_t)p[1] << 8 | (uint32_t)p[2] << 16 | (uint32_t)p[3] << 24;
}
static uint64_t mtp_u64(const unsigned char *p) {
    return mtp_u32(p) | (uint64_t)mtp_u32(p + 4) << 32;
}
int bq_read_mtp_index(const char *path, bq_spec_descriptor *d, bnr_error *e) {
    if (!path || !d)
        return failure(e, 20, "MTP index path and descriptor required");
    unsigned char data[588], digest[32];
    char hex[65];
    FILE *f = fopen(path, "rb");
    if (!f)
        return failure(e, 20, "cannot open pinned MTP index");
    size_t n = fread(data, 1, sizeof(data), f);
    int extra = fgetc(f), bad = ferror(f);
    fclose(f);
    if (bad || n != sizeof(data) || extra != EOF || memcmp(data, "PMTP", 4))
        return failure(e, 10, "bounded PMTP index extent or magic differs");
    bnr_sha256 sha;
    bnr_sha256_init(&sha);
    bnr_sha256_update(&sha, data, n);
    bnr_sha256_final(&sha, digest);
    bnr_sha256_hex(digest, hex);
    if (strcmp(hex, BQ_MTP_INDEX_SHA256))
        return failure(e, 10, "MTP index SHA256 differs from pinned control asset");
    memset(d, 0, sizeof(*d));
    d->draft_rows = mtp_u32(data + 4);
    d->weight_bytes = mtp_u64(data + 136);
    d->table_bytes = mtp_u64(data + 144);
    if (d->draft_rows != 32768 || d->weight_bytes != 136923136 || d->table_bytes != 75497472 ||
        mtp_u32(data + 152) != BQ_SPEC_TENSOR_COUNT)
        return failure(e, 10, "MTP descriptor differs from control geometry");
    for (unsigned i = 0; i < BQ_SPEC_TENSOR_COUNT; ++i) {
        const unsigned char *r = data + 156 + i * 36;
        bq_tensor *t = &d->tensors[i];
        t->offset = mtp_u64(r);
        t->bytes = mtp_u64(r + 8);
        t->rows = mtp_u32(r + 16);
        t->columns = mtp_u32(r + 20);
        t->scales = mtp_u64(r + 24);
        t->format = mtp_u32(r + 32);
        if (t->offset > d->weight_bytes || !t->bytes || t->bytes > d->weight_bytes - t->offset)
            return failure(e, 10, "MTP tensor exceeds pinned weight extent");
    }
    return 0;
}
static void placed(bq_package_plan *p, uint64_t n, enum bnr_domain domain) {
    if (domain == BNR_VRAM)
        p->vram_bytes += pages(n);
    else
        p->gtt_bytes += pages(n);
}
int bq_plan_control(const bq_descriptor *d, const bq_package_options *o, bq_package_plan *p,
                    bnr_error *e) {
    if (!d || !o || !p || d->layers != 32 || d->hidden != 4096 || d->intermediate != 12288 ||
        d->tensor_count != 308 || d->head_index != 306 || d->vocab != 248070)
        return failure(e, 30, "allocation plan requires unchanged Garlic control descriptor");
    if ((o->context_cap != 8192 && o->context_cap != 16384) || !o->prefill_rows ||
        o->prefill_rows > 32 ||
        (o->weight_domain != BNR_GTT_USWC && o->weight_domain != BNR_VRAM) ||
        (o->working_domain != BNR_GTT_USWC && o->working_domain != BNR_VRAM))
        return failure(e, 10, "invalid control context/prefill/placement options");
    if (o->weight_vram_bytes &&
        (o->weight_domain != BNR_GTT_USWC || (o->weight_vram_bytes & 4095) ||
         o->weight_vram_bytes > d->resident_weight_bytes))
        return failure(e, 10, "invalid control VRAM weight prefix");
    if (o->mtp_index_path && o->prefill_rows < BQ_SPEC_KMAX + 1)
        return failure(e, 10, "MTP requires at least four native prefill rows");
    memset(p, 0, sizeof(*p));
    p->options = *o;
    p->provisional = true;
    p->resident_weights = d->resident_weight_bytes;
    p->file_weights = d->file_weight_bytes;
    p->staging_rows = 2 * o->prefill_rows > 40 ? 2 * o->prefill_rows : 40;
    uint64_t conv = 2ull * d->key_heads * d->key_dim + (uint64_t)d->value_heads * d->value_dim;
    p->recurrent_conv_bytes = conv * 12;
    p->recurrent_delta_bytes = (uint64_t)d->value_heads * d->key_dim * d->value_dim * 4;
    uint32_t full = 0;
    for (uint32_t i = 0; i < d->layers; ++i)
        full += (d->attention_mask >> i) & 1;
    uint64_t kb = (uint64_t)d->kv_heads * 8192 * (d->head_dim / 2 + 4);
    p->tq_low_plane = (uint64_t)full * 2 * kb;
    p->tq_high_plane = o->context_cap > 8192 ? p->tq_low_plane : 0;
    uint64_t legacy_high = (uint64_t)full * (4096ull * d->kv_heads * d->head_dim * 2 +
                                             4096ull * d->kv_heads * (d->head_dim + 4));
    p->omitted_unused_orbis_reservation = legacy_high - p->tq_high_plane;
    uint64_t *w = p->workspace_bytes;
    w[BQ_X] = w[BQ_XN] = w[BQ_O] = w[BQ_DOWN] = (uint64_t)d->hidden * 4;
    w[BQ_ATTN] = (uint64_t)d->query_heads * d->head_dim * 4;
    w[BQ_HMLP] = (uint64_t)d->intermediate * 4;
    w[BQ_QKV] = (uint64_t)(2 * d->query_heads + 2 * d->kv_heads) * d->head_dim * 4;
    w[BQ_LIN] = (conv + (uint64_t)d->value_heads * d->value_dim + 2 * d->value_heads + 64) * 4;
    w[BQ_GU] = (uint64_t)2 * d->intermediate * 4;
    w[BQ_LOGITS] = (uint64_t)d->tensors[d->head_index].rows * 4;
    w[BQ_LAST] = 256;
    w[BQ_HISTORY] = 4096 * 4;
    w[BQ_STAGING] = (uint64_t)p->staging_rows * d->hidden * 4;
    w[BQ_ROPE] = (uint64_t)o->context_cap * d->rope_dim * 4;
    w[BQ_ATTN_PART] = (uint64_t)d->query_heads * (16384 / 64) * (d->head_dim + 2) * 4;
    w[BQ_TQ_TABLE] = 256;
    w[BQ_BSUM] =
        (uint64_t)(d->intermediate > d->hidden ? d->intermediate : d->hidden) / 32 * 4 + 4096;
    uint32_t mc = 0, mr = 0, wa = 0, wh = 0;
    for (uint32_t i = 0; i < d->tensor_count; ++i)
        if (d->tensors[i].format == 6 || d->tensors[i].format == 8) {
            if (d->tensors[i].columns > mc)
                mc = d->tensors[i].columns;
            if (d->tensors[i].rows > mr && d->tensors[i].rows <= 12416)
                mr = d->tensors[i].rows;
        }
    for (uint32_t i = 0; i < d->layers; ++i) {
        uint32_t b = d->layer_base[i], full_layer = (d->attention_mask >> i) & 1;
        uint32_t matrices[] = {b + (full_layer ? 4 : 2), b + (full_layer ? 5 : 7),
                               b + (full_layer ? 6 : 8), b + (full_layer ? 7 : 9)};
        for (unsigned j = 0; j < 4; ++j) {
            const bq_tensor *t = &d->tensors[matrices[j]];
            if (!(j & 1) && t->rows > wa)
                wa = t->rows;
            if ((j & 1) && t->columns > wh)
                wh = t->columns;
        }
    }
    w[BQ_X8] = (uint64_t)o->prefill_rows * mc * 4;
    w[BQ_DX8] = w[BQ_INIT8] = (uint64_t)o->prefill_rows * mc / 32 * 4;
    w[BQ_YP] = 16ull * mr * 4;
    w[BQ_PF_X] = w[BQ_PF_XN] = (uint64_t)o->prefill_rows * d->hidden * 4;
    w[BQ_PF_A] = (uint64_t)o->prefill_rows * wa * 4;
    w[BQ_PF_H] = (uint64_t)o->prefill_rows * wh * 4;
    p->kernel_code_bytes = pages(411460);
    p->kernarg_bytes = 4 * MIB;
    p->readback_bytes = 4096;
    p->runtime_aux_gtt_bytes = 8 * MIB;
    placed(p, p->resident_weights - o->weight_vram_bytes, o->weight_domain);
    if (o->weight_vram_bytes)
        placed(p, o->weight_vram_bytes, BNR_VRAM);
    placed(p, p->tq_low_plane + p->tq_high_plane, o->working_domain);
    for (uint32_t i = 0; i < d->layers; ++i)
        if (!(d->attention_mask >> i & 1)) {
            placed(p, p->recurrent_conv_bytes, o->working_domain);
            placed(p, p->recurrent_delta_bytes, o->working_domain);
        }
    for (unsigned i = 0; i < BQ_WORKSPACE_COUNT; ++i)
        placed(p, w[i],
               (i == BQ_LOGITS || i == BQ_LAST || i == BQ_HISTORY) ? BNR_GTT_CACHED
                                                                   : o->working_domain);
    p->gtt_bytes +=
        p->kernel_code_bytes + p->kernarg_bytes + p->readback_bytes + p->runtime_aux_gtt_bytes;
    p->host_bytes = 64 * MIB + 4 * MIB + 4096ull * (d->hidden / 2 + d->hidden / 16) + 4096 * 4 +
                    (uint64_t)d->vocab * 4 + MIB;
    if (o->mtp_index_path) {
        int rc = bq_read_mtp_index(o->mtp_index_path, &p->mtp_descriptor, e);
        if (rc)
            return rc;
        p->mtp_weight_bytes = p->mtp_descriptor.weight_bytes + p->mtp_descriptor.table_bytes;
        /* The donor always reserves both 8K TQ halves for its head. */
        p->mtp_cache_bytes = 4 * kb;
        uint64_t *m = p->mtp_workspace_bytes;
        uint64_t h = d->hidden, r = o->prefill_rows;
        m[BQS_E] = m[BQS_X] = m[BQS_XN] = m[BQS_OUTPUT] = r * h * 4;
        m[BQS_HC] = (r + 1) * h * 4;
        m[BQS_X_CAT] = r * 2 * h * 4;
        m[BQS_ATTN] = r * d->query_heads * d->head_dim * 4;
        m[BQS_DRAFT_LOGITS] = BQ_SPEC_KMAX * (uint64_t)p->mtp_descriptor.draft_rows * 4;
        m[BQS_VERIFY_LOGITS] = (BQ_SPEC_KMAX + 1) * (uint64_t)d->tensors[d->head_index].rows * 4;
        uint32_t linear = d->layers - full, ld = 0;
        for (uint32_t i = 0; i < d->layers; ++i)
            if (!(d->attention_mask >> i & 1))
                ld = d->tensors[d->layer_base[i] + 2].rows;
        m[BQS_RAW] = (uint64_t)linear * (BQ_SPEC_KMAX + 1) * conv * 4;
        m[BQS_XS] = (uint64_t)linear * (BQ_SPEC_KMAX + 1) * ld * 4;
        m[BQS_STATE] = 256;
        p->mtp_total_bytes = pages(p->mtp_descriptor.weight_bytes) +
                             pages(p->mtp_descriptor.table_bytes) + pages(p->mtp_cache_bytes);
        for (unsigned i = 0; i < BQS_WORKSPACE_COUNT; ++i)
            p->mtp_total_bytes += pages(m[i]);
        /* MTP tensors/cache stay GTT; STATE uses a cached readback BO. */
        p->gtt_bytes += p->mtp_total_bytes;
        p->host_bytes += 16384; /* descriptor, bound kernel records, receipts and CPU cycle state */
    }
    p->total_bytes = p->gtt_bytes + p->vram_bytes + p->host_bytes;
    return 0;
}
int bq_plan_gate(const bq_package_plan *p, const bnr_caps *caps, uint64_t expected_gtt,
                 uint64_t memtotal, uint64_t os_reserve, uint64_t vram_reserve,
                 bnr_lease_check lease, void *userdata, bnr_gate *gate, bnr_error *e) {
    if (!p || !gate)
        return failure(e, 20, "missing allocation plan or gate output");
    *gate = (bnr_gate){.expected_gtt_bytes = expected_gtt,
                       .memtotal_bytes = memtotal,
                       .os_reserve_bytes = os_reserve,
                       .package_bytes = p->total_bytes,
                       .lease_check = lease,
                       .lease_userdata = userdata,
                       .placement_aware = true,
                       .gtt_package_bytes = p->gtt_bytes,
                       .vram_package_bytes = p->vram_bytes,
                       .host_package_bytes = p->host_bytes,
                       .vram_reserve_bytes = p->vram_bytes ? vram_reserve : 0};
    return bnr_check_ledger(caps, gate, e);
}
int bq_plan_json(FILE *f, const bq_package_plan *p, bnr_error *e) {
    if (!f || !p)
        return failure(e, 20, "missing plan report destination");
    fprintf(f,
            "{\"schema_version\":1,\"model\":\"garlic-qwen35-9b-control\",\"provisional\":true,"
            "\"context_cap\":%u,\"prefill_rows\":%u,\"resident_weights_bytes\":%" PRIu64
            ",\"file_weights_bytes\":%" PRIu64 ",\"tq_low_plane_bytes\":%" PRIu64
            ",\"tq_high_plane_bytes\":%" PRIu64
            ",\"omitted_unused_orbis_reservation_bytes\":%" PRIu64 ",\"gtt_package_bytes\":%" PRIu64
            ",\"vram_package_bytes\":%" PRIu64 ",\"host_package_bytes\":%" PRIu64
            ",\"total_package_bytes\":%" PRIu64 ",\"runtime_aux_gtt_bytes\":%" PRIu64
            ",\"mtp_enabled\":%s,\"mtp_additional_gtt_bytes\":%" PRIu64
            ",\"mtp_index_sha256\":\"%s\",\"mtp_weight_bytes\":%" PRIu64
            ",\"mtp_cache_bytes\":%" PRIu64 ",\"weight_vram_prefix_bytes\":%" PRIu64
            ",\"cpu_gpu_addresses_separate\":true,\"whole_model_on_one_console\":true}\n",
            p->options.context_cap, p->options.prefill_rows, p->resident_weights, p->file_weights,
            p->tq_low_plane, p->tq_high_plane, p->omitted_unused_orbis_reservation, p->gtt_bytes,
            p->vram_bytes, p->host_bytes, p->total_bytes, p->runtime_aux_gtt_bytes,
            p->options.mtp_index_path ? "true" : "false", p->mtp_total_bytes,
            p->options.mtp_index_path ? BQ_MTP_INDEX_SHA256 : "", p->mtp_weight_bytes,
            p->mtp_cache_bytes, p->options.weight_vram_bytes);
    return ferror(f) ? failure(e, 20, "plan report write failed") : 0;
}
