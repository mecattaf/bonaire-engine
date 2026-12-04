/* SPDX-License-Identifier: GPL-3.0-only
 * Schedule donor: Garlic upstream e8263d9cea086297d826092b668d5c86a89a793a,
 * chat/engine.c. Re-expressed as typed calls and symbolic buffer bindings.
 */
#include "control.h"
#include "control_manifest.h"
#include "hash.h"
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum role {
    COPY,
    RMS,
    EMBED,
    CONV,
    DELTA,
    QK,
    ATTN,
    COMB,
    QKTQ,
    ATTNTQ,
    COMBTQ,
    SIG,
    ADD,
    SILU,
    SAMPLE,
    QUANT,
    SUMSPLIT,
    BSUM,
    MV,
    MVI,
    MVI8,
    MV3,
    MV38,
    RMSR,
    CONVR,
    DELTAR,
    SIGR,
    SILUR,
    MM4R,
    MM3R,
    SWAR_BASE
};
typedef struct {
    const char *name, *spec, *interface_name;
} kernel_template;
static const kernel_template templates[SWAR_BASE] = {
    {"copy_f32", "ppu", "copy/f32/f32.garlic"},
    {"rmsnorm", "pppuf", "norm.rms/f32/f32.garlic"},
    {"embed_q4i", "pppupu", "embedding/q4i/f32.garlic"},
    {"conv_silu", "pppu", "conv.causal4/f32/f32.garlic"},
    {"delta_step", "ppppppuuf", "delta.step/f32/f32.garlic"},
    {"qk_rope_cache", "ppppppuuufq", "attn.qk-cache/kv-native/f32.garlic"},
    {"attn_part", "pppppuuufq", "attn.decode/kv-native/f32.garlic"},
    {"attn_combine", "ppuu", "attn.merge/kv-native/f32.garlic"},
    {"qk_rope_cache_tq", "pppppppuuufq", "attn.qk-cache/kv-tq4/f32.garlic"},
    {"attn_part_tq", "pppppuuufq", "attn.decode/kv-tq4/f32.garlic"},
    {"attn_combine_tq", "pppuu", "attn.merge/kv-tq4/f32.garlic"},
    {"mul_sigmoid", "ppu", "gate.sigmoid/f32/f32.garlic"},
    {"add", "ppu", "elementwise.add/f32/f32.garlic"},
    {"silu_mul", "ppu", "activation.silu-mul/f32/f32.garlic"},
    {"sample", "pufuppuf", "sampling.min-p/f32/f32.garlic"},
    {"quant_x8", "ppppup", "activation.quantize/i8/f32.garlic"},
    {"sum_split", "ppuuup", "linear.split-merge/f32/f32.garlic"},
    {"block_sums", "ppu", "linear.block-sums/f32/f32.garlic"},
    {"matvec_q4", "ppppu", "linear.decode/q4/f32.garlic"},
    {"matvec_q4i", "pppppu", "linear.decode/q4i/f32.garlic"},
    {"matvec_q4i8", "pppppu", "linear.decode/q4i/f32.garlic"},
    {"matvec_q3i", "pppppu", "linear.decode/q3i/f32.garlic"},
    {"matvec_q3i8", "pppppu", "linear.decode/q3i/f32.garlic"},
    {"rmsnorm_rows", "pppuf", "norm.rms.rows/f32/f32.garlic"},
    {"conv_silu_rows", "pppuuu", "conv.causal4.rows/f32/f32.garlic"},
    {"delta_rows", "ppppppuufuu", "delta.rows/f32/f32.garlic"},
    {"mul_sigmoid_rows", "ppuuu", "gate.sigmoid.rows/f32/f32.garlic"},
    {"silu_mul_rows", "ppuu", "activation.silu-mul.rows/f32/f32.garlic"},
    {"mm_q4i_rows", "ppppuuuu", "linear.prefill/q4i/f32.garlic"},
    {"mm_q3i_rows", "ppppuuuu", "linear.prefill/q3i/f32.garlic"}};
static int failure(bnr_error *e, int code, const char *msg) {
    if (e) {
        memset(e, 0, sizeof(*e));
        e->status = code;
        snprintf(e->message, sizeof(e->message), "%s", msg);
    }
    return code;
}
static uint32_t u32(const unsigned char *p) {
    return (uint32_t)p[0] | (uint32_t)p[1] << 8 | (uint32_t)p[2] << 16 | (uint32_t)p[3] << 24;
}
static uint64_t u64(const unsigned char *p) {
    return u32(p) | (uint64_t)u32(p + 4) << 32;
}
static float f32(const unsigned char *p) {
    uint32_t bits = u32(p);
    float value;
    memcpy(&value, &bits, 4);
    return value;
}
int bq_read_control_index(const char *path, bq_descriptor *d, bnr_error *e) {
    if (!path || !d)
        return failure(e, 20, "missing control index input");
    FILE *f = fopen(path, "rb");
    if (!f)
        return failure(e, 20, "cannot open pinned control index");
    unsigned char data[224 + BQ_MAX_TENSORS * 36];
    size_t n = fread(data, 1, sizeof(data), f);
    int extra = fgetc(f), bad = ferror(f);
    fclose(f);
    if (bad || extra != EOF || n < 224 || memcmp(data, "PMQ5", 4))
        return failure(e, 10, "invalid bounded PMQ5 index");
    bnr_sha256 sha;
    unsigned char digest[32];
    char hex[65];
    bnr_sha256_init(&sha);
    bnr_sha256_update(&sha, data, n);
    bnr_sha256_final(&sha, digest);
    bnr_sha256_hex(digest, hex);
    if (strcmp(hex, BQ_CONTROL_INDEX_SHA256))
        return failure(e, 10, "control index SHA256 mismatch");
    memset(d, 0, sizeof(*d));
    d->layers = u32(data + 4);
    d->hidden = u32(data + 8);
    d->intermediate = u32(data + 12);
    d->query_heads = u32(data + 16);
    d->kv_heads = u32(data + 20);
    d->head_dim = u32(data + 24);
    d->vocab = u32(data + 28);
    d->context_cap = u32(data + 32);
    d->epsilon = f32(data + 44);
    d->rope_theta = f32(data + 48);
    d->resident_weight_bytes = u64(data + 180);
    d->tensor_count = u32(data + 188);
    d->key_heads = u32(data + 192);
    d->value_heads = u32(data + 196);
    d->key_dim = u32(data + 200);
    d->value_dim = u32(data + 204);
    d->rope_dim = u32(data + 208);
    d->attention_mask = u32(data + 212);
    uint32_t flags = u32(data + 220);
    d->cpu_embedding = (flags & 2) != 0;
    d->vocab_map = (flags & 4) != 0;
    if (!d->layers || d->layers > BQ_MAX_LAYERS || d->tensor_count > BQ_MAX_TENSORS ||
        224 + (uint64_t)d->tensor_count * 36 != n)
        return failure(e, 10, "control index tensor extent mismatch");
    d->head_index = flags & 1 ? d->tensor_count - 1 - (unsigned)d->vocab_map : 0;
    for (uint32_t i = 0, b = 2; i < d->layers; ++i) {
        d->layer_base[i] = b;
        b += (d->attention_mask >> i & 1) ? 8 : 10;
    }
    for (uint32_t i = 0; i < d->tensor_count; ++i) {
        const unsigned char *p = data + 224 + i * 36;
        bq_tensor *t = &d->tensors[i];
        t->offset = u64(p);
        t->bytes = u64(p + 8);
        t->rows = u32(p + 16);
        t->columns = u32(p + 20);
        t->scales = u64(p + 24);
        t->format = u32(p + 32);
        if (t->offset > UINT64_MAX - t->bytes)
            return failure(e, 10, "control tensor extent overflow");
        if (t->offset + t->bytes > d->file_weight_bytes)
            d->file_weight_bytes = t->offset + t->bytes;
    }
    return 0;
}
const char *bq_control_manifest_sha256(void) {
    return BQ_MANIFEST_SHA256;
}
bool bq_control_has_kernel(const char *name) {
    if (!name)
        return false;
    for (size_t i = 0; i < sizeof(bq_kernel_facts) / sizeof(bq_kernel_facts[0]); ++i)
        if (!strcmp(name, bq_kernel_facts[i].symbol))
            return true;
    return false;
}
bool bq_control_kernel_template(const char *symbol, bne_kernel *kernel) {
    if (!symbol || !kernel)
        return false;
    for (size_t i = 0; i < sizeof(bq_kernel_facts) / sizeof(bq_kernel_facts[0]); ++i) {
        const bq_kernel_fact *f = &bq_kernel_facts[i];
        if (strcmp(symbol, f->symbol))
            continue;
        memset(kernel, 0, sizeof(*kernel));
        snprintf(kernel->symbol, sizeof(kernel->symbol), "%s", f->symbol);
        snprintf(kernel->argument_spec, sizeof(kernel->argument_spec), "%s", f->spec);
        snprintf(kernel->interface_name, sizeof(kernel->interface_name), "%s", f->interface_name);
        memcpy(kernel->bundle_sha256, BQ_CONTROL_BUNDLE_SHA256, 65);
        kernel->entry_offset = f->entry;
        kernel->device = (bnr_kernel){.rsrc1 = f->rsrc1,
                                      .rsrc2 = f->rsrc2,
                                      .user_sgprs = f->user_sgprs,
                                      .kernarg_sgpr = f->kernarg_sgpr,
                                      .kernarg_size = f->kernarg_bytes,
                                      .lds_bytes = f->lds_bytes,
                                      .scratch_bytes = f->scratch_bytes,
                                      .local = {f->local[0], f->local[1], f->local[2]}};
        return true;
    }
    return false;
}
const bne_kernel *bq_control_kernel(const bq_control *c, const char *symbol) {
    if (!c || !symbol)
        return NULL;
    for (unsigned i = 0; i < BQ_KERNEL_COUNT; ++i)
        if (c->kernels[i] && !strcmp(c->kernels[i]->symbol, symbol))
            return c->kernels[i];
    return NULL;
}
int bq_emit_named(bq_control *c, const char *symbol, uint32_t groups, uint32_t threads,
                  const bne_arg *arguments, unsigned count, bnr_error *e) {
    const bne_kernel *kernel = bq_control_kernel(c, symbol);
    if (!kernel)
        return failure(e, 30, "required control kernel is absent");
    return bne_call_emit_range(c->sink, kernel, c->emitting_layer, c->emitting_position,
                               c->emitting_count, groups, threads, arguments, count, e);
}
size_t bq_kernel_templates(bne_kernel *k, size_t capacity) {
    if (!k || capacity < BQ_KERNEL_COUNT)
        return BQ_KERNEL_COUNT;
    memset(k, 0, sizeof(*k) * BQ_KERNEL_COUNT);
    for (unsigned i = 0; i < SWAR_BASE; ++i) {
        snprintf(k[i].symbol, sizeof(k[i].symbol), "%s", templates[i].name);
        snprintf(k[i].argument_spec, sizeof(k[i].argument_spec), "%s", templates[i].spec);
        snprintf(k[i].interface_name, sizeof(k[i].interface_name), "%s",
                 templates[i].interface_name);
    }
    const char *variants[] = {"w4", "w8", "w16", "w8_s2", "w8_s4"};
    for (unsigned q3 = 0; q3 < 2; ++q3)
        for (unsigned count = 0; count < 4; ++count)
            for (unsigned v = 0; v < 5; ++v) {
                unsigned i = SWAR_BASE + q3 * 20 + count * 5 + v;
                snprintf(k[i].symbol, sizeof(k[i].symbol), "swar%s_mv%u_%s", q3 ? "3" : "",
                         count + 1, variants[v]);
                snprintf(k[i].argument_spec, sizeof(k[i].argument_spec), "ppppppuuup");
                snprintf(k[i].interface_name, sizeof(k[i].interface_name),
                         "linear.%s/q%us/i8.garlic", count ? "rows" : "decode", q3 ? 3 : 4);
            }
    for (unsigned i = 0; i < BQ_KERNEL_COUNT; ++i) {
        const bq_kernel_fact *fact = NULL;
        for (size_t j = 0; j < sizeof(bq_kernel_facts) / sizeof(bq_kernel_facts[0]); ++j)
            if (!strcmp(bq_kernel_facts[j].symbol, k[i].symbol)) {
                fact = &bq_kernel_facts[j];
                break;
            }
        if (!fact && i >= SWAR_BASE + 20 && ((i - SWAR_BASE - 20) % 5) == 2)
            continue; /* Canonical bundle deliberately omits optional q3 w16. */
        if (!fact || strcmp(fact->spec, k[i].argument_spec))
            return 0;
        snprintf(k[i].interface_name, sizeof(k[i].interface_name), "%s", fact->interface_name);
        memcpy(k[i].bundle_sha256, BQ_CONTROL_BUNDLE_SHA256, 65);
        k[i].entry_offset = fact->entry;
        k[i].device = (bnr_kernel){.rsrc1 = fact->rsrc1,
                                   .rsrc2 = fact->rsrc2,
                                   .user_sgprs = fact->user_sgprs,
                                   .kernarg_sgpr = fact->kernarg_sgpr,
                                   .kernarg_size = fact->kernarg_bytes,
                                   .lds_bytes = fact->lds_bytes,
                                   .scratch_bytes = fact->scratch_bytes,
                                   .local = {fact->local[0], fact->local[1], fact->local[2]}};
    }
    return BQ_KERNEL_COUNT;
}
int bq_bind_control(bq_control *c, const bq_descriptor *d, const bne_kernel *k, size_t count,
                    bne_sink sink, bnr_error *e) {
    if (!c || !d || !k || !sink.emit)
        return failure(e, 20, "missing control graph input or sink");
    bne_kernel wanted[BQ_KERNEL_COUNT];
    if (bq_kernel_templates(wanted, BQ_KERNEL_COUNT) != BQ_KERNEL_COUNT)
        return failure(e, 20, "compiled control recipe differs from generated package manifest");
    memset(c, 0, sizeof(*c));
    c->descriptor = d;
    c->sink = sink;
    c->forced_swar_variant = -1;
    c->partial_rows = 12416;
    c->prefill_rows = 32;
    c->staging_rows = 64;
    c->turboquant = true;
    for (unsigned i = 0; i < BQ_KERNEL_COUNT; ++i) {
        if (!wanted[i].bundle_sha256[0])
            continue;
        for (size_t j = 0; j < count; ++j)
            if (!strcmp(wanted[i].symbol, k[j].symbol)) {
                if (strcmp(wanted[i].argument_spec, k[j].argument_spec))
                    return failure(e, 10, "compiled control kernel schema mismatch");
                c->kernels[i] = &k[j];
                break;
            }
    }
    return 0;
}
int bq_control_validate(const bq_control *c, bnr_error *e) {
    if (!c || !c->descriptor || !c->sink.emit)
        return failure(e, 20, "control is unbound");
    const bq_descriptor *d = c->descriptor;
    if (d->layers != 32 || d->hidden != 4096 || d->intermediate != 12288 || d->query_heads != 16 ||
        d->kv_heads != 4 || d->head_dim != 256 || d->vocab != 248070 || d->tensor_count != 308 ||
        d->head_index != 306 || !d->cpu_embedding || !d->vocab_map)
        return failure(e, 30, "Garlic control graph rejects published-model conventions or shapes");
    if ((d->context_cap != 8192 && d->context_cap != 16384) ||
        (!c->turboquant && d->context_cap > 8192))
        return failure(e, 30, "control cache codec does not support this context cap");
    if (c->turboquant &&
        ((d->context_cap == 16384 && !c->tq_split) || (d->context_cap == 8192 && c->tq_split)))
        return failure(e, 10, "control TQ split differs from the configured context cap");
    if (c->forced_swar_variant < -1 || c->forced_swar_variant > 4 || !c->prefill_rows ||
        c->prefill_rows > 32 || !c->staging_rows || c->staging_rows > 64 || c->tuning_count > 24)
        return failure(e, 10, "control tuning or staging policy outside donor contract");
    if (c->forced_swar_variant == 2)
        return failure(e, 30,
                       "canonical control bundle has no q3 w16 kernels; use per-shape q4 tuning");
    if (c->tuning_count && !c->tuning)
        return failure(e, 10, "missing SWAR tuning table");
    for (unsigned i = 0; i < BQ_WORKSPACE_COUNT; ++i)
        if (!c->workspace[i].buffer)
            return failure(e, 10, "control workspace buffer is unbound");
    for (uint32_t i = 0; i < d->layers; ++i)
        if (!c->key_cache[i].buffer || !c->value_cache[i].buffer)
            return failure(e, 10, "control state buffer is unbound");
    for (uint32_t i = 1; i < d->tensor_count - 1; ++i)
        if (!c->tensors[i].buffer)
            return failure(e, 10, "control tensor buffer is unbound");
    for (size_t i = 0; i < c->tuning_count; ++i)
        for (unsigned n = 0; n < 4; ++n)
            if (c->tuning[i].variant[n] > 4)
                return failure(e, 10, "invalid SWAR variant");
            else if (c->tuning[i].format == 8 && c->tuning[i].variant[n] == 2)
                return failure(e, 30, "canonical control bundle has no q3 w16 kernel provider");
    return 0;
}
#define W(i) (c->tensors[(i)])
#define B(i) (c->workspace[(i)])
#define P(x) bne_ptr((x))
#define N(x) bne_nullable_ptr((x))
#define U(x) bne_u32((uint32_t)(x))
#define Q(x) bne_u64((uint64_t)(x))
#define F(x) bne_f32((float)(x))
#define CALL(k, g, t, ...)                                                                         \
    do {                                                                                           \
        if (!c->kernels[(k)])                                                                      \
            return failure(e, 30, "required control kernel is absent");                            \
        const bne_arg values[] = {__VA_ARGS__};                                                    \
        int cr = bne_call_emit_range(c->sink, c->kernels[(k)], c->emitting_layer,                  \
                                     c->emitting_position, c->emitting_count, (g), (t), values,    \
                                     sizeof(values) / sizeof(values[0]), e);                       \
        if (cr)                                                                                    \
            return cr;                                                                             \
    } while (0)
static int variant(const bq_control *c, const bq_tensor *t, uint32_t n) {
    if (c->forced_swar_variant >= 0)
        return c->forced_swar_variant;
    for (size_t i = 0; i < c->tuning_count; ++i)
        if (c->tuning[i].rows == t->rows && c->tuning[i].columns == t->columns &&
            c->tuning[i].format == t->format)
            return c->tuning[i].variant[n - 1];
    return t->rows >= 16384 ? 0 : 1;
}
int bq_emit_product(bq_control *c, const bq_tensor *t, bne_ref weights, bne_ref input,
                    bne_ref output, uint32_t count, uint32_t acc, bne_ref gate, bnr_error *e) {
    if (!c || !t || !weights.buffer || !input.buffer || !output.buffer || !count || count > 32 ||
        !t->rows || !t->columns || (t->columns & 31) || acc > 1)
        return failure(e, 10, "invalid shared control product bounds");
    if (gate.buffer && t->format != 6 && t->format != 8)
        return failure(e, 30, "gated control product requires the native SWAR format");
    bne_ref scales = bne_ref_add(weights, t->scales);
    if (t->format == 6 || t->format == 8) {
        uint32_t nb = t->columns / 32;
        CALL(QUANT, (count * nb + 255) / 256, 256, P(input), P(B(BQ_X8)), P(B(BQ_DX8)),
             P(B(BQ_INIT8)), U(count * nb), N(gate));
        static const uint32_t waves[] = {4, 8, 16, 8, 8}, parts[] = {1, 1, 1, 2, 4};
        uint32_t original_position = c->emitting_position, original_count = c->emitting_count;
        for (uint32_t start = 0; start < count; start += 4) {
            uint32_t n = count - start < 4 ? count - start : 4;
            int v = variant(c, t, n);
            uint32_t split = parts[v];
            c->emitting_position = original_position + start;
            c->emitting_count = n;
            if (split > 1 && t->rows > c->partial_rows) {
                split = 1;
                v = 1;
            }
            bne_ref y = bne_ref_add(output, (uint64_t)start * t->rows * 4);
            unsigned role = SWAR_BASE + (t->format == 8 ? 20 : 0) + (n - 1) * 5 + (unsigned)v;
            CALL(role, t->rows / 128 * split, 64 * waves[v], P(weights), P(scales),
                 P(bne_ref_add(B(BQ_X8), (uint64_t)start * t->columns * 4)),
                 P(bne_ref_add(B(BQ_DX8), (uint64_t)start * nb * 4)),
                 P(bne_ref_add(B(BQ_INIT8), (uint64_t)start * nb * 4)), P(split > 1 ? B(BQ_YP) : y),
                 U(t->columns), U(t->rows), U(acc), N(gate));
            if (split > 1)
                CALL(SUMSPLIT, (n * t->rows + 255) / 256, 256, P(B(BQ_YP)), P(y), U(n * t->rows),
                     U(split), U(acc), N(gate));
        }
        c->emitting_position = original_position;
        c->emitting_count = original_count;
        return 0;
    }
    if (count > 1 || acc) {
        CALL(t->format == 5 ? MM3R : MM4R, t->rows / 64 * ((count + 15) / 16), 256, P(weights),
             P(scales), P(input), P(output), U(t->columns), U(t->rows), U(count), U(acc));
        return 0;
    }
    if (t->format == 3 || t->format == 5) {
        uint32_t waves = t->rows < 4096 || t->columns < 4096 ? 8 : 4;
        unsigned role = t->format == 5 ? (waves == 8 ? MV38 : MV3) : (waves == 8 ? MVI8 : MVI);
        CALL(BSUM, (t->columns / 32 + 255) / 256, 256, P(input), P(B(BQ_BSUM)), U(t->columns));
        CALL(role, t->rows / 64, 64 * waves, P(weights), P(scales), P(input), P(B(BQ_BSUM)),
             P(output), U(t->columns));
        return 0;
    }
    CALL(MV, t->rows / 4, 64, P(weights), P(scales), P(input), P(output), U(t->columns));
    return 0;
}
static int product(bq_control *c, uint32_t tensor, bne_ref input, bne_ref output, uint32_t count,
                   uint32_t acc, bnr_error *e) {
    return bq_emit_product(c, &c->descriptor->tensors[tensor], W(tensor), input, output, count, acc,
                           (bne_ref){0, 0}, e);
}
static int finish_sample(bq_control *c, bne_ref x, float inv, uint32_t seed, bnr_error *e) {
    const bq_descriptor *d = c->descriptor;
    c->emitting_layer = -1;
    c->emitting_count = 1;
    CALL(RMS, 1, 256, P(x), P(W(1)), P(B(BQ_XN)), U(d->hidden), F(d->epsilon));
    int rc = product(c, d->head_index, B(BQ_XN), B(BQ_LOGITS), 1, 0, e);
    if (rc)
        return rc;
    double min_gap = inv > 0 ? 2.9957 / inv : 0;
    CALL(SAMPLE, 1, 256, P(B(BQ_LOGITS)), U(d->vocab), F(inv), U(seed), P(B(BQ_LAST)),
         P(B(BQ_HISTORY)), U(0), F(min_gap));
    return 0;
}
int bq_emit_step(bq_control *c, uint32_t pos, uint32_t forced, uint32_t slot, bool sample,
                 float inv, uint32_t seed, bnr_error *e) {
    int rc = bq_control_validate(c, e);
    if (rc)
        return rc;
    const bq_descriptor *d = c->descriptor;
    if (pos >= d->context_cap || slot >= c->staging_rows || !isfinite(inv) || inv < 0)
        return failure(e, 10, "decode position, staging slot or sampler invalid");
    c->emitting_layer = -1;
    c->emitting_position = pos;
    c->emitting_count = 1;
    if (d->cpu_embedding) {
        CALL(COPY, d->hidden / 256, 256,
             P(bne_ref_add(B(BQ_STAGING), (uint64_t)slot * d->hidden * 4)), P(B(BQ_X)),
             U(d->hidden));
    } else {
        CALL(EMBED, 1, 256, P(W(0)), P(bne_ref_add(W(0), d->tensors[0].scales)), P(B(BQ_LAST)),
             U(forced), P(B(BQ_X)), U(d->hidden));
    }
    for (uint32_t layer = 0; layer < d->layers; ++layer) {
        c->emitting_layer = (int32_t)layer;
        uint32_t base = d->layer_base[layer];
        bool full = (d->attention_mask >> layer & 1) != 0;
        uint32_t mlp = base + (full ? 6 : 8);
        bne_ref kc = c->key_cache[layer], vc = c->value_cache[layer];
        CALL(RMS, 1, 256, P(B(BQ_X)), P(W(base)), P(B(BQ_XN)), U(d->hidden), F(d->epsilon));
        if (!full) {
            rc = product(c, base + 2, B(BQ_XN), B(BQ_LIN), 1, 0, e);
            if (rc)
                return rc;
            uint32_t conv = 2 * d->key_heads * d->key_dim + d->value_heads * d->value_dim;
            CALL(CONV, (conv + 255) / 256, 256, P(B(BQ_LIN)), P(W(base + 3)), P(kc), U(conv));
            CALL(DELTA, d->value_heads, 256, P(B(BQ_LIN)), P(W(base + 4)), P(W(base + 5)), P(vc),
                 P(W(base + 6)), P(B(BQ_ATTN)), U(d->key_heads), U(d->value_heads), F(d->epsilon));
            rc = product(c, base + 7, B(BQ_ATTN), B(BQ_O), 1, 0, e);
            if (rc)
                return rc;
        } else {
            rc = product(c, base + 4, B(BQ_XN), B(BQ_QKV), 1, 0, e);
            if (rc)
                return rc;
            uint32_t blocks = pos / 64 + 1;
            double scale = 1.0 / sqrt((double)d->head_dim);
            if (c->turboquant) {
                CALL(QKTQ, d->query_heads + 2 * d->kv_heads, 64, P(B(BQ_QKV)), P(W(base + 2)),
                     P(W(base + 3)), P(B(BQ_ROPE)), P(kc), P(vc), P(B(BQ_TQ_TABLE)), U(pos),
                     U(d->query_heads), U(d->kv_heads), F(d->epsilon), Q(c->tq_split));
                CALL(ATTNTQ, blocks * d->kv_heads, 256, P(B(BQ_QKV)), P(kc), P(vc),
                     P(B(BQ_ATTN_PART)), P(B(BQ_TQ_TABLE)), U(pos), U(d->query_heads),
                     U(d->kv_heads), F(scale), Q(c->tq_split));
                CALL(COMBTQ, d->query_heads, 256, P(B(BQ_ATTN_PART)), P(B(BQ_ATTN)),
                     P(B(BQ_TQ_TABLE)), U(d->query_heads), U(blocks));
            } else {
                CALL(QK, d->query_heads + 2 * d->kv_heads, 64, P(B(BQ_QKV)), P(W(base + 2)),
                     P(W(base + 3)), P(B(BQ_ROPE)), P(kc), P(vc), U(pos), U(d->query_heads),
                     U(d->kv_heads), F(d->epsilon), Q(c->kv_split));
                CALL(ATTN, blocks * d->kv_heads, 256, P(B(BQ_QKV)), P(kc), P(vc),
                     P(B(BQ_ATTN_PART)), P(B(BQ_ATTN)), U(pos), U(d->query_heads), U(d->kv_heads),
                     F(scale), Q(c->kv_split));
                if (blocks > 1)
                    CALL(COMB, d->query_heads, d->head_dim, P(B(BQ_ATTN_PART)), P(B(BQ_ATTN)),
                         U(d->query_heads), U(blocks));
            }
            uint32_t n = d->query_heads * d->head_dim;
            bne_ref gate = bne_ref_add(B(BQ_QKV), (uint64_t)(d->query_heads + 2 * d->kv_heads) *
                                                      d->head_dim * 4);
            CALL(SIG, (n + 255) / 256, 256, P(B(BQ_ATTN)), P(gate), U(n));
            rc = product(c, base + 5, B(BQ_ATTN), B(BQ_O), 1, 0, e);
            if (rc)
                return rc;
        }
        CALL(ADD, d->hidden / 256, 256, P(B(BQ_X)), P(B(BQ_O)), U(d->hidden));
        CALL(RMS, 1, 256, P(B(BQ_X)), P(W(base + 1)), P(B(BQ_XN)), U(d->hidden), F(d->epsilon));
        rc = product(c, mlp, B(BQ_XN), B(BQ_GU), 1, 0, e);
        if (rc)
            return rc;
        CALL(SILU, (d->intermediate + 255) / 256, 256, P(B(BQ_GU)), P(B(BQ_HMLP)),
             U(d->intermediate));
        rc = product(c, mlp + 1, B(BQ_HMLP), B(BQ_DOWN), 1, 0, e);
        if (rc)
            return rc;
        CALL(ADD, d->hidden / 256, 256, P(B(BQ_X)), P(B(BQ_DOWN)), U(d->hidden));
    }
    return sample ? finish_sample(c, B(BQ_X), inv, seed, e) : 0;
}
int bq_emit_prefill(bq_control *c, bne_ref stage, const uint32_t *tokens, uint32_t n, uint32_t pos0,
                    bool sample, float inv, uint32_t seed, bnr_error *e) {
    int rc = bq_control_validate(c, e);
    if (rc)
        return rc;
    const bq_descriptor *d = c->descriptor;
    uint32_t h = d->hidden;
    if (!n || n > c->prefill_rows || pos0 >= d->context_cap || n > d->context_cap - pos0 ||
        !isfinite(inv) || inv < 0 || !tokens || !stage.buffer)
        return failure(e, 10, "prefill bounds or stage invalid");
    c->emitting_layer = -1;
    c->emitting_position = pos0;
    c->emitting_count = n;
    CALL(COPY, n * h / 256, 256, P(stage), P(B(BQ_PF_X)), U(n * h));
    for (uint32_t layer = 0; layer < d->layers; ++layer) {
        c->emitting_layer = (int32_t)layer;
        c->emitting_position = pos0;
        uint32_t base = d->layer_base[layer];
        bool full = (d->attention_mask >> layer & 1) != 0;
        uint32_t mlp = base + (full ? 6 : 8);
        bne_ref kc = c->key_cache[layer], vc = c->value_cache[layer];
        CALL(RMSR, n, 256, P(B(BQ_PF_X)), P(W(base)), P(B(BQ_PF_XN)), U(h), F(d->epsilon));
        if (!full) {
            uint32_t ld = d->tensors[base + 2].rows,
                     conv = 2 * d->key_heads * d->key_dim + d->value_heads * d->value_dim;
            rc = product(c, base + 2, B(BQ_PF_XN), B(BQ_PF_A), n, 0, e);
            if (rc)
                return rc;
            CALL(CONVR, (conv + 255) / 256, 256, P(B(BQ_PF_A)), P(W(base + 3)), P(kc), U(conv),
                 U(ld), U(n));
            CALL(DELTAR, d->value_heads, 256, P(B(BQ_PF_A)), P(W(base + 4)), P(W(base + 5)), P(vc),
                 P(W(base + 6)), P(B(BQ_PF_H)), U(d->key_heads), U(d->value_heads), F(d->epsilon),
                 U(ld), U(n));
            rc = product(c, base + 7, B(BQ_PF_H), B(BQ_PF_X), n, 1, e);
            if (rc)
                return rc;
        } else {
            uint32_t ld = d->tensors[base + 4].rows, nq = d->query_heads * d->head_dim,
                     g = d->query_heads + 2 * d->kv_heads;
            double scale = 1.0 / sqrt((double)d->head_dim);
            rc = product(c, base + 4, B(BQ_PF_XN), B(BQ_PF_A), n, 0, e);
            if (rc)
                return rc;
            for (uint32_t r = 0; r < n; ++r) {
                c->emitting_position = pos0 + r;
                c->emitting_count = 1;
                bne_ref q = bne_ref_add(B(BQ_PF_A), (uint64_t)r * ld * 4);
                if (c->turboquant) {
                    CALL(QKTQ, g, 64, P(q), P(W(base + 2)), P(W(base + 3)), P(B(BQ_ROPE)), P(kc),
                         P(vc), P(B(BQ_TQ_TABLE)), U(pos0 + r), U(d->query_heads), U(d->kv_heads),
                         F(d->epsilon), Q(c->tq_split));
                } else {
                    CALL(QK, g, 64, P(q), P(W(base + 2)), P(W(base + 3)), P(B(BQ_ROPE)), P(kc),
                         P(vc), U(pos0 + r), U(d->query_heads), U(d->kv_heads), F(d->epsilon),
                         Q(c->kv_split));
                }
            }
            for (uint32_t r = 0; r < n; ++r) {
                uint32_t pos = pos0 + r, blocks = pos / 64 + 1;
                c->emitting_position = pos;
                c->emitting_count = 1;
                bne_ref q = bne_ref_add(B(BQ_PF_A), (uint64_t)r * ld * 4),
                        out = bne_ref_add(B(BQ_PF_H), (uint64_t)r * nq * 4);
                if (c->turboquant) {
                    CALL(ATTNTQ, blocks * d->kv_heads, 256, P(q), P(kc), P(vc), P(B(BQ_ATTN_PART)),
                         P(B(BQ_TQ_TABLE)), U(pos), U(d->query_heads), U(d->kv_heads), F(scale),
                         Q(c->tq_split));
                    CALL(COMBTQ, d->query_heads, 256, P(B(BQ_ATTN_PART)), P(out), P(B(BQ_TQ_TABLE)),
                         U(d->query_heads), U(blocks));
                } else {
                    CALL(ATTN, blocks * d->kv_heads, 256, P(q), P(kc), P(vc), P(B(BQ_ATTN_PART)),
                         P(out), U(pos), U(d->query_heads), U(d->kv_heads), F(scale),
                         Q(c->kv_split));
                    if (blocks > 1)
                        CALL(COMB, d->query_heads, d->head_dim, P(B(BQ_ATTN_PART)), P(out),
                             U(d->query_heads), U(blocks));
                }
            }
            c->emitting_position = pos0;
            c->emitting_count = n;
            bne_ref gate = bne_ref_add(B(BQ_PF_A), (uint64_t)(d->query_heads + 2 * d->kv_heads) *
                                                       d->head_dim * 4);
            CALL(SIGR, (n * nq + 255) / 256, 256, P(B(BQ_PF_H)), P(gate), U(nq), U(ld), U(n));
            rc = product(c, base + 5, B(BQ_PF_H), B(BQ_PF_X), n, 1, e);
            if (rc)
                return rc;
        }
        CALL(RMSR, n, 256, P(B(BQ_PF_X)), P(W(base + 1)), P(B(BQ_PF_XN)), U(h), F(d->epsilon));
        rc = product(c, mlp, B(BQ_PF_XN), B(BQ_PF_A), n, 0, e);
        if (rc)
            return rc;
        CALL(SILUR, (n * d->intermediate + 255) / 256, 256, P(B(BQ_PF_A)), P(B(BQ_PF_H)),
             U(d->intermediate), U(n));
        rc = product(c, mlp + 1, B(BQ_PF_H), B(BQ_PF_X), n, 1, e);
        if (rc)
            return rc;
    }
    c->emitting_position = pos0 + n - 1;
    return sample
               ? finish_sample(c, bne_ref_add(B(BQ_PF_X), (uint64_t)(n - 1) * h * 4), inv, seed, e)
               : 0;
}
uint64_t bq_recurrent_state_bytes(const bq_control *c, bool carry) {
    if (!c || !c->descriptor)
        return 0;
    const bq_descriptor *d = c->descriptor;
    uint64_t conv =
        (2ull * d->key_heads * d->key_dim + (uint64_t)d->value_heads * d->value_dim) * 12;
    uint64_t state = (uint64_t)d->value_heads * d->key_dim * d->value_dim * 4, n = 0;
    for (uint32_t i = 0; i < d->layers; ++i)
        if (!(d->attention_mask >> i & 1))
            n += ((conv + 255) & ~UINT64_C(255)) + ((state + 255) & ~UINT64_C(255));
    return n + (carry ? (uint64_t)d->hidden * 4 : 0);
}
int bq_emit_state_copy(bq_control *c, bne_ref snapshot, bool save, bne_ref carry, bnr_error *e) {
    int rc = bq_control_validate(c, e);
    if (rc)
        return rc;
    if (!snapshot.buffer)
        return failure(e, 10, "snapshot storage is unbound");
    const bq_descriptor *d = c->descriptor;
    uint64_t conv =
        (2ull * d->key_heads * d->key_dim + (uint64_t)d->value_heads * d->value_dim) * 12;
    uint64_t state = (uint64_t)d->value_heads * d->key_dim * d->value_dim * 4;
    bne_ref p = snapshot;
    c->emitting_position = 0;
    c->emitting_count = 0;
    for (uint32_t i = 0; i < d->layers; ++i) {
        if (d->attention_mask >> i & 1)
            continue;
        c->emitting_layer = (int32_t)i;
        bne_ref from = save ? c->key_cache[i] : p, to = save ? p : c->key_cache[i];
        uint32_t n = (uint32_t)(conv / 4);
        CALL(COPY, (n + 255) / 256, 256, P(from), P(to), U(n));
        p = bne_ref_add(p, (conv + 255) & ~UINT64_C(255));
        from = save ? c->value_cache[i] : p;
        to = save ? p : c->value_cache[i];
        n = (uint32_t)(state / 4);
        CALL(COPY, (n + 255) / 256, 256, P(from), P(to), U(n));
        p = bne_ref_add(p, (state + 255) & ~UINT64_C(255));
    }
    if (carry.buffer) {
        c->emitting_layer = -1;
        CALL(COPY, d->hidden / 256, 256, P(save ? carry : p), P(save ? p : carry), U(d->hidden));
    }
    return 0;
}
int bq_emit_mtp_unsupported(bnr_error *e) {
    return failure(e, 30,
                   "MTP replay/commit schedule has not reached trace parity; it remains disabled");
}
