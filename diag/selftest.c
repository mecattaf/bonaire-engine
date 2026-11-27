/* SPDX-License-Identifier: GPL-3.0-only
 * Exact chained-add inputs and schedule from Garlic e8263d9
 * chat/engine.c GPU self-test; re-expressed with BOs and separate GPU VAs.
 */
#include "selftest.h"
#include <inttypes.h>
#include <stdio.h>
#include <string.h>
enum { ELEMENTS = 16384, COUNT = 5 };
static void args(void *p, uint64_t a, uint64_t b, uint32_t n) {
    memset(p, 0, 64);
    memcpy(p, &a, 8);
    memcpy((char *)p + 8, &b, 8);
    memcpy((char *)p + 16, &n, 4);
}
static void ptr(void *p, unsigned offset, uint64_t va) {
    memcpy((char *)p + offset, &va, 8);
}
static void scalar(void *p, unsigned offset, uint32_t value) {
    memcpy((char *)p + offset, &value, 4);
}
static uint32_t q4_code(unsigned row, unsigned col) {
    uint32_t v = (row + 1) * 0x85ebca6bu + (col + 1) * 0xc2b2ae35u;
    v ^= v >> 16;
    v *= 0x7feb352du;
    v ^= v >> 15;
    return v & 15;
}
static float q4_scale(unsigned row) {
    return row % 3 == 0 ? 0.5f : row % 3 == 1 ? 1.0f : 2.0f;
}
static int execute(bnr_device *d, bnr_pm4 *ib, bnr_bo **resources, bnr_error *e) {
    bnr_fence f = {0};
    int rc = bnr_submit(d, ib, resources, COUNT, 0, UINT64_C(10000000), &f, e);
    if (rc)
        return rc;
    rc = bnr_wait(d, &f, UINT64_C(2000000000), e);
    if (rc) { /* release only if a signaled fence established completion */
        if (f.complete) {
            bnr_error release_error = {0};
            int release = bnr_fence_release(d, &f, &release_error);
            if (release)
                fprintf(stderr, "fence release after error: %s\n", release_error.message);
        }
        return rc;
    }
    return bnr_fence_release(d, &f, e);
}
int bnr_selftest_run(bnr_device *d, const bnr_bundle *bundle, bnr_selftest_result *result,
                     bnr_error *e) {
    memset(result, 0, sizeof(*result));
    bnr_bo *bo[COUNT] = {0};
    const uint64_t sizes[COUNT] = {bundle->text_bytes, ELEMENTS * 4, ELEMENTS * 4, 256,
                                   ELEMENTS * 4 + 4096};
    const enum bnr_usage uses[COUNT] = {BNR_CODE, BNR_WORKSPACE, BNR_WORKSPACE, BNR_KERNARGS,
                                        BNR_READBACK};
    int rc = 0;
    for (unsigned i = 0; i < COUNT; ++i) {
        rc = bnr_bo_alloc(d, sizes[i], 4096, i == 4 ? BNR_GTT_CACHED : BNR_GTT_USWC, uses[i],
                          &bo[i], e);
        if (rc)
            goto cleanup;
    }
    memcpy(bo[0]->cpu, bundle->text, bundle->text_bytes);
    result->addresses_differ = true;
    for (unsigned i = 0; i < COUNT; ++i)
        if ((uint64_t)(uintptr_t)bo[i]->cpu == bo[i]->gpu_va)
            result->addresses_differ = false;
    if (!result->addresses_differ) {
        rc = 20;
        snprintf(e->message, sizeof(e->message),
                 "selftest requires deliberately distinct CPU and GPU addresses");
        goto cleanup;
    }
    float *a = bo[1]->cpu, *b = bo[2]->cpu;
    for (unsigned i = 0; i < ELEMENTS; ++i) {
        a[i] = 0.5f * i;
        b[i] = 1.0f + (i & 7);
    }
    args(bo[3]->cpu, bo[1]->gpu_va, bo[2]->gpu_va, ELEMENTS);
    args((char *)bo[3]->cpu + 64, bo[2]->gpu_va, bo[1]->gpu_va, ELEMENTS);
    uint32_t local[3] = {256, 1, 1}, groups[3] = {64, 1, 1}, words[4096];
    bnr_kernel add, copy;
    rc = bnr_bundle_kernel(bundle, "add", bo[0]->gpu_va, 20, local, &add, e);
    if (rc)
        goto cleanup;
    rc = bnr_bundle_kernel(bundle, "copy_f32", bo[0]->gpu_va, 20, local, &copy, e);
    if (rc)
        goto cleanup;
    bnr_pm4 ib;
    bnr_pm4_init(&ib, words, 4096);
    rc = bnr_pm4_begin(&ib, bo[4]->gpu_va, e);
    if (rc)
        goto cleanup;
    for (unsigned i = 0; i < 3; ++i) {
        rc = bnr_pm4_dispatch(&ib, &add, bo[3]->gpu_va + (i == 1 ? 64 : 0), groups, e);
        if (rc)
            goto cleanup;
    }
    rc = bnr_pm4_finish(&ib, bo[4]->gpu_va + 8, bo[4]->gpu_va + 16, 1, e);
    if (rc)
        goto cleanup;
    bnr_cpu_write_complete();
    rc = execute(d, &ib, bo, e);
    if (rc)
        goto cleanup;
    bnr_cpu_read_begin();
    for (unsigned i = 0; i < ELEMENTS; ++i) {
        float a0 = 0.5f * i, b0 = 1.0f + (i & 7);
        result->mismatches += (a[i] != 2 * a0 + 3 * b0) || (b[i] != a0 + 2 * b0);
    }
    result->checked_elements += ELEMENTS * 2;
    result->chained_add_pass = !result->mismatches;
    for (unsigned i = 0; i < ELEMENTS; ++i) {
        a[i] = 3.0f * (i & 1023);
        b[i] = -0.25f * (i & 15);
    }
    bnr_pm4_init(&ib, words, 4096);
    rc = bnr_pm4_begin(&ib, bo[4]->gpu_va, e);
    if (rc)
        goto cleanup;
    rc = bnr_pm4_dispatch(&ib, &add, bo[3]->gpu_va, groups, e);
    if (rc)
        goto cleanup;
    rc = bnr_pm4_finish(&ib, bo[4]->gpu_va + 8, bo[4]->gpu_va + 16, 2, e);
    if (rc)
        goto cleanup;
    bnr_cpu_write_complete();
    rc = execute(d, &ib, bo, e);
    if (rc)
        goto cleanup;
    bnr_cpu_read_begin();
    uint64_t before = result->mismatches;
    for (unsigned i = 0; i < ELEMENTS; ++i)
        result->mismatches += a[i] != 3.0f * (i & 1023) - 0.25f * (i & 15);
    result->checked_elements += ELEMENTS;
    result->rewrite_pass = result->mismatches == before;
    /* Copy has its own dispatch, preserving all input bits including negatives. */
    bnr_pm4_init(&ib, words, 4096);
    rc = bnr_pm4_begin(&ib, bo[4]->gpu_va, e);
    if (rc)
        goto cleanup;
    rc = bnr_pm4_dispatch(&ib, &copy, bo[3]->gpu_va, groups, e);
    if (rc)
        goto cleanup;
    rc = bnr_pm4_finish(&ib, bo[4]->gpu_va + 8, bo[4]->gpu_va + 16, 3, e);
    if (rc)
        goto cleanup;
    bnr_cpu_write_complete();
    rc = execute(d, &ib, bo, e);
    if (rc)
        goto cleanup;
    bnr_cpu_read_begin();
    before = result->mismatches;
    for (unsigned i = 0; i < ELEMENTS; ++i) {
        uint32_t x, y;
        memcpy(&x, a + i, 4);
        memcpy(&y, b + i, 4);
        result->mismatches += x != y;
    }
    result->checked_elements += ELEMENTS;
    result->copy_pass = result->mismatches == before;
    /* An exact RMSNorm fixture avoids inventing a host tolerance for rsq:
     * x=2, eps=0 => rsq(mean(x*x))=0.5, hence output must equal w bitwise. */
    for (unsigned i = 0; i < ELEMENTS; ++i) {
        a[i] = 2.0f;
        b[i] = (i & 1) ? -q4_scale(i) : q4_scale(i);
    }
    memset((char *)bo[4]->cpu + 4096, 0xff, ELEMENTS * 4);
    memset(bo[3]->cpu, 0, 64);
    ptr(bo[3]->cpu, 0, bo[1]->gpu_va);
    ptr(bo[3]->cpu, 8, bo[2]->gpu_va);
    ptr(bo[3]->cpu, 16, bo[4]->gpu_va + 4096);
    scalar(bo[3]->cpu, 24, ELEMENTS);
    scalar(bo[3]->cpu, 28, 0);
    bnr_kernel rms;
    rc = bnr_bundle_kernel(bundle, "rmsnorm", bo[0]->gpu_va, 32, local, &rms, e);
    if (rc)
        goto cleanup;
    uint32_t single[3] = {1, 1, 1};
    bnr_pm4_init(&ib, words, 4096);
    rc = bnr_pm4_begin(&ib, bo[4]->gpu_va, e);
    if (rc)
        goto cleanup;
    rc = bnr_pm4_dispatch(&ib, &rms, bo[3]->gpu_va, single, e);
    if (rc)
        goto cleanup;
    rc = bnr_pm4_finish(&ib, bo[4]->gpu_va + 8, bo[4]->gpu_va + 16, 4, e);
    if (rc)
        goto cleanup;
    bnr_cpu_write_complete();
    rc = execute(d, &ib, bo, e);
    if (rc)
        goto cleanup;
    bnr_cpu_read_begin();
    before = result->mismatches;
    for (unsigned i = 0; i < ELEMENTS; ++i) {
        uint32_t x, y;
        memcpy(&x, b + i, 4);
        memcpy(&y, (char *)bo[4]->cpu + 4096 + i * 4, 4);
        result->mismatches += x != y;
    }
    result->checked_elements += ELEMENTS;
    result->rmsnorm_pass = result->mismatches == before;
    /* One complete 128-row Q4S tile, four 32-column blocks. Quantized x is
     * exactly +/-127 with dx=1; all scales are exact powers of two. The CPU
     * oracle uses the original logical matrix, independent of SWAR carries. */
    uint32_t *weights = bo[1]->cpu;
    memset(weights, 0, 8192);
    for (unsigned row = 0; row < 128; ++row)
        for (unsigned col = 0; col < 128; ++col) {
            unsigned block = col / 32, k = (col % 32) / 4, nibble = col % 4;
            unsigned offset = (block * 128 + (k >= 4 ? 64 : 0) + (row & 63)) * 4 + (k & 3);
            weights[offset] |= q4_code(row, col) << (4 * nibble + (row >= 64 ? 16 : 0));
        }
    uint16_t *scales = (uint16_t *)((char *)bo[1]->cpu + 8192);
    const uint16_t halves[3] = {0x3800, 0x3c00, 0x4000};
    for (unsigned block = 0; block < 4; ++block)
        for (unsigned lane = 0; lane < 64; ++lane) {
            scales[block * 128 + lane * 2] = halves[lane % 3];
            scales[block * 128 + lane * 2 + 1] = halves[(lane + 64) % 3];
        }
    for (unsigned i = 0; i < 128; ++i)
        b[i] = (i & 1) ? -127.0f : 127.0f;
    memset((char *)bo[4]->cpu + 4096, 0xff, 512);
    void *qargs = bo[3]->cpu;
    memset(qargs, 0, 256);
    ptr(qargs, 0, bo[2]->gpu_va);
    ptr(qargs, 8, bo[2]->gpu_va + 1024);
    ptr(qargs, 16, bo[2]->gpu_va + 2048);
    ptr(qargs, 24, bo[2]->gpu_va + 2112);
    scalar(qargs, 32, 4);
    ptr(qargs, 40, 0);
    void *margs = (char *)qargs + 64;
    ptr(margs, 0, bo[1]->gpu_va);
    ptr(margs, 8, bo[1]->gpu_va + 8192);
    ptr(margs, 16, bo[2]->gpu_va + 1024);
    ptr(margs, 24, bo[2]->gpu_va + 2048);
    ptr(margs, 32, bo[2]->gpu_va + 2112);
    ptr(margs, 40, bo[4]->gpu_va + 4096);
    scalar(margs, 48, 128);
    scalar(margs, 52, 128);
    scalar(margs, 56, 0);
    ptr(margs, 64, 0);
    bnr_kernel quant, matvec;
    rc = bnr_bundle_kernel(bundle, "quant_x8", bo[0]->gpu_va, 48, local, &quant, e);
    if (rc)
        goto cleanup;
    rc = bnr_bundle_kernel(bundle, "swar_mv1_w4", bo[0]->gpu_va, 72, local, &matvec, e);
    if (rc)
        goto cleanup;
    bnr_pm4_init(&ib, words, 4096);
    rc = bnr_pm4_begin(&ib, bo[4]->gpu_va, e);
    if (rc)
        goto cleanup;
    rc = bnr_pm4_dispatch(&ib, &quant, bo[3]->gpu_va, single, e);
    if (rc)
        goto cleanup;
    rc = bnr_pm4_dispatch(&ib, &matvec, bo[3]->gpu_va + 64, single, e);
    if (rc)
        goto cleanup;
    rc = bnr_pm4_finish(&ib, bo[4]->gpu_va + 8, bo[4]->gpu_va + 16, 5, e);
    if (rc)
        goto cleanup;
    bnr_cpu_write_complete();
    rc = execute(d, &ib, bo, e);
    if (rc)
        goto cleanup;
    bnr_cpu_read_begin();
    before = result->mismatches;
    for (unsigned row = 0; row < 128; ++row) {
        int sum = 0;
        for (unsigned col = 0; col < 128; ++col)
            sum += ((int)q4_code(row, col) - 8) * ((col & 1) ? -127 : 127);
        float expected = (float)sum * q4_scale(row), actual;
        memcpy(&actual, (char *)bo[4]->cpu + 4096 + row * 4, 4);
        result->mismatches += actual != expected;
    }
    result->checked_elements += 128;
    result->q4s_pass = result->mismatches == before;
    if (result->mismatches) {
        rc = 10;
        snprintf(e->message, sizeof(e->message), "control selftest mismatches: %" PRIu64,
                 result->mismatches);
    }
cleanup:
    for (unsigned i = COUNT; i > 0; --i)
        if (bo[i - 1]) {
            bnr_error cleanup_error = {0};
            int c = bnr_bo_free(bo[i - 1], &cleanup_error);
            if (c) {
                fprintf(stderr, "selftest cleanup: %s\n", cleanup_error.message);
                if (!rc) {
                    rc = c;
                    *e = cleanup_error;
                }
            }
        }
    return rc;
}
