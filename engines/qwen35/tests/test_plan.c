/* SPDX-License-Identifier: GPL-3.0-only */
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
int main(int argc, char **argv) {
    bq_descriptor d;
    bnr_error e = {0};
    CHECK(!bq_read_control_index(BQ_ORACLE_INDEX, &d, &e));
    if (argc == 2 && !strcmp(argv[1], "--emit-plans")) {
        bq_package_options options = {.context_cap = 16384, .prefill_rows = 32,
            .weight_domain = BNR_GTT_USWC, .working_domain = BNR_GTT_USWC,
            .weight_vram_bytes = UINT64_C(896) << 20};
        bq_package_plan plan;
        CHECK(!bq_plan_control(&d, &options, &plan, &e));
        CHECK(!bq_plan_json(stdout, &plan, &e));
        options.mtp_index_path = BQ_TEST_MTP_INDEX;
        CHECK(!bq_plan_control(&d, &options, &plan, &e));
        CHECK(!bq_plan_json(stdout, &plan, &e));
        return 0;
    }
    bnr_caps caps = {.gtt_total = UINT64_C(3) << 30,
                     .vram_total = UINT64_C(4096) << 20,
                     .vram_used_snapshot = UINT64_C(30) << 20};
    bq_package_options options = {.context_cap = 8192,
                                  .prefill_rows = 32,
                                  .weight_domain = BNR_VRAM,
                                  .working_domain = BNR_VRAM};
    bq_package_plan p;
    bnr_gate gate;
    CHECK(!bq_plan_control(&d, &options, &p, &e));
    CHECK(p.resident_weights == 4068630528 && p.file_weights == 4641752088);
    CHECK(p.tq_low_plane == (UINT64_C(66) << 20) && !p.tq_high_plane &&
          p.omitted_unused_orbis_reservation == UINT64_C(101187584));
    CHECK(p.total_bytes == p.gtt_bytes + p.vram_bytes + p.host_bytes && p.provisional);
    CHECK(!bq_plan_gate(&p, &caps, caps.gtt_total, UINT64_C(3883) << 20, UINT64_C(400) << 20,
                        UINT64_C(64) << 20, lease, NULL, &gate, &e));
    CHECK(!bq_plan_json(stdout, &p, &e));
    options.context_cap = 16384;
    CHECK(!bq_plan_control(&d, &options, &p, &e));
    CHECK(bq_plan_gate(&p, &caps, caps.gtt_total, UINT64_C(3883) << 20, UINT64_C(400) << 20,
                       UINT64_C(64) << 20, lease, NULL, &gate, &e) == 10);
    CHECK(!bq_plan_json(stdout, &p, &e));
    options.working_domain = BNR_GTT_USWC;
    CHECK(!bq_plan_control(&d, &options, &p, &e));
    CHECK(!bq_plan_gate(&p, &caps, caps.gtt_total, UINT64_C(3883) << 20, UINT64_C(400) << 20,
                        UINT64_C(64) << 20, lease, NULL, &gate, &e));
    CHECK(!bq_plan_json(stdout, &p, &e));
    options.weight_domain = BNR_GTT_USWC;
    caps.gtt_total = UINT64_C(1900544) * 4096;
    caps.vram_total = UINT64_C(128) << 20;
    CHECK(!bq_plan_control(&d, &options, &p, &e));
    CHECK(!bq_plan_gate(&p, &caps, caps.gtt_total, UINT64_C(7789) << 20, UINT64_C(400) << 20, 0,
                        lease, NULL, &gate, &e));
    CHECK(!bq_plan_json(stdout, &p, &e));
    options.weight_domain = BNR_GTT_CACHED;
    CHECK(bq_plan_control(&d, &options, &p, &e) == 10);
    options.weight_domain = BNR_GTT_USWC;
    caps.gtt_total = UINT64_C(3623415808);
    caps.vram_total = UINT64_C(1055588352);
    caps.vram_used_snapshot = UINT64_C(9904128);
    CHECK(!bq_plan_control(&d, &options, &p, &e));
    CHECK(bq_plan_gate(&p, &caps, caps.gtt_total, UINT64_C(7260979200), UINT64_C(400) << 20,
                       UINT64_C(64) << 20, lease, NULL, &gate, &e) == 10);
    options.weight_vram_bytes = UINT64_C(896) << 20;
    CHECK(!bq_plan_control(&d, &options, &p, &e));
    CHECK(p.vram_bytes == options.weight_vram_bytes);
    CHECK(p.gtt_bytes + p.vram_bytes == UINT64_C(4291788800));
    CHECK(!bq_plan_gate(&p, &caps, caps.gtt_total, UINT64_C(7260979200), UINT64_C(400) << 20,
                        UINT64_C(64) << 20, lease, NULL, &gate, &e));
    CHECK(!bq_plan_json(stdout, &p, &e));
    options.weight_vram_bytes++;
    CHECK(bq_plan_control(&d, &options, &p, &e) == 10);
    options.weight_vram_bytes = d.resident_weight_bytes + 4096;
    CHECK(bq_plan_control(&d, &options, &p, &e) == 10);
    options.weight_vram_bytes = UINT64_C(896) << 20;
    options.weight_domain = BNR_VRAM;
    CHECK(bq_plan_control(&d, &options, &p, &e) == 10);
    options.weight_domain = BNR_GTT_USWC;
    options.weight_vram_bytes = 0;
    options.context_cap = 24576;
    CHECK(bq_plan_control(&d, &options, &p, &e) == 10);
    return 0;
}
