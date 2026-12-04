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
    bool mtp = argc == 2 && !strcmp(argv[1], "--allocate-mtp");
    bool mixed = mtp || (argc == 2 && !strcmp(argv[1], "--allocate-mixed"));
    bool full = mixed || (argc == 2 && !strcmp(argv[1], "--allocate"));
    bq_descriptor descriptor;
    bnr_error e = {0};
    CHECK(!bq_read_control_index(BQ_ORACLE_INDEX, &descriptor, &e));
    bq_package_options options = {.context_cap = 16384,
                                  .prefill_rows = 32,
                                  .weight_domain = BNR_GTT_USWC,
                                  .working_domain = BNR_GTT_USWC};
    bq_package_plan plan;
    if (mixed)
        options.weight_vram_bytes = UINT64_C(896) << 20;
    options.linux_vm = mixed;
    options.mtp_index_path = mtp ? BQ_TEST_MTP_INDEX : NULL;
    CHECK(!bq_plan_control(&descriptor, &options, &plan, &e));
    bnr_caps caps = {.pci_id = 0x9923,
                     .gfx_major = 7,
                     .gfx_minor = 2,
                     .active_cu = 16,
                     .gtt_total = UINT64_C(1900544) * 4096,
                     .vram_total = UINT64_C(128) << 20};
    bnr_gate gate;
    if (mixed) {
        caps.gtt_total = UINT64_C(3623415808);
        caps.vram_total = UINT64_C(1055588352);
        caps.vram_used_snapshot = UINT64_C(9904128);
    }
    CHECK(!bq_plan_gate(&plan, &caps, caps.gtt_total,
                        mixed ? UINT64_C(7260979200) : UINT64_C(7789) << 20, UINT64_C(400) << 20,
                        mixed ? UINT64_C(64) << 20 : 0, lease, NULL, &gate, &e));
    if (!full) {
        gate.placement_aware = false;
        gate.gtt_package_bytes = gate.vram_package_bytes = gate.host_package_bytes =
            gate.vram_reserve_bytes = 0;
        gate.package_bytes = UINT64_C(8) << 20;
    }
    bnr_device *device = NULL;
    CHECK(!bnr_mock_open(&caps, &gate, &device, &e));
    bq_package *package = NULL;
    if (mixed) {
        CHECK(bq_package_allocate(device, BQ_ORACLE_INDEX, BQ_TEST_BUNDLE, BQ_TEST_MANIFEST,
                                  &options, policy, NULL, &package, &e) == 10);
        CHECK(!package);
    }
    int rc =
        bq_package_allocate(device, BQ_ORACLE_INDEX, mixed ? BQ_TEST_LINUX_BUNDLE : BQ_TEST_BUNDLE,
                            BQ_TEST_MANIFEST, &options, policy, NULL, &package, &e);
    if (!full) {
        CHECK(rc == 10 && !package);
    } else {
        if (rc)
            fprintf(stderr, "allocation: %s\n", e.message);
        CHECK(!rc && package);
        CHECK(bq_package_ready(package, &e) == 30);
        CHECK(bq_package_linux_trial_inputs(package, &e) == (mixed ? 0 : 30));
        CHECK(bq_package_ready(package, &e) == 30);
        uint32_t next = 0;
        CHECK(bq_package_decode_linux_trial(package, 1, 0, 0, 1, 1000000, &next, &e) == 30);
        uint32_t prompt[] = {1, 2, 3, 4};
        CHECK(bq_package_prefill_linux_trial(package, prompt, 4, 0, 0, 1, 1000000, &next, &e) ==
              30);
        bnr_mock_stats stats;
        CHECK(!bnr_mock_get_stats(device, &stats));
        CHECK(stats.submissions == 0);
        if (mtp) {
            CHECK(bq_package_load_mtp(package, "/nonexistent/mtp-weights", NULL, NULL, &e) == 20);
            const bne_load_receipt *mr = bq_package_mtp_load_receipt(package);
            CHECK(mr && !mr->file_hash_matched && !mr->pieces_written && !mr->pieces_gpu_verified);
            bq_mtp_step_receipt cycle;
            CHECK(bq_package_mtp_step_linux_trial(package, 1, 0, 0, 1, 16, 1000000, &cycle, &e) ==
                  30);
        }
        unsigned expected_bos = mtp ? 108 : 93;
        CHECK(stats.live_bos == expected_bos && stats.live_cpu_maps == expected_bos &&
              stats.live_gpu_maps == expected_bos && stats.live_vas == (mtp ? 93u : 78u));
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
               "bos\":%u,\"gpu_va_reservations\":%u,\"weights_opened\":false,\"gpu_executed\":"
               "false,\"console_qualified\":false,\"mixed_weight_placement\":%s}\n",
               expected_bos, mtp ? 93u : 78u, mixed ? "true" : "false");
    }
    bnr_mock_stats stats;
    CHECK(!bnr_mock_get_stats(device, &stats));
    CHECK(!stats.live_bos && !stats.live_cpu_maps && !stats.live_gpu_maps && !stats.live_vas);
    CHECK(!bnr_device_close(device, &e));
    return 0;
}
