/* SPDX-License-Identifier: GPL-3.0-only
 * Default case is a small ledger/failure test. --allocate explicitly exercises
 * full control-sized CPU mock allocation on the compute host, without weights,
 * DRM, shaders or any claim about console memory capacity.
 */
#include "bonaire_mock.h"
#include "package.h"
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
static int lease(void *unused) {
    (void)unused;
    return 0;
}
static int policy(void *unused, bne_submission_policy *p, bnr_error *e) {
    (void)unused;
    (void)e;
    *p = (bne_submission_policy){.max_prefill_tokens = 32};
    return 0;
}
int main(int argc, char **argv) {
    bool full = argc == 2 && !strcmp(argv[1], "--allocate");
    bq_descriptor descriptor;
    bnr_error e = {0};
    CHECK(!bq_read_control_index(BQ_ORACLE_INDEX, &descriptor, &e));
    bq_package_options options = {.context_cap = 16384,
                                  .prefill_rows = 32,
                                  .weight_domain = BNR_GTT_USWC,
                                  .working_domain = BNR_GTT_USWC};
    bq_package_plan plan;
    CHECK(!bq_plan_control(&descriptor, &options, &plan, &e));
    bnr_caps caps = {.pci_id = 0x9923,
                     .gfx_major = 7,
                     .gfx_minor = 2,
                     .active_cu = 16,
                     .gtt_total = UINT64_C(1900544) * 4096,
                     .vram_total = UINT64_C(128) << 20};
    bnr_gate gate;
    CHECK(!bq_plan_gate(&plan, &caps, caps.gtt_total, UINT64_C(7789) << 20, UINT64_C(400) << 20, 0,
                        lease, NULL, &gate, &e));
    if (!full) {
        gate.placement_aware = false;
        gate.gtt_package_bytes = gate.vram_package_bytes = gate.host_package_bytes =
            gate.vram_reserve_bytes = 0;
        gate.package_bytes = UINT64_C(8) << 20;
    }
    bnr_device *device = NULL;
    CHECK(!bnr_mock_open(&caps, &gate, &device, &e));
    bq_package *package = NULL;
    int rc = bq_package_allocate(device, BQ_ORACLE_INDEX, BQ_TEST_BUNDLE, BQ_TEST_MANIFEST,
                                 &options, policy, NULL, &package, &e);
    if (!full) {
        CHECK(rc == 10 && !package);
    } else {
        if (rc)
            fprintf(stderr, "allocation: %s\n", e.message);
        CHECK(!rc && package);
        CHECK(bq_package_ready(package, &e) == 30);
        bnr_mock_stats stats;
        CHECK(!bnr_mock_get_stats(device, &stats));
        CHECK(stats.live_bos == 93 && stats.live_cpu_maps == 93 && stats.live_gpu_maps == 93 &&
              stats.live_vas == 78);
        CHECK(bq_package_rope_sha256(package) && strlen(bq_package_rope_sha256(package)) == 64);
        CHECK(bq_package_accept_rope_hash(
                  package, "0000000000000000000000000000000000000000000000000000000000000000",
                  &e) == 10);
        CHECK(!bq_package_set_tuning(package, NULL, 0, &e));
        bq_swar_tuning absent = {
            .rows = 24576, .columns = 4096, .format = 8, .variant = {2, 2, 2, 2}};
        CHECK(bq_package_set_tuning(package, &absent, 1, &e) == 30);
        const bq_package_plan *actual = bq_package_memory_plan(package);
        CHECK(actual && actual->total_bytes == plan.total_bytes);
        CHECK(!bq_package_free(package, &e));
        printf("{\"provenance\":\"cpu-mock\",\"control_sized_allocation\":true,\"physical_mock_"
               "bos\":93,\"gpu_va_reservations\":78,\"weights_opened\":false,\"gpu_executed\":"
               "false,\"console_qualified\":false}\n");
    }
    bnr_mock_stats stats;
    CHECK(!bnr_mock_get_stats(device, &stats));
    CHECK(!stats.live_bos && !stats.live_cpu_maps && !stats.live_gpu_maps && !stats.live_vas);
    CHECK(!bnr_device_close(device, &e));
    return 0;
}
