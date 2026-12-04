/* SPDX-License-Identifier: GPL-3.0-only
 * Allocation geometry re-expressed from Garlic e8263d9 engine_init. Unused
 * Orbis voice-lending reservation is omitted, retaining every accessed TQ
 * address offset, scalar split, kernel, weight and numerical representation.
 */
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
            ",\"weight_vram_prefix_bytes\":%" PRIu64
            ",\"cpu_gpu_addresses_separate\":true,\"whole_model_on_one_console\":true}\n",
            p->options.context_cap, p->options.prefill_rows, p->resident_weights, p->file_weights,
            p->tq_low_plane, p->tq_high_plane, p->omitted_unused_orbis_reservation, p->gtt_bytes,
            p->vram_bytes, p->host_bytes, p->total_bytes, p->runtime_aux_gtt_bytes,
            p->options.weight_vram_bytes);
    return ferror(f) ? failure(e, 20, "plan report write failed") : 0;
}
