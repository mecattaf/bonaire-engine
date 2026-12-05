/* SPDX-License-Identifier: GPL-3.0-only
 * Reuse the pinned independent recording harness and its donor matrix helpers.
 * Only its entry point and deliberately unused spec hook are renamed.
 */
#define main control_oracle_unused_main
#define spec_prefill control_oracle_unused_spec_prefill
#include "test_schedule.c"
#undef spec_prefill
#undef main
#include "spec.h"
static uint32_t spec_state[64];
static int32_t engine_row_of_fast(const Engine *e, uint32_t token) {
    (void)e;
    return (int32_t)token;
}
static uint64_t sceKernelReadTsc(void) {
    return 1;
}
#include "donor/spec-schedule.inc"
static uint64_t spec_address(bne_ref ref) {
    if (ref.buffer == 300 + BQS_STATE)
        return (uint64_t)(uintptr_t)spec_state + ref.offset;
    return address(ref);
}
static int spec_resolve(void *unused, bne_ref ref, uint64_t *out, bnr_error *error) {
    (void)unused;
    (void)error;
    *out = spec_address(ref);
    return 0;
}
static int spec_record(void *unused, const bne_call *call, bnr_error *error) {
    (void)unused;
    CHECK(new_trace.count < MAX_EVENTS);
    event *v = &new_trace.events[new_trace.count++];
    memset(v, 0, sizeof(*v));
    CHECK(call->dependency == BNE_GARLIC_FLUSH_ACQUIRE);
    snprintf(v->symbol, sizeof(v->symbol), "%s", call->kernel->symbol);
    v->groups = call->groups[0];
    v->threads = call->local[0];
    return bne_call_pack(call, spec_resolve, NULL, v->bytes, sizeof(v->bytes), &v->size, error);
}
static uint32_t read32(const unsigned char *p) {
    uint32_t v;
    memcpy(&v, p, 4);
    return v;
}
static uint64_t read64(const unsigned char *p) {
    uint64_t v;
    memcpy(&v, p, 8);
    return v;
}
static bq_spec_descriptor descriptor_mtp(void) {
    FILE *f = fopen(BQ_SPEC_ORACLE_INDEX, "rb");
    CHECK(f);
    unsigned char data[588];
    CHECK(fread(data, 1, sizeof(data), f) == sizeof(data));
    CHECK(fgetc(f) == EOF);
    CHECK(!fclose(f));
    CHECK(!memcmp(data, "PMTP", 4));
    bq_spec_descriptor d = {0};
    d.draft_rows = read32(data + 4);
    d.weight_bytes = read64(data + 136);
    d.table_bytes = read64(data + 144);
    for (unsigned i = 0; i < 12; ++i) {
        const unsigned char *r = data + 156 + i * 36;
        d.tensors[i] = (bq_tensor){.offset = read64(r),
                                   .bytes = read64(r + 8),
                                   .rows = read32(r + 16),
                                   .columns = read32(r + 20),
                                   .scales = read64(r + 24),
                                   .format = read32(r + 32)};
    }
    return d;
}
static GpuKernel old_spec_kernels[BQ_SPEC_KERNEL_COUNT];
static void setup_spec(Engine *old, bq_control *control, bq_spec *spec,
                       const bq_spec_descriptor *descriptor, bne_kernel *kernels) {
    bnr_error error = {0};
    CHECK(!bq_spec_bind(spec, control, descriptor, kernels, BQ_SPEC_KERNEL_COUNT, &error));
    control->sink = (bne_sink){spec_record, NULL};
    memset(&g_spec, 0, sizeof(g_spec));
    g_spec.nd = descriptor->draft_rows;
    g_spec.wsize = descriptor->weight_bytes;
    g_spec.tsize = descriptor->table_bytes;
    g_spec.model = address((bne_ref){200, 0});
    g_spec.table = address((bne_ref){201, 0});
    spec->table = (bne_ref){201, 0};
    for (unsigned i = 0; i < 12; ++i) {
        const bq_tensor *t = &descriptor->tensors[i];
        g_spec.t[i] = (Tensor){t->offset, t->bytes, t->rows, t->columns, t->scales, t->format};
        spec->tensors[i] = (bne_ref){200, t->offset};
    }
    spec->key_cache = (bne_ref){202, 0};
    spec->value_cache = (bne_ref){202, 4325376};
    spec->tq_split = 8650752;
    g_spec.kc = address(spec->key_cache);
    g_spec.vc = address(spec->value_cache);
    g_spec.tq_split = spec->tq_split;
    for (unsigned i = 0; i < BQS_WORKSPACE_COUNT; ++i)
        spec->workspace[i] = (bne_ref){300 + i, 0};
#define SB(field, id) g_spec.field = spec_address(spec->workspace[id])
    SB(E, BQS_E);
    SB(Hc, BQS_HC);
    SB(X, BQS_X_CAT);
    SB(x, BQS_X);
    SB(xn, BQS_XN);
    SB(O, BQS_OUTPUT);
    SB(att, BQS_ATTN);
    SB(Q, BQS_DRAFT_LOGITS);
    SB(L, BQS_VERIFY_LOGITS);
    SB(raw, BQS_RAW);
    SB(xs, BQS_XS);
    SB(st, BQS_STATE);
#undef SB
    for (unsigned i = 0; i < BQ_SPEC_KERNEL_COUNT; ++i)
        snprintf(old_spec_kernels[i].name, sizeof(old_spec_kernels[i].name), "%.31s",
                 kernels[i].symbol);
    g_spec.k_emb = &old_spec_kernels[0];
    g_spec.k_draft = &old_spec_kernels[1];
    g_spec.k_accept = &old_spec_kernels[2];
    g_spec.k_convv = &old_spec_kernels[3];
    g_spec.k_commit = &old_spec_kernels[4];
    g_spec.k_deltav = &old_spec_kernels[5];
    g_spec.k_copyg = &old_spec_kernels[6];
    g_spec.k_rmsg = &old_spec_kernels[7];
    g_spec.kmax = 2;
    g_spec.theta = 0.5f;
    old->tq = 1;
    control->turboquant = true;
    CHECK(!bq_spec_validate(spec, &error));
}
int main(void) {
    old_trace.events = calloc(MAX_EVENTS, sizeof(event));
    new_trace.events = calloc(MAX_EVENTS, sizeof(event));
    CHECK(old_trace.events && new_trace.events);
    bq_descriptor descriptor;
    bnr_error error = {0};
    CHECK(!bq_read_control_index(BQ_ORACLE_INDEX, &descriptor, &error));
    descriptor.context_cap = 16384;
    bne_kernel kernels[BQ_KERNEL_COUNT], spec_kernels[BQ_SPEC_KERNEL_COUNT];
    CHECK(bq_kernel_templates(kernels, BQ_KERNEL_COUNT) == BQ_KERNEL_COUNT);
    CHECK(bq_spec_kernel_templates(spec_kernels, BQ_SPEC_KERNEL_COUNT) == BQ_SPEC_KERNEL_COUNT);
    bq_spec_descriptor mtp = descriptor_mtp();
    Engine old;
    bq_control control;
    bq_spec spec;
    setup(&old, &control, &descriptor, kernels);
    setup_spec(&old, &control, &spec, &mtp, spec_kernels);
    unsigned cases = 0;
    uint64_t dispatches = 0;
    uint32_t rows[4] = {17, 100, 999, 11};
    const uint32_t positions[] = {1, 63, 64, 8191, 8192, 16380};
    for (int variant_index = -1; variant_index <= 4; ++variant_index) {
        if (variant_index == 2)
            continue;
        control.forced_swar_variant = swar_fixed = variant_index;
        for (unsigned p = 0; p < sizeof(positions) / sizeof(positions[0]); ++p) {
            uint32_t pos = positions[p];
            float inv = (p & 1) ? 1.25f : 0;
            for (uint32_t k = 0; k <= 3; ++k) {
                clear(&old);
                CHECK(!spec_verify(&old, 17, pos, k, inv, 42));
                CHECK(!bq_spec_emit_verify(&spec, 17, false, pos, k, inv, 42, &error));
                CHECK(!compare(true));
                dispatches += new_trace.count;
                ++cases;
            }
        }
        for (uint32_t n = 1; n <= 4; ++n)
            for (uint32_t k = 0; k <= 3; ++k) {
                g_spec.kmax = (int)k;
                spec.kmax = k;
                clear(&old);
                CHECK(!spec_draft(&old, rows, n, 63, 0, 1.25f, 42, (int)k));
                CHECK(!bq_spec_emit_draft(&spec, rows, n, 63, false, 1.25f, 42, &error));
                CHECK(!compare(true));
                dispatches += new_trace.count;
                ++cases;
            }
        g_spec.kmax = 2;
        spec.kmax = 2;
        const uint32_t counts[] = {1, 4, 8, 16, 32};
        for (unsigned i = 0; i < sizeof(counts) / sizeof(counts[0]); ++i)
            for (uint32_t pos = 0; pos <= 1; ++pos) {
                uint32_t n = counts[i];
                clear(&old);
                spec_prefill(&old, old.staging, n, pos);
                CHECK(!bq_spec_emit_prefill(&spec, control.workspace[BQ_STAGING], n, pos, &error));
                CHECK(!compare(true));
                dispatches += new_trace.count;
                ++cases;
            }
    }
    /* Staged row path uses the bounded CPU row staged by the package. */
    clear(&old);
    CHECK(!spec_verify(&old, mtp.draft_rows, 64, 2, 0, 42));
    CHECK(!bq_spec_emit_verify(&spec, 0, true, 64, 2, 0, 42, &error));
    CHECK(!compare(true));
    ++cases;
    clear(&old);
    CHECK(!spec_draft(&old, rows, 3, 64, 1, 0, 42, 2));
    CHECK(!bq_spec_emit_draft(&spec, rows, 3, 64, true, 0, 42, &error));
    CHECK(!compare(true));
    ++cases;
    /* Entire unchanged donor cycle, including EOS carry and the separate
     * overlap-safe carry shift before the next draft. State reductions are
     * fixed oracle inputs, not simulated numerical execution. */
    control.forced_swar_variant = swar_fixed = -1;
    for (uint32_t accepted = 0; accepted <= 2; ++accepted)
        for (unsigned stop = 0; stop < 2; ++stop)
            for (unsigned staged = 0; staged < 2; ++staged) {
                memset(spec_state, 0, sizeof(spec_state));
                spec_state[ST_K] = 2;
                spec_state[ST_J] = accepted;
                spec_state[ST_D] = 17;
                spec_state[ST_D + 1] = 101;
                uint32_t nx = staged ? mtp.draft_rows + 1 : 999;
                spec_state[ST_NEXT] = nx;
                spec_state[ST_COMMIT] = accepted + 1;
                g_spec.drafted = 1;
                g_spec.kmax = 2;
                spec.kmax = 2;
                for (unsigned i = 0; i < 4; ++i)
                    g_spec.stop_rows[i] = 0xffffffffu;
                if (stop)
                    g_spec.stop_rows[0] = nx;
                old.tsc_freq = 1;
                clear(&old);
                uint32_t out[4], next;
                int n_out;
                CHECK(!engine_spec_step(&old, 17, 64, 0, 42, 128, out, &n_out, &next));
                CHECK(n_out == (int)accepted && next == nx);
                CHECK(!bq_spec_emit_verify(&spec, 17, false, 64, 2, 0, 42, &error));
                uint32_t pairs[4] = {17, 101, 0, 0};
                if (stop) {
                    CHECK(!bq_spec_emit_stop_carry(&spec, pairs, accepted, 64, &error));
                } else {
                    pairs[accepted] = nx;
                    CHECK(!bq_spec_emit_shift_carry(&spec, accepted, &error));
                    CHECK(!bq_spec_emit_draft(&spec, pairs, accepted + 1, 64, staged, 0,
                                              42u * 2654435761u + 17u, &error));
                }
                CHECK(!compare(true));
                dispatches += new_trace.count;
                ++cases;
            }
    /* Reject invalid or overflowing requests before the first emitted call. */
    clear(&old);
    CHECK(bq_spec_emit_verify(&spec, 17, false, 16383, 1, 0, 42, &error) == 10);
    CHECK(!new_trace.count);
    CHECK(bq_spec_emit_draft(&spec, rows, 1, 16383, false, 0, 42, &error) == 10);
    CHECK(!new_trace.count);
    CHECK(bq_spec_emit_prefill(&spec, control.workspace[BQ_STAGING], 33, 0, &error) == 10);
    CHECK(!new_trace.count);
    CHECK(bq_spec_emit_stop_carry(&spec, rows, 4, 64, &error) == 10);
    CHECK(!new_trace.count);
    CHECK(bq_spec_emit_verify(&spec, 17, false, 64, 2, NAN, 42, &error) == 10);
    CHECK(!new_trace.count);
    uint32_t saved_columns = mtp.tensors[BQS_QKV].columns;
    mtp.tensors[BQS_QKV].columns /= 2;
    CHECK(bq_spec_emit_verify(&spec, 17, false, 64, 2, 0, 42, &error) == 10);
    CHECK(!new_trace.count);
    mtp.tensors[BQS_QKV].columns = saved_columns;
    bq_spec invalid;
    CHECK(bq_spec_bind(&invalid, &control, &mtp, spec_kernels, 7, &error) == 30);
    char saved_schema = spec_kernels[0].argument_spec[0];
    spec_kernels[0].argument_spec[0] = 'u';
    CHECK(bq_spec_bind(&invalid, &control, &mtp, spec_kernels, 8, &error) == 10);
    spec_kernels[0].argument_spec[0] = saved_schema;
    printf("{\"provenance\":\"cpu-recording-only\",\"mtp_trace_cases\":%u,\"matched_dispatches\":"
           "%" PRIu64
           ",\"kernarg_bytes_exact\":true,\"gpu_executed\":false,\"console_qualified\":false}\n",
           cases, dispatches);
    return 0;
}
