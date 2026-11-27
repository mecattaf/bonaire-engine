/* SPDX-License-Identifier: GPL-3.0-only
 * Builds the pinned Garlic schedule against a recording-only dispatch stub.
 * No Orbis functions, allocations, actual model weights or GPU are used.
 */
#include "control.h"
#include "donor/engine.h"
#include "prompt.h"
#include <inttypes.h>
#include <math.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define CHECK(c)                                                                                   \
    do {                                                                                           \
        if (!(c)) {                                                                                \
            fprintf(stderr, "%s:%d: %s\n", __FILE__, __LINE__, #c);                                \
            exit(1);                                                                               \
        }                                                                                          \
    } while (0)
#define MAX_EVENTS 16384
typedef struct {
    char symbol[32];
    uint32_t groups, threads;
    size_t size;
    unsigned char bytes[BNE_MAX_KERNARG_BYTES];
} event;
typedef struct {
    event *events;
    size_t count;
} recording;
static recording old_trace, new_trace;
static uint64_t carry;
static uint32_t oracle_last;
uint64_t spec_carry(void) {
    return carry;
}
int spec_active(const Engine *e) {
    (void)e;
    return 0;
}
static void spec_prefill(Engine *e, uint64_t stage, uint32_t count, uint32_t first) {
    (void)e;
    (void)stage;
    (void)count;
    (void)first;
    CHECK(false);
}
static void begin(Engine *e) {
    e->kargs_used = 0;
    memset(e->kargs, 0, e->kargs_cap);
}
static int submit(Engine *e) {
    (void)e;
    return 0;
}
static int submit_go(Engine *e) {
    return submit(e);
}
static int submit_wait(Engine *e) {
    (void)e;
    return 0;
}
static int fetch_row(Engine *e, uint32_t token, float *destination) {
    (void)e;
    (void)token;
    (void)destination;
    return 0;
}
static int fail(Engine *e, const char *format, ...) {
    (void)e;
    (void)format;
    CHECK(false);
    return -1;
}
uint32_t engine_token_of(const Engine *e, uint32_t row) {
    (void)e;
    return row;
}
static void dispatch(Engine *e, const GpuKernel *k, uint64_t address, uint32_t groups,
                     uint32_t threads) {
    CHECK(old_trace.count < MAX_EVENTS);
    event *v = &old_trace.events[old_trace.count++];
    memset(v, 0, sizeof(*v));
    snprintf(v->symbol, sizeof(v->symbol), "%s", k->name);
    v->groups = groups;
    v->threads = threads;
    uint64_t off = address - (uint64_t)(uintptr_t)e->kargs;
    CHECK(off <= e->kargs_used);
    v->size = e->kargs_used - off;
    CHECK(v->size <= sizeof(v->bytes));
    memcpy(v->bytes, (const void *)(uintptr_t)address, v->size);
}
#define ATT_BLOCK 64
#define STEPS_PER_SUBMIT 40
#include "donor/schedule.inc"
static uint64_t address(bne_ref r) {
    if (r.buffer == 2 + BQ_LAST)
        return (uint64_t)(uintptr_t)&oracle_last + r.offset;
    return r.buffer ? ((uint64_t)r.buffer << 36) + r.offset : 0;
}
static int resolve(void *userdata, bne_ref r, uint64_t *out, bnr_error *e) {
    (void)userdata;
    (void)e;
    *out = address(r);
    return 0;
}
static int record_new(void *userdata, const bne_call *c, bnr_error *e) {
    (void)userdata;
    CHECK(new_trace.count < MAX_EVENTS);
    event *v = &new_trace.events[new_trace.count++];
    memset(v, 0, sizeof(*v));
    CHECK(c->dependency == BNE_GARLIC_FLUSH_ACQUIRE);
    CHECK(c->groups[1] == 1 && c->groups[2] == 1 && c->local[1] == 1 && c->local[2] == 1);
    snprintf(v->symbol, sizeof(v->symbol), "%s", c->kernel->symbol);
    v->groups = c->groups[0];
    v->threads = c->local[0];
    return bne_call_pack(c, resolve, NULL, v->bytes, sizeof(v->bytes), &v->size, e);
}
static int compare(bool explain) {
    if (old_trace.count != new_trace.count) {
        if (explain)
            fprintf(stderr, "count old=%zu new=%zu\n", old_trace.count, new_trace.count);
        return 1;
    }
    for (size_t i = 0; i < old_trace.count; ++i) {
        event *a = &old_trace.events[i], *b = &new_trace.events[i];
        if (strcmp(a->symbol, b->symbol) || a->groups != b->groups || a->threads != b->threads ||
            a->size != b->size || memcmp(a->bytes, b->bytes, a->size)) {
            if (explain) {
                fprintf(stderr, "dispatch %zu: %s/%s groups %u/%u threads %u/%u args %zu/%zu\n", i,
                        a->symbol, b->symbol, a->groups, b->groups, a->threads, b->threads, a->size,
                        b->size);
                for (size_t j = 0; j < a->size && j < b->size; ++j)
                    if (a->bytes[j] != b->bytes[j])
                        fprintf(stderr, "  arg byte %zu: %02x/%02x\n", j, a->bytes[j], b->bytes[j]);
            }
            return 1;
        }
    }
    return 0;
}
static GpuKernel old_kernels[BQ_KERNEL_COUNT];
static const GpuKernel *kernel(const char *name) {
    for (unsigned i = 0; i < BQ_KERNEL_COUNT; ++i)
        if (!strcmp(old_kernels[i].name, name))
            return &old_kernels[i];
    return NULL;
}
static void setup(Engine *e, bq_control *c, const bq_descriptor *d, bne_kernel *kernels) {
    memset(e, 0, sizeof(*e));
    e->n_layers = d->layers;
    e->hidden = d->hidden;
    e->inter = d->intermediate;
    e->n_heads = d->query_heads;
    e->n_kv = d->kv_heads;
    e->head_dim = d->head_dim;
    e->vocab = d->vocab;
    e->max_seq = d->context_cap;
    e->ctx_limit = d->context_cap;
    e->eps = d->epsilon;
    e->n_kh = d->key_heads;
    e->n_vh = d->value_heads;
    e->dk = d->key_dim;
    e->dv = d->value_dim;
    e->full_mask = (uint32_t)d->attention_mask;
    e->qwen35 = 1;
    e->cpu_embed = d->cpu_embedding;
    e->head_idx = d->head_index;
    e->n_tensors = d->tensor_count;
    e->t = calloc(d->tensor_count, sizeof(*e->t));
    e->layer_base = calloc(d->layers, sizeof(*e->layer_base));
    e->kc = calloc(d->layers, sizeof(*e->kc));
    e->vc = calloc(d->layers, sizeof(*e->vc));
    e->kargs_cap = 4 * 1024 * 1024;
    e->kargs = calloc(1, e->kargs_cap);
    CHECK(e->t && e->layer_base && e->kc && e->vc && e->kargs);
    bnr_error error = {0};
    CHECK(!bq_bind_control(c, d, kernels, BQ_KERNEL_COUNT, (bne_sink){record_new, NULL}, &error));
    c->tq_split = 8ull * 2 * 8192 * 4 * (256 / 2 + 4);
    c->kv_split = 8ull * (4096 * 4 * 256 * 2 + 4096 * 4 * (256 + 4));
    e->model = address((bne_ref){1, 0});
    for (uint32_t i = 0; i < d->tensor_count; ++i) {
        const bq_tensor *t = &d->tensors[i];
        e->t[i] = (Tensor){t->offset, t->bytes, t->rows, t->columns, t->scales, t->format};
        c->tensors[i] = (bne_ref){1, t->offset};
    }
    for (unsigned i = 0; i < BQ_WORKSPACE_COUNT; ++i)
        c->workspace[i] = (bne_ref){2 + i, 0};
    for (uint32_t i = 0; i < d->layers; ++i) {
        e->layer_base[i] = d->layer_base[i];
        c->key_cache[i] = (bne_ref){100 + 2 * i, 0};
        c->value_cache[i] = (bne_ref){101 + 2 * i, 0};
        e->kc[i] = address(c->key_cache[i]);
        e->vc[i] = address(c->value_cache[i]);
    }
#define BIND(field, id) e->field = address(c->workspace[id])
    BIND(x, BQ_X);
    BIND(xn, BQ_XN);
    BIND(attn, BQ_ATTN);
    BIND(hmlp, BQ_HMLP);
    BIND(qkv, BQ_QKV);
    BIND(lin, BQ_LIN);
    BIND(o, BQ_O);
    BIND(gu, BQ_GU);
    BIND(down, BQ_DOWN);
    BIND(logits, BQ_LOGITS);
    BIND(last, BQ_LAST);
    BIND(history, BQ_HISTORY);
    BIND(staging, BQ_STAGING);
    BIND(rope, BQ_ROPE);
    BIND(attn_part, BQ_ATTN_PART);
    BIND(tq_tab, BQ_TQ_TABLE);
    BIND(bsum, BQ_BSUM);
    BIND(x8, BQ_X8);
    BIND(dx8, BQ_DX8);
    BIND(init8, BQ_INIT8);
    BIND(yp, BQ_YP);
    BIND(pf_x, BQ_PF_X);
    BIND(pf_xn, BQ_PF_XN);
    BIND(pf_a, BQ_PF_A);
    BIND(pf_h, BQ_PF_H);
#undef BIND
    e->conv_n = 2ull * d->key_heads * d->key_dim + (uint64_t)d->value_heads * d->value_dim;
    e->state_bytes = (uint64_t)d->value_heads * d->key_dim * d->value_dim * 4;
    e->pf_rows = c->prefill_rows;
    e->pf = 1;
    e->yp_rows = c->partial_rows;
    e->tq_split = c->tq_split;
    e->kv_split = c->kv_split;
    for (unsigned i = 0; i < BQ_KERNEL_COUNT; ++i)
        if (kernels[i].bundle_sha256[0])
            snprintf(old_kernels[i].name, sizeof(old_kernels[i].name), "%.31s", kernels[i].symbol);
#define K(field, name) e->field = kernel(name)
    K(k_copy, "copy_f32");
    K(k_embed, "embed_q4i");
    K(k_rmsnorm, "rmsnorm");
    K(k_conv, "conv_silu");
    K(k_delta, "delta_step");
    K(k_qk, "qk_rope_cache");
    K(k_attn, "attn_part");
    K(k_attn_comb, "attn_combine");
    K(k_qk_tq, "qk_rope_cache_tq");
    K(k_attn_tq, "attn_part_tq");
    K(k_comb_tq, "attn_combine_tq");
    K(k_sig, "mul_sigmoid");
    K(k_add, "add");
    K(k_silu, "silu_mul");
    K(k_sample, "sample");
    K(k_qx8, "quant_x8");
    K(k_sumsplit, "sum_split");
    K(k_bsum, "block_sums");
    K(k_mv, "matvec_q4");
    K(k_mvi, "matvec_q4i");
    K(k_mvi8, "matvec_q4i8");
    K(k_mv3, "matvec_q3i");
    K(k_mv38, "matvec_q3i8");
    K(k_rmsr, "rmsnorm_rows");
    K(k_convr, "conv_silu_rows");
    K(k_deltar, "delta_rows");
    K(k_sigr, "mul_sigmoid_rows");
    K(k_silur, "silu_mul_rows");
    K(k_mm4r, "mm_q4i_rows");
    K(k_mm3r, "mm_q3i_rows");
#undef K
    const char *variants[] = {"w4", "w8", "w16", "w8_s2", "w8_s4"};
    for (unsigned n = 0; n < 4; ++n)
        for (unsigned v = 0; v < 5; ++v) {
            char name[32];
            snprintf(name, sizeof(name), "swar_mv%u_%s", n + 1, variants[v]);
            e->k_swar[n][v] = kernel(name);
            snprintf(name, sizeof(name), "swar3_mv%u_%s", n + 1, variants[v]);
            e->k_swar3[n][v] = kernel(name);
        }
}
static void clear(Engine *e) {
    old_trace.count = new_trace.count = 0;
    begin(e);
}
static bq_swar_tuning case_tuning[24];
static void select_case(Engine *old, bq_control *control, const bq_descriptor *d, int forced) {
    control->forced_swar_variant = swar_fixed = forced;
    control->tuning = NULL;
    control->tuning_count = 0;
    old->swar_n = 0;
    if (forced != 2)
        return;
    /* w16 exists only for q4. Compare a real, importable per-shape recipe
     * instead of inventing the absent optional q3w16 kernel slots. */
    control->forced_swar_variant = swar_fixed = -1;
    for (uint32_t i = 0; i < d->tensor_count; ++i) {
        const bq_tensor *t = &d->tensors[i];
        if (t->format != 6)
            continue;
        bool seen = false;
        for (size_t j = 0; j < control->tuning_count; ++j)
            if (case_tuning[j].rows == t->rows && case_tuning[j].columns == t->columns)
                seen = true;
        if (seen)
            continue;
        CHECK(control->tuning_count < 24);
        size_t slot = control->tuning_count++;
        case_tuning[slot] = (bq_swar_tuning){
            .rows = t->rows, .columns = t->columns, .format = 6, .variant = {2, 2, 2, 2}};
        old->swar_tab[slot].rows = t->rows;
        old->swar_tab[slot].cols = t->columns;
        old->swar_tab[slot].fmt = 6;
        memset(old->swar_tab[slot].v, 2, 4);
    }
    control->tuning = case_tuning;
    old->swar_n = (int)control->tuning_count;
}
int main(void) {
    old_trace.events = calloc(MAX_EVENTS, sizeof(event));
    new_trace.events = calloc(MAX_EVENTS, sizeof(event));
    CHECK(old_trace.events && new_trace.events);
    bq_descriptor descriptor;
    bnr_error error = {0};
    CHECK(!bq_read_control_index(BQ_ORACLE_INDEX, &descriptor, &error));
    CHECK(descriptor.tensor_count == 308 && descriptor.head_index == 306 && descriptor.vocab_map &&
          descriptor.tensors[306].rows == 248192);
    descriptor.context_cap = 16384;
    bne_kernel kernels[BQ_KERNEL_COUNT];
    CHECK(bq_kernel_templates(kernels, BQ_KERNEL_COUNT) == BQ_KERNEL_COUNT);
    Engine old;
    bq_control control;
    setup(&old, &control, &descriptor, kernels);
    uint64_t total = 0;
    unsigned cases = 0, trace_cases = 0, unsupported_context_cases = 0;
    const uint32_t positions[] = {0, 63, 64, 4095, 8191, 8192, 16383};
    for (unsigned tq = 0; tq < 2; ++tq) {
        control.turboquant = tq;
        old.tq = (int)tq;
        descriptor.context_cap = old.max_seq = tq ? 16384 : 8192;
        for (unsigned v = 0; v < 6; ++v) {
            select_case(&old, &control, &descriptor, (int)v - 1);
            for (unsigned i = 0; i < sizeof(positions) / sizeof(positions[0]); ++i) {
                uint32_t pos = positions[i];
                clear(&old);
                float inv = (i & 1) ? 1.3f : 0;
                if (pos >= descriptor.context_cap) {
                    CHECK(bq_emit_step(&control, pos, 248045, 3, true, inv, 42, &error) == 10);
                    ++unsupported_context_cases;
                    ++cases;
                    continue;
                }
                step(&old, pos, 248045, 3, 1, inv, 42);
                CHECK(!bq_emit_step(&control, pos, 248045, 3, true, inv, 42, &error));
                CHECK(!compare(true));
                total += new_trace.count;
                ++cases;
                ++trace_cases;
            }
        }
    }
    const uint32_t counts[] = {1, 2, 3, 4, 8, 16, 32};
    uint32_t tokens[32];
    for (unsigned i = 0; i < 32; ++i)
        tokens[i] = 100 + i;
    for (unsigned tq = 0; tq < 2; ++tq) {
        control.turboquant = tq;
        old.tq = (int)tq;
        descriptor.context_cap = old.max_seq = tq ? 16384 : 8192;
        for (unsigned v = 0; v < 6; ++v) {
            select_case(&old, &control, &descriptor, (int)v - 1);
            for (unsigned i = 0; i < sizeof(counts) / sizeof(counts[0]); ++i) {
                clear(&old);
                uint32_t n = counts[i];
                prefill(&old, old.staging, tokens, n, 63, 1, 1.25f, 123);
                CHECK(!bq_emit_prefill(&control, control.workspace[BQ_STAGING], tokens, n, 63, true,
                                       1.25f, 123, &error));
                CHECK(!compare(true));
                total += new_trace.count;
                ++cases;
                ++trace_cases;
            }
        }
    }
    control.turboquant = true;
    old.tq = 1;
    descriptor.context_cap = old.max_seq = 16384;
    control.forced_swar_variant = swar_fixed = -1;
    control.tuning = NULL;
    control.tuning_count = 0;
    old.swar_n = 0;
    bq_swar_tuning tuning = {.rows = 12416, .columns = 4096, .format = 6, .variant = {4, 3, 2, 1}};
    control.tuning = &tuning;
    control.tuning_count = 1;
    old.swar_n = 1;
    old.swar_tab[0].rows = tuning.rows;
    old.swar_tab[0].cols = tuning.columns;
    old.swar_tab[0].fmt = tuning.format;
    memcpy(old.swar_tab[0].v, tuning.variant, 4);
    clear(&old);
    step(&old, 128, 100, 0, 0, 0, 1);
    CHECK(!bq_emit_step(&control, 128, 100, 0, false, 0, 1, &error));
    CHECK(!compare(true));
    ++cases;
    ++trace_cases;
    total += new_trace.count;
    control.tuning = NULL;
    control.tuning_count = 0;
    old.swar_n = 0;
    old.ctx_limit = descriptor.context_cap;
    const uint32_t prompt_counts[] = {1, 2, 3, 4, 8, 9, 40, 41, 73};
    uint32_t prompt_tokens[73];
    for (unsigned i = 0; i < 73; ++i)
        prompt_tokens[i] = 100 + i;
    unsigned prompt_cases = 0;
    for (unsigned test = 0; test < sizeof(prompt_counts) / sizeof(prompt_counts[0]); ++test) {
        clear(&old);
        uint32_t n = prompt_counts[test], next;
        CHECK(!engine_run(&old, prompt_tokens, (int)n, 8189, 0.8f, 123, &next));
        for (uint32_t offset = 0; offset < n;) {
            bq_prompt_chunk chunk;
            CHECK(!bq_prompt_next(n, offset, control.prefill_rows, &chunk, &error));
            if (n == 73) {
                unsigned batch = offset ? 1 + (offset - 8) / 32 : 0;
                const uint32_t sizes[] = {8, 32, 32, 1};
                CHECK(batch < 4 && chunk.count == sizes[batch] &&
                      chunk.staging_row == (batch & 1) * 32);
            }
            CHECK(!bq_emit_prompt_chunk(&control, &chunk, prompt_tokens, 8189, 1.25f, 123, &error));
            offset += chunk.count;
        }
        CHECK(!compare(true));
        total += new_trace.count;
        ++cases;
        ++trace_cases;
        ++prompt_cases;
    }
    bq_prompt_chunk invalid_chunk;
    CHECK(bq_prompt_next(73, 9, 32, &invalid_chunk, &error) == 10);
    CHECK(bq_prompt_next(73, 0, 4, &invalid_chunk, &error) == 10);
    for (unsigned has_carry = 0; has_carry < 2; ++has_carry)
        for (unsigned save = 0; save < 2; ++save) {
            bne_ref snapshot = {300, 0},
                    carry_ref = has_carry ? (bne_ref){301, 0} : (bne_ref){0, 0};
            carry = address(carry_ref);
            clear(&old);
            CHECK(!engine_state_copy(&old, address(snapshot), (int)save));
            CHECK(!bq_emit_state_copy(&control, snapshot, save, carry_ref, &error));
            CHECK(!compare(true));
            CHECK(engine_state_size(&old) == bq_recurrent_state_bytes(&control, has_carry));
            ++cases;
            ++trace_cases;
            total += new_trace.count;
        }
    CHECK(new_trace.count);
    new_trace.events[0].bytes[0] ^= 1;
    CHECK(compare(false));
    new_trace.events[0].bytes[0] ^= 1;
    CHECK(bq_emit_mtp_unsupported(&error) == 30);
    control.forced_swar_variant = 2;
    CHECK(bq_emit_step(&control, 0, 100, 0, true, 0, 1, &error) == 30);
    control.forced_swar_variant = -1;
    CHECK(bq_emit_step(&control, 16384, 100, 0, true, 0, 1, &error) == 10);
    CHECK(bq_emit_prefill(&control, control.workspace[BQ_STAGING], tokens, 33, 0, true, 0, 1,
                          &error) == 10);
    printf(
        "{\"provenance\":\"lab-recording-only\",\"source_pin\":"
        "\"e8263d9cea086297d826092b668d5c86a89a793a\",\"cases\":%u,\"trace_cases\":%u,"
        "\"unsupported_context_cases\":%u,\"native_prompt_cases\":%u,\"dispatches_compared\":"
        "%" PRIu64
        ",\"mismatches\":0,\"negative_control_detected\":true,\"gpu_executed\":false,\"mtp_replay_"
        "parity\":false}\n",
        cases, trace_cases, unsupported_context_cases, prompt_cases, total);
    free(old.t);
    free(old.layer_base);
    free(old.kc);
    free(old.vc);
    free(old.kargs);
    free(old_trace.events);
    free(new_trace.events);
    return 0;
}
