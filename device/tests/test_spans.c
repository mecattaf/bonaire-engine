/* SPDX-License-Identifier: GPL-3.0-only */
#include "bonaire_device.h"
#include "bonaire_mock.h"
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#define CHECK(c)                                                                                   \
    do {                                                                                           \
        if (!(c)) {                                                                                \
            fprintf(stderr, "%s:%d: %s\n", __FILE__, __LINE__, #c);                                \
            exit(1);                                                                               \
        }                                                                                          \
    } while (0)
static int lease(void *unused) {
    (void)unused;
    return 0;
}
static bnr_device *device(uint64_t budget) {
    bnr_gate gate = {.expected_gtt_bytes = UINT64_C(1900544) * 4096,
                     .memtotal_bytes = UINT64_C(7789) << 20,
                     .os_reserve_bytes = UINT64_C(400) << 20,
                     .package_bytes = budget,
                     .lease_check = lease};
    bnr_device *d = NULL;
    bnr_error e = {0};
    CHECK(!bnr_mock_open(NULL, &gate, &d, &e));
    return d;
}
static void clean(bnr_device *d) {
    bnr_mock_stats stats;
    bnr_error e = {0};
    CHECK(!bnr_mock_get_stats(d, &stats));
    CHECK(!stats.live_bos && !stats.live_cpu_maps && !stats.live_gpu_maps && !stats.live_vas);
    CHECK(!bnr_device_close(d, &e));
}
static void bounds_and_holes(void) {
    bnr_device *d = device(UINT64_C(8) << 20);
    bnr_error e = {0};
    bnr_va_span *span = NULL;
    CHECK(!bnr_va_span_alloc(d, 12288, 4096, &span, &e));
    CHECK(bnr_va_span_size(span) == 12288);
    CHECK(bnr_device_close(d, &e) == 20);
    bnr_bo *bo[3] = {0};
    CHECK(!bnr_bo_alloc_in_span(span, 0, 4096, 4096, BNR_GTT_USWC, BNR_WEIGHTS, &bo[0], &e));
    CHECK(!bnr_bo_alloc_in_span(span, 8192, 4096, 4096, BNR_GTT_USWC, BNR_WEIGHTS, &bo[2], &e));
    CHECK(bnr_va_span_free(span, &e) == 20);
    uint64_t address = 0;
    CHECK(bnr_va_span_address(span, 0, 12288, &address, &e) == 10);
    bnr_bo *bad = NULL;
    CHECK(bnr_bo_alloc_in_span(span, 0, 4096, 4096, BNR_GTT_USWC, BNR_WEIGHTS, &bad, &e) == 10);
    CHECK(bnr_bo_alloc_in_span(span, 1, 4096, 4096, BNR_GTT_USWC, BNR_WEIGHTS, &bad, &e) == 10);
    CHECK(bnr_bo_alloc_in_span(span, 12288, 4096, 4096, BNR_GTT_USWC, BNR_WEIGHTS, &bad, &e) == 10);
    CHECK(bnr_bo_alloc_in_span(span, UINT64_MAX, 4096, 4096, BNR_GTT_USWC, BNR_WEIGHTS, &bad, &e) ==
          10);
    CHECK(!bnr_bo_alloc_in_span(span, 4096, 4096, 4096, BNR_GTT_USWC, BNR_WEIGHTS, &bo[1], &e));
    CHECK(!bnr_va_span_address(span, 4092, 8, &address, &e));
    CHECK(address == bo[0]->gpu_va + 4092);
    CHECK(bo[1]->gpu_va == bo[0]->gpu_va + 4096);
    CHECK(!bnr_va_span_resources(span, 0, 12288, bo, 3, &e));
    CHECK(bnr_va_span_resources(span, 0, 12288, bo, 2, &e) == 10);
    CHECK(bnr_va_span_bo_count(span) == 3);
    CHECK(bnr_va_span_bo_at(span, 3) == NULL);
    CHECK(!bnr_bo_free(bo[1], &e));
    bo[1] = NULL;
    CHECK(bnr_va_span_address(span, 0, 12288, &address, &e) == 10);
    CHECK(!bnr_bo_free(bo[0], &e));
    CHECK(!bnr_bo_free(bo[2], &e));
    CHECK(!bnr_va_span_free(span, &e));
    clean(d);
}
static void rollback(void) {
    for (unsigned stage = 1; stage <= 3; ++stage) {
        bnr_device *d = device(UINT64_C(8) << 20);
        bnr_va_span *span = NULL;
        bnr_error e = {0};
        CHECK(!bnr_va_span_alloc(d, 8192, 4096, &span, &e));
        CHECK(!bnr_mock_fail_after(d, stage, EIO));
        bnr_bo *bo = NULL;
        CHECK(bnr_bo_alloc_in_span(span, 0, 4096, 4096, BNR_GTT_USWC, BNR_WEIGHTS, &bo, &e) == 20);
        CHECK(!bo);
        bnr_mock_stats stats;
        CHECK(!bnr_mock_get_stats(d, &stats));
        CHECK(stats.live_vas == 1 && !stats.live_bos && !bnr_va_span_bo_count(span));
        CHECK(!bnr_va_span_free(span, &e));
        clean(d);
    }
    bnr_device *d = device(UINT64_C(8) << 20);
    bnr_va_span *span = NULL;
    bnr_error e = {0};
    CHECK(!bnr_mock_fail_after(d, 1, EIO));
    CHECK(bnr_va_span_alloc(d, 8192, 4096, &span, &e) == 20);
    CHECK(!span);
    clean(d);
    d = device(UINT64_C(8) << 20);
    CHECK(!bnr_va_span_alloc(d, 8192, 4096, &span, &e));
    CHECK(!bnr_mock_fail_after(d, 1, EIO));
    CHECK(bnr_va_span_free(span, &e) == 20);
    CHECK(bnr_device_close(d, &e) == 20);
    CHECK(!bnr_va_span_free(span, &e));
    clean(d);
}
static void unchanged_large_head(void) {
    const uint64_t bytes = UINT64_C(571834368), chunk = UINT64_C(256) << 20;
    bnr_device *d = device(UINT64_C(1024) << 20);
    bnr_va_span *span = NULL;
    bnr_error e = {0};
    CHECK(!bnr_va_span_alloc(d, bytes, 4096, &span, &e));
    bnr_bo *parts[3] = {0};
    uint64_t offset = 0;
    for (unsigned i = 0; i < 3; ++i) {
        uint64_t n = bytes - offset < chunk ? bytes - offset : chunk;
        CHECK(
            !bnr_bo_alloc_in_span(span, offset, n, 4096, BNR_GTT_USWC, BNR_WEIGHTS, &parts[i], &e));
        CHECK(parts[i]->size <= chunk);
        CHECK((uint64_t)(uintptr_t)parts[i]->cpu != parts[i]->gpu_va);
        offset += n;
    }
    CHECK(offset == bytes);
    uint64_t base, end;
    CHECK(!bnr_va_span_address(span, 0, bytes, &base, &e));
    CHECK(!bnr_va_span_address(span, bytes - 1, 1, &end, &e));
    CHECK(end == base + bytes - 1);
    CHECK(parts[1]->gpu_va == base + chunk && parts[2]->gpu_va == base + 2 * chunk);
    CHECK(!bnr_va_span_resources(span, 0, bytes, parts, 3, &e));
    CHECK(bnr_va_span_resources(span, 0, bytes, parts, 2, &e) == 10);
    bnr_mock_stats stats;
    CHECK(!bnr_mock_get_stats(d, &stats));
    CHECK(stats.live_vas == 1 && stats.live_bos == 3 && stats.live_gpu_maps == 3);
    for (unsigned i = 0; i < 3; ++i)
        CHECK(!bnr_bo_free(parts[i], &e));
    CHECK(!bnr_va_span_free(span, &e));
    clean(d);
}
static void fence_retention(void) {
    bnr_device *d = device(UINT64_C(8) << 20);
    bnr_error e = {0};
    bnr_va_span *span = NULL;
    CHECK(!bnr_va_span_alloc(d, 8192, 4096, &span, &e));
    bnr_bo *bo[5] = {0};
    CHECK(!bnr_bo_alloc_in_span(span, 0, 4096, 4096, BNR_GTT_USWC, BNR_WEIGHTS, &bo[3], &e));
    CHECK(!bnr_bo_alloc_in_span(span, 4096, 4096, 4096, BNR_GTT_USWC, BNR_WEIGHTS, &bo[4], &e));
    CHECK(!bnr_bo_alloc(d, 4096, 4096, BNR_GTT_USWC, BNR_CODE, &bo[0], &e));
    CHECK(!bnr_bo_alloc(d, 4096, 4096, BNR_GTT_USWC, BNR_KERNARGS, &bo[1], &e));
    CHECK(!bnr_bo_alloc(d, 4096, 4096, BNR_GTT_CACHED, BNR_READBACK, &bo[2], &e));
    uint32_t words[256], groups[3] = {1, 1, 1};
    bnr_pm4 ib;
    bnr_pm4_init(&ib, words, 256);
    bnr_kernel kernel = {.gpu_entry = bo[0]->gpu_va,
                         .rsrc2 = 12,
                         .user_sgprs = 6,
                         .kernarg_sgpr = 4,
                         .local = {256, 1, 1}};
    CHECK(!bnr_pm4_begin(&ib, bo[2]->gpu_va, &e));
    CHECK(!bnr_pm4_dispatch(&ib, &kernel, bo[1]->gpu_va, groups, &e));
    CHECK(!bnr_pm4_finish(&ib, bo[2]->gpu_va + 8, bo[2]->gpu_va + 16, 1, &e));
    bnr_fence fence = {0};
    CHECK(!bnr_submit(d, &ib, bo, 5, 1, 1, &fence, &e));
    CHECK(bnr_bo_free(bo[3], &e) == 20);
    CHECK(bnr_va_span_free(span, &e) == 20);
    CHECK(!bnr_wait(d, &fence, 1000000, &e));
    CHECK(!bnr_fence_release(d, &fence, &e));
    for (unsigned i = 0; i < 5; ++i)
        CHECK(!bnr_bo_free(bo[i], &e));
    CHECK(!bnr_va_span_free(span, &e));
    clean(d);
}
static void placement_ledger(void) {
    bnr_caps caps = {.pci_id = 0x9923,
                     .gfx_major = 7,
                     .gfx_minor = 2,
                     .active_cu = 16,
                     .gtt_total = UINT64_C(3) << 30,
                     .vram_total = UINT64_C(4096) << 20,
                     .visible_vram = UINT64_C(4096) << 20,
                     .vram_used_snapshot = UINT64_C(30) << 20};
    bnr_gate gate = {.expected_gtt_bytes = caps.gtt_total,
                     .memtotal_bytes = UINT64_C(3883) << 20,
                     .os_reserve_bytes = UINT64_C(400) << 20,
                     .package_bytes = UINT64_C(4376) << 20,
                     .lease_check = lease,
                     .placement_aware = true,
                     .gtt_package_bytes = UINT64_C(512) << 20,
                     .vram_package_bytes = UINT64_C(3800) << 20,
                     .host_package_bytes = UINT64_C(64) << 20,
                     .vram_reserve_bytes = UINT64_C(64) << 20};
    bnr_error e = {0};
    CHECK(gate.package_bytes > gate.memtotal_bytes);
    CHECK(!bnr_check_ledger(&caps, &gate, &e));
    gate.placement_aware = false;
    CHECK(bnr_check_ledger(&caps, &gate, &e) == 10);
    gate.placement_aware = true;
    gate.vram_reserve_bytes = UINT64_C(16) << 20;
    CHECK(bnr_check_ledger(&caps, &gate, &e) == 10);
    gate.vram_reserve_bytes = UINT64_C(64) << 20;
    gate.package_bytes++;
    CHECK(bnr_check_ledger(&caps, &gate, &e) == 10);
    gate.package_bytes--;
    gate.gtt_package_bytes = 8192;
    gate.host_package_bytes = 4096;
    gate.vram_package_bytes = 4096;
    gate.package_bytes = gate.gtt_package_bytes + gate.host_package_bytes + gate.vram_package_bytes;
    bnr_device *d = NULL;
    CHECK(!bnr_mock_open(&caps, &gate, &d, &e));
    bnr_bo *vram = NULL, *gtt = NULL, *bad = NULL;
    CHECK(!bnr_bo_alloc(d, 4096, 4096, BNR_VRAM, BNR_WEIGHTS, &vram, &e));
    CHECK(bnr_bo_alloc(d, 4096, 4096, BNR_VRAM, BNR_WEIGHTS, &bad, &e) == 10);
    CHECK(!bnr_bo_alloc(d, 8192, 4096, BNR_GTT_USWC, BNR_WORKSPACE, &gtt, &e));
    CHECK(bnr_bo_alloc(d, 4096, 4096, BNR_GTT_USWC, BNR_WORKSPACE, &bad, &e) ==
          10); /* host allowance is not GPU budget */
    CHECK(!bnr_bo_free(vram, &e));
    CHECK(!bnr_bo_free(gtt, &e));
    clean(d);
}
int main(void) {
    bounds_and_holes();
    rollback();
    unchanged_large_head();
    fence_retention();
    placement_ledger();
    puts("GPU VA spans: bounded BOs, exact head extent, holes/overlap/resources, rollback, fenced "
         "reservations and placement budgets pass (CPU mock)");
    return 0;
}
