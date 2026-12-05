/* SPDX-License-Identifier: GPL-3.0-only
 * Typed scheduling re-expressed from Garlic 0dbdb782c57c2e686d8e2320cbd1dc78231a48ee,
 * chat/engine_spec.inc. No loader, Orbis API, allocator or GPU submission here.
 */
#include "spec.h"
#include <math.h>
#include <stdio.h>
#include <string.h>

enum role { EMB, DRAFT, ACCEPT, CONVV, COMMIT, DELTAV, COPYG, RMSG };
static const char *names[BQ_SPEC_KERNEL_COUNT] = {
    "embed_q4row", "draft_sample", "spec_accept", "conv_silu_rows_v",
    "conv_commit", "delta_rows_v", "copy_f32_g",  "rmsnorm_g"};
static int failure(bnr_error *e, int status, const char *message) {
    if (e) {
        memset(e, 0, sizeof(*e));
        e->status = status;
        snprintf(e->message, sizeof(e->message), "%s", message);
    }
    return status;
}
size_t bq_spec_kernel_templates(bne_kernel *kernels, size_t capacity) {
    if (!kernels || capacity < BQ_SPEC_KERNEL_COUNT)
        return BQ_SPEC_KERNEL_COUNT;
    for (unsigned i = 0; i < BQ_SPEC_KERNEL_COUNT; ++i)
        if (!bq_control_kernel_template(names[i], &kernels[i]))
            return 0;
    return BQ_SPEC_KERNEL_COUNT;
}
int bq_spec_bind(bq_spec *s, bq_control *c, const bq_spec_descriptor *d, const bne_kernel *kernels,
                 size_t count, bnr_error *e) {
    if (!s || !c || !d || !kernels)
        return failure(e, 20, "MTP binding inputs missing");
    bne_kernel wanted[BQ_SPEC_KERNEL_COUNT];
    if (bq_spec_kernel_templates(wanted, BQ_SPEC_KERNEL_COUNT) != BQ_SPEC_KERNEL_COUNT)
        return failure(e, 20, "MTP kernels absent from pinned manifest");
    memset(s, 0, sizeof(*s));
    s->control = c;
    s->descriptor = d;
    s->kmax = 2;
    s->theta = 0.5f;
    for (unsigned i = 0; i < BQ_SPEC_KERNEL_COUNT; ++i) {
        for (size_t j = 0; j < count; ++j)
            if (!strcmp(kernels[j].symbol, wanted[i].symbol)) {
                if (strcmp(kernels[j].argument_spec, wanted[i].argument_spec))
                    return failure(e, 10, "MTP kernel schema differs from pinned manifest");
                s->kernels[i] = &kernels[j];
                break;
            }
        if (!s->kernels[i])
            return failure(e, 30, "MTP kernel provider absent");
    }
    return 0;
}
int bq_spec_validate(const bq_spec *s, bnr_error *e) {
    if (!s || !s->descriptor || !s->control)
        return failure(e, 20, "MTP is unbound");
    int rc = bq_control_validate(s->control, e);
    if (rc)
        return rc;
    const bq_descriptor *d = s->control->descriptor;
    if (!s->control->turboquant || s->control->prefill_rows < 4 || !s->descriptor->draft_rows ||
        s->descriptor->draft_rows > d->vocab || (s->descriptor->draft_rows & 127) ||
        s->kmax > BQ_SPEC_KMAX || !isfinite(s->theta) || s->theta < 0 || s->theta > 2 ||
        s->pbase >= d->context_cap || !s->table.buffer || !s->key_cache.buffer ||
        !s->value_cache.buffer ||
        s->tq_split != (uint64_t)2 * d->kv_heads * 8192 * (d->head_dim / 2 + 4))
        return failure(e, 10, "MTP shape, cache, draft policy or binding invalid");
    static const uint32_t rows[BQ_SPEC_TENSOR_COUNT] = {0, 0,     4096, 0,     0,    0,
                                                        0, 10240, 4096, 24576, 4096, 0};
    static const uint32_t columns[BQ_SPEC_TENSOR_COUNT] = {4096, 4096, 8192, 4096, 4096,  256,
                                                           256,  4096, 4096, 4096, 12288, 4096};
    if (s->descriptor->table_bytes !=
        (uint64_t)s->descriptor->draft_rows * (d->hidden / 2 + d->hidden / 16))
        return failure(e, 10, "MTP draft table extent differs from q4row layout");
    for (unsigned i = 0; i < BQ_SPEC_TENSOR_COUNT; ++i) {
        const bq_tensor *t = &s->descriptor->tensors[i];
        uint64_t scales = rows[i] ? (uint64_t)rows[i] * columns[i] / 2 : 0;
        uint64_t bytes =
            rows[i] ? scales + (uint64_t)rows[i] * columns[i] / 16 : (uint64_t)columns[i] * 4;
        if (!s->tensors[i].buffer || t->rows != rows[i] || t->columns != columns[i] ||
            t->format != (rows[i] ? 6u : 0u) || t->scales != scales || t->bytes != bytes ||
            t->offset > s->descriptor->weight_bytes ||
            bytes > s->descriptor->weight_bytes - t->offset)
            return failure(e, 10, "MTP tensor shape, extent or binding invalid");
    }
    for (unsigned i = 0; i < BQS_WORKSPACE_COUNT; ++i)
        if (!s->workspace[i].buffer)
            return failure(e, 10, "MTP workspace unbound");
    for (unsigned i = 0; i < BQ_SPEC_KERNEL_COUNT; ++i)
        if (!s->kernels[i] || strcmp(s->kernels[i]->symbol, names[i]))
            return failure(e, 30, "MTP kernel is absent or mismatched");
    return 0;
}
#define W(i) (c->tensors[(i)])
#define B(i) (c->workspace[(i)])
#define S(i) (s->workspace[(i)])
#define SW(i) (s->tensors[(i)])
#define R(x, n) bne_ref_add((x), (uint64_t)(n))
#define P(x) bne_ptr((x))
#define N(x) bne_nullable_ptr((x))
#define U(x) bne_u32((uint32_t)(x))
#define F(x) bne_f32((float)(x))
#define Q(x) bne_u64((uint64_t)(x))
#define ZERO ((bne_ref){0, 0})
#define CALL(name, g, t, ...)                                                                      \
    do {                                                                                           \
        const bne_arg values[] = {__VA_ARGS__};                                                    \
        int result =                                                                               \
            bq_emit_named(c, (name), (g), (t), values, sizeof(values) / sizeof(values[0]), e);     \
        if (result)                                                                                \
            return result;                                                                         \
    } while (0)
#define SPEC(k, g, t, ...)                                                                         \
    do {                                                                                           \
        const bne_arg values[] = {__VA_ARGS__};                                                    \
        int result = bne_call_emit_range(c->sink, s->kernels[(k)], c->emitting_layer,              \
                                         c->emitting_position, c->emitting_count, (g), (t),        \
                                         values, sizeof(values) / sizeof(values[0]), e);           \
        if (result)                                                                                \
            return result;                                                                         \
    } while (0)
static int product(bq_spec *s, const bq_tensor *tensor, bne_ref weights, bne_ref input,
                   bne_ref output, uint32_t count, uint32_t accumulate, bne_ref gate,
                   bnr_error *e) {
    return bq_emit_product(s->control, tensor, weights, input, output, count, accumulate, gate, e);
}
static int main_product(bq_spec *s, uint32_t tensor, bne_ref input, bne_ref output, uint32_t count,
                        uint32_t accumulate, bnr_error *e) {
    return product(s, &s->control->descriptor->tensors[tensor], s->control->tensors[tensor], input,
                   output, count, accumulate, ZERO, e);
}
static int head_product(bq_spec *s, unsigned tensor, bne_ref input, bne_ref output, uint32_t count,
                        uint32_t accumulate, bne_ref gate, bnr_error *e) {
    return product(s, &s->descriptor->tensors[tensor], s->tensors[tensor], input, output, count,
                   accumulate, gate, e);
}
/* Exactly the donor's full-attention head over c pairs. */
static int mtp_rows(bq_spec *s, bne_ref embeddings, bne_ref hidden, uint32_t count, uint32_t first,
                    bne_ref gate, bnr_error *e) {
    bq_control *c = s->control;
    const bq_descriptor *d = c->descriptor;
    uint32_t h = d->hidden, nq = d->query_heads * d->head_dim,
             ld = s->descriptor->tensors[BQS_QKV].rows, g = d->query_heads + 2 * d->kv_heads;
    float scale = (float)(1.0 / sqrt((double)d->head_dim));
    SPEC(RMSG, count, 256, P(embeddings), P(SW(BQS_PRE_E)), P(S(BQS_X_CAT)), U(h), F(d->epsilon),
         U(h), U(2 * h), N(gate));
    SPEC(RMSG, count, 256, P(hidden), P(SW(BQS_PRE_H)), P(R(S(BQS_X_CAT), h * 4)), U(h),
         F(d->epsilon), U(h), U(2 * h), N(gate));
    int rc = head_product(s, BQS_FC, S(BQS_X_CAT), S(BQS_X), count, 0, gate, e);
    if (rc)
        return rc;
    SPEC(RMSG, count, 256, P(S(BQS_X)), P(SW(BQS_ATTN_NORM)), P(S(BQS_XN)), U(h), F(d->epsilon),
         U(h), U(h), N(gate));
    rc = head_product(s, BQS_QKV, S(BQS_XN), B(BQ_PF_A), count, 0, gate, e);
    if (rc)
        return rc;
    for (uint32_t r = 0; r < count; ++r) {
        bne_ref q = R(B(BQ_PF_A), (uint64_t)r * ld * 4);
        CALL("qk_rope_cache_tq", g, 64, P(q), P(SW(BQS_Q_NORM)), P(SW(BQS_K_NORM)), P(B(BQ_ROPE)),
             P(s->key_cache), P(s->value_cache), P(B(BQ_TQ_TABLE)), U(first + r), U(d->query_heads),
             U(d->kv_heads), F(d->epsilon), Q(s->tq_split));
    }
    for (uint32_t r = 0; r < count; ++r) {
        bne_ref q = R(B(BQ_PF_A), (uint64_t)r * ld * 4), out = R(S(BQS_ATTN), (uint64_t)r * nq * 4);
        uint32_t pos = first + r, blocks = pos / 64 + 1;
        CALL("attn_part_tq", blocks * d->kv_heads, 256, P(q), P(s->key_cache), P(s->value_cache),
             P(B(BQ_ATTN_PART)), P(B(BQ_TQ_TABLE)), U(pos), U(d->query_heads), U(d->kv_heads),
             F(scale), Q(s->tq_split));
        CALL("attn_combine_tq", d->query_heads, 256, P(B(BQ_ATTN_PART)), P(out), P(B(BQ_TQ_TABLE)),
             U(d->query_heads), U(blocks));
    }
    bne_ref gates = R(B(BQ_PF_A), (uint64_t)(d->query_heads + 2 * d->kv_heads) * d->head_dim * 4);
    CALL("mul_sigmoid_rows", (count * nq + 255) / 256, 256, P(S(BQS_ATTN)), P(gates), U(nq), U(ld),
         U(count));
    rc = head_product(s, BQS_O_WEIGHT, S(BQS_ATTN), S(BQS_X), count, 1, gate, e);
    if (rc)
        return rc;
    SPEC(RMSG, count, 256, P(S(BQS_X)), P(SW(BQS_MLP_NORM)), P(S(BQS_XN)), U(h), F(d->epsilon),
         U(h), U(h), N(gate));
    rc = head_product(s, BQS_GU_WEIGHT, S(BQS_XN), B(BQ_PF_A), count, 0, gate, e);
    if (rc)
        return rc;
    CALL("silu_mul_rows", (count * d->intermediate + 255) / 256, 256, P(B(BQ_PF_A)), P(B(BQ_PF_H)),
         U(d->intermediate), U(count));
    rc = head_product(s, BQS_DOWN_WEIGHT, B(BQ_PF_H), S(BQS_X), count, 1, gate, e);
    if (rc)
        return rc;
    SPEC(RMSG, count, 256, P(S(BQS_X)), P(SW(BQS_NORM)), P(S(BQS_OUTPUT)), U(h), F(d->epsilon),
         U(h), U(h), N(gate));
    return 0;
}
static int draft_logits(bq_spec *s, bne_ref hidden, uint32_t k, float inv, uint32_t seed,
                        bnr_error *e) {
    bq_control *c = s->control;
    const bq_descriptor *d = c->descriptor;
    bq_tensor tensor = d->tensors[d->head_index];
    tensor.rows = s->descriptor->draft_rows;
    bne_ref q = R(S(BQS_DRAFT_LOGITS), (uint64_t)k * tensor.rows * 4);
    int rc = product(s, &tensor, W(d->head_index), hidden, q, 1, 0, S(BQS_STATE), e);
    if (rc)
        return rc;
    float min_gap = inv > 0 ? (float)(2.9957 / inv) : 0;
    SPEC(DRAFT, 1, 256, P(q), U(tensor.rows), F(inv), U(seed), U(k), F(min_gap), F(s->theta),
         P(S(BQS_STATE)));
    return 0;
}
int bq_spec_emit_prefill(bq_spec *s, bne_ref stage, uint32_t n, uint32_t pos, bnr_error *e) {
    int rc = bq_spec_validate(s, e);
    if (rc)
        return rc;
    bq_control *c = s->control;
    const bq_descriptor *d = c->descriptor;
    uint32_t h = d->hidden;
    if (!stage.buffer || !n || n > c->prefill_rows || pos < s->pbase || pos >= d->context_cap ||
        n > d->context_cap - pos)
        return failure(e, 10, "MTP prefill position or rows invalid");
    c->emitting_layer = -1;
    c->emitting_position = pos;
    c->emitting_count = n;
    CALL("rmsnorm_rows", n, 256, P(B(BQ_PF_X)), P(W(1)), P(R(S(BQS_HC), (uint64_t)h * 4)), U(h),
         F(d->epsilon));
    uint32_t relative = pos - s->pbase, first = relative == 0 ? 1 : 0, count = n - first;
    if (count) {
        CALL("copy_f32", count * h / 256, 256, P(R(stage, (uint64_t)first * h * 4)), P(S(BQS_E)),
             U(count * h));
        rc = mtp_rows(s, S(BQS_E), R(S(BQS_HC), (uint64_t)first * h * 4), count,
                      relative - 1 + first, ZERO, e);
        if (rc)
            return rc;
    }
    CALL("copy_f32", h / 256, 256, P(R(S(BQS_HC), (uint64_t)n * h * 4)), P(S(BQS_HC)), U(h));
    return 0;
}
int bq_spec_emit_draft(bq_spec *s, const uint32_t *rows, uint32_t n, uint32_t first,
                       bool stage_last, float inv, uint32_t seed, bnr_error *e) {
    int rc = bq_spec_validate(s, e);
    if (rc)
        return rc;
    bq_control *c = s->control;
    const bq_descriptor *d = c->descriptor;
    uint32_t h = d->hidden;
    if (!rows || !n || n > BQ_SPEC_KMAX + 1 || !isfinite(inv) || inv < 0 ||
        first >= d->context_cap || n > d->context_cap - first ||
        (s->kmax && s->kmax - 1 > d->context_cap - first - n))
        return failure(e, 10, "MTP draft position or count invalid");
    for (uint32_t r = 0; r < n; ++r)
        if (!(stage_last && r == n - 1) && rows[r] >= s->descriptor->draft_rows)
            return failure(e, 10, "MTP draft row is outside draft table");
    c->emitting_layer = -1;
    c->emitting_position = first;
    c->emitting_count = n;
    for (uint32_t r = 0; r < n; ++r) {
        bne_ref dst = R(S(BQS_E), (uint64_t)r * h * 4);
        if (r == n - 1 && stage_last) {
            CALL("copy_f32", h / 256, 256, P(B(BQ_STAGING)), P(dst), U(h));
        } else {
            SPEC(EMB, 1, 256, P(s->table), P(S(BQS_STATE)), U(0xffff), U(rows[r]), P(dst), U(h),
                 N(ZERO));
        }
    }
    rc = mtp_rows(s, S(BQS_E), S(BQS_HC), n, first, ZERO, e);
    if (rc)
        return rc;
    CALL("copy_f32", h / 256, 256, P(R(S(BQS_HC), (uint64_t)(n - 1) * h * 4)), P(S(BQS_HC)), U(h));
    if (s->kmax) {
        bne_ref hidden = R(S(BQS_OUTPUT), (uint64_t)(n - 1) * h * 4);
        rc = draft_logits(s, hidden, 0, inv, seed, e);
        if (rc)
            return rc;
        for (uint32_t k = 1; k < s->kmax; ++k) {
            SPEC(EMB, 1, 256, P(s->table), P(S(BQS_STATE)), U(BQS_ST_D + k - 1), U(0), P(S(BQS_E)),
                 U(h), P(S(BQS_STATE)));
            SPEC(COPYG, h / 256, 256, P(hidden), P(R(S(BQS_HC), (uint64_t)h * 4)), U(h),
                 P(S(BQS_STATE)));
            rc = mtp_rows(s, S(BQS_E), R(S(BQS_HC), (uint64_t)h * 4), 1, first + n - 1 + k,
                          S(BQS_STATE), e);
            if (rc)
                return rc;
            hidden = S(BQS_OUTPUT);
            rc = draft_logits(s, hidden, k, inv, seed, e);
            if (rc)
                return rc;
        }
    }
    return 0;
}
int bq_spec_emit_verify(bq_spec *s, uint32_t row0, bool staged, uint32_t pos, uint32_t k, float inv,
                        uint32_t seed, bnr_error *e) {
    int rc = bq_spec_validate(s, e);
    if (rc)
        return rc;
    bq_control *c = s->control;
    const bq_descriptor *d = c->descriptor;
    uint32_t h = d->hidden, n = k + 1;
    uint64_t rowb = (uint64_t)h * 4;
    if (k > BQ_SPEC_KMAX || !isfinite(inv) || inv < 0 || pos >= d->context_cap ||
        n > d->context_cap - pos || pos <= s->pbase ||
        (!staged && row0 >= s->descriptor->draft_rows))
        return failure(e, 10, "MTP verification position, rows or count invalid");
    c->emitting_layer = -1;
    c->emitting_position = pos;
    c->emitting_count = n;
    if (staged) {
        CALL("copy_f32", h / 256, 256, P(B(BQ_STAGING)), P(B(BQ_PF_X)), U(h));
    } else {
        SPEC(EMB, 1, 256, P(s->table), P(S(BQS_STATE)), U(0xffff), U(row0), P(B(BQ_PF_X)), U(h),
             N(ZERO));
    }
    for (uint32_t i = 0; i < k; ++i) {
        SPEC(EMB, 1, 256, P(s->table), P(S(BQS_STATE)), U(BQS_ST_D + i), U(0),
             P(R(B(BQ_PF_X), (uint64_t)(i + 1) * rowb)), U(h), N(ZERO));
    }
    uint32_t linear = 0;
    uint64_t conv = 2ull * d->key_heads * d->key_dim + (uint64_t)d->value_heads * d->value_dim;
    for (uint32_t layer = 0; layer < d->layers; ++layer) {
        c->emitting_layer = (int32_t)layer;
        uint32_t b = d->layer_base[layer];
        bool full = (d->attention_mask >> layer) & 1;
        uint32_t mlp = b + (full ? 6 : 8);
        bne_ref kc = c->key_cache[layer], vc = c->value_cache[layer];
        CALL("rmsnorm_rows", n, 256, P(B(BQ_PF_X)), P(W(b)), P(B(BQ_PF_XN)), U(h), F(d->epsilon));
        if (!full) {
            uint32_t ld = d->tensors[b + 2].rows;
            bne_ref raw = R(S(BQS_RAW), (uint64_t)linear * (BQ_SPEC_KMAX + 1) * conv * 4),
                    xs = R(S(BQS_XS), (uint64_t)linear * (BQ_SPEC_KMAX + 1) * ld * 4);
            rc = main_product(s, b + 2, B(BQ_PF_XN), B(BQ_PF_A), n, 0, e);
            if (rc)
                return rc;
            SPEC(CONVV, (conv + 255) / 256, 256, P(B(BQ_PF_A)), P(W(b + 3)), P(kc), U(conv), U(ld),
                 U(n), P(raw));
            CALL("copy_f32", (n * ld + 255) / 256, 256, P(B(BQ_PF_A)), P(xs), U(n * ld));
            SPEC(DELTAV, d->value_heads, 256, P(B(BQ_PF_A)), P(W(b + 4)), P(W(b + 5)), P(vc),
                 P(W(b + 6)), P(B(BQ_PF_H)), U(d->key_heads), U(d->value_heads), F(d->epsilon),
                 U(ld), U(n), N(ZERO), U(0));
            rc = main_product(s, b + 7, B(BQ_PF_H), B(BQ_PF_X), n, 1, e);
            if (rc)
                return rc;
            ++linear;
        } else {
            uint32_t ld = d->tensors[b + 4].rows, nq = d->query_heads * d->head_dim,
                     g = d->query_heads + 2 * d->kv_heads;
            float scale = (float)(1.0 / sqrt((double)d->head_dim));
            rc = main_product(s, b + 4, B(BQ_PF_XN), B(BQ_PF_A), n, 0, e);
            if (rc)
                return rc;
            for (uint32_t r = 0; r < n; ++r) {
                CALL("qk_rope_cache_tq", g, 64, P(R(B(BQ_PF_A), (uint64_t)r * ld * 4)), P(W(b + 2)),
                     P(W(b + 3)), P(B(BQ_ROPE)), P(kc), P(vc), P(B(BQ_TQ_TABLE)), U(pos + r),
                     U(d->query_heads), U(d->kv_heads), F(d->epsilon), Q(c->tq_split));
            }
            for (uint32_t r = 0; r < n; ++r) {
                bne_ref q = R(B(BQ_PF_A), (uint64_t)r * ld * 4),
                        out = R(B(BQ_PF_H), (uint64_t)r * nq * 4);
                uint32_t blocks = (pos + r) / 64 + 1;
                CALL("attn_part_tq", blocks * d->kv_heads, 256, P(q), P(kc), P(vc),
                     P(B(BQ_ATTN_PART)), P(B(BQ_TQ_TABLE)), U(pos + r), U(d->query_heads),
                     U(d->kv_heads), F(scale), Q(c->tq_split));
                CALL("attn_combine_tq", d->query_heads, 256, P(B(BQ_ATTN_PART)), P(out),
                     P(B(BQ_TQ_TABLE)), U(d->query_heads), U(blocks));
            }
            bne_ref gates =
                R(B(BQ_PF_A), (uint64_t)(d->query_heads + 2 * d->kv_heads) * d->head_dim * 4);
            CALL("mul_sigmoid_rows", (n * nq + 255) / 256, 256, P(B(BQ_PF_H)), P(gates), U(nq),
                 U(ld), U(n));
            rc = main_product(s, b + 5, B(BQ_PF_H), B(BQ_PF_X), n, 1, e);
            if (rc)
                return rc;
        }
        CALL("rmsnorm_rows", n, 256, P(B(BQ_PF_X)), P(W(b + 1)), P(B(BQ_PF_XN)), U(h),
             F(d->epsilon));
        rc = main_product(s, mlp, B(BQ_PF_XN), B(BQ_PF_A), n, 0, e);
        if (rc)
            return rc;
        CALL("silu_mul_rows", (n * d->intermediate + 255) / 256, 256, P(B(BQ_PF_A)), P(B(BQ_PF_H)),
             U(d->intermediate), U(n));
        rc = main_product(s, mlp + 1, B(BQ_PF_H), B(BQ_PF_X), n, 1, e);
        if (rc)
            return rc;
    }
    c->emitting_layer = -1;
    CALL("rmsnorm_rows", n, 256, P(B(BQ_PF_X)), P(W(1)), P(R(S(BQS_HC), rowb)), U(h),
         F(d->epsilon));
    rc = main_product(s, d->head_index, R(S(BQS_HC), rowb), S(BQS_VERIFY_LOGITS), n, 0, e);
    if (rc)
        return rc;
    float min_gap = inv > 0 ? (float)(2.9957 / inv) : 0;
    SPEC(ACCEPT, 1, 256, P(S(BQS_VERIFY_LOGITS)), U(d->tensors[d->head_index].rows), U(d->vocab),
         P(S(BQS_DRAFT_LOGITS)), U(s->descriptor->draft_rows), U(s->descriptor->draft_rows), F(inv),
         U(seed), F(min_gap), P(S(BQS_STATE)));
    linear = 0;
    for (uint32_t layer = 0; layer < d->layers; ++layer) {
        if ((d->attention_mask >> layer) & 1)
            continue;
        c->emitting_layer = (int32_t)layer;
        uint32_t b = d->layer_base[layer], ld = d->tensors[b + 2].rows;
        bne_ref raw = R(S(BQS_RAW), (uint64_t)linear * (BQ_SPEC_KMAX + 1) * conv * 4),
                xs = R(S(BQS_XS), (uint64_t)linear * (BQ_SPEC_KMAX + 1) * ld * 4),
                cnt = R(S(BQS_STATE), BQS_ST_COMMIT * 4);
        SPEC(COMMIT, (conv + 255) / 256, 256, P(c->key_cache[layer]), P(raw), U(conv), P(cnt));
        SPEC(DELTAV, d->value_heads, 256, P(xs), P(W(b + 4)), P(W(b + 5)), P(c->value_cache[layer]),
             P(W(b + 6)), N(ZERO), U(d->key_heads), U(d->value_heads), F(d->epsilon), U(ld), U(n),
             P(cnt), U(1));
        ++linear;
    }
    return 0;
}
int bq_spec_emit_shift_carry(bq_spec *s, uint32_t accepted, bnr_error *e) {
    int rc = bq_spec_validate(s, e);
    if (rc)
        return rc;
    if (accepted > BQ_SPEC_KMAX)
        return failure(e, 10, "MTP carry accepted count invalid");
    bq_control *c = s->control;
    uint32_t h = c->descriptor->hidden, n = accepted + 1;
    c->emitting_layer = -1;
    c->emitting_count = n;
    CALL("copy_f32", n * h / 256, 256, P(R(S(BQS_HC), (uint64_t)h * 4)), P(S(BQS_X_CAT)), U(n * h));
    CALL("copy_f32", n * h / 256, 256, P(S(BQS_X_CAT)), P(S(BQS_HC)), U(n * h));
    return 0;
}
int bq_spec_emit_stop_carry(bq_spec *s, const uint32_t *rows, uint32_t accepted, uint32_t first,
                            bnr_error *e) {
    int rc = bq_spec_validate(s, e);
    if (rc)
        return rc;
    bq_control *c = s->control;
    uint32_t h = c->descriptor->hidden;
    if (accepted > BQ_SPEC_KMAX || (accepted && !rows) || first >= c->descriptor->context_cap ||
        accepted > c->descriptor->context_cap - first)
        return failure(e, 10, "MTP stop carry position or count invalid");
    for (uint32_t r = 0; r < accepted; ++r)
        if (rows[r] >= s->descriptor->draft_rows)
            return failure(e, 10, "MTP stop carry row outside draft table");
    c->emitting_layer = -1;
    c->emitting_position = first;
    c->emitting_count = accepted ? accepted : 1;
    for (uint32_t r = 0; r < accepted; ++r) {
        SPEC(EMB, 1, 256, P(s->table), P(S(BQS_STATE)), U(0xffff), U(rows[r]),
             P(R(S(BQS_E), (uint64_t)r * h * 4)), U(h), N(ZERO));
    }
    if (accepted) {
        rc = mtp_rows(s, S(BQS_E), R(S(BQS_HC), (uint64_t)h * 4), accepted, first, ZERO, e);
        if (rc)
            return rc;
    }
    CALL("copy_f32", h / 256, 256, P(R(S(BQS_HC), (uint64_t)(accepted + 1) * h * 4)), P(S(BQS_HC)),
         U(h));
    return 0;
}
