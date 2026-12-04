/* SPDX-License-Identifier: GPL-3.0-only */
#define _POSIX_C_SOURCE 200809L
#include "bonaire_mock.h"
#include "package.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#define CHECK(x)                                                                                   \
    do {                                                                                           \
        if (!(x)) {                                                                                \
            fprintf(stderr, "%s:%d: %s\n", __FILE__, __LINE__, #x);                                \
            exit(1);                                                                               \
        }                                                                                          \
    } while (0)
static int lease(void *unused) {
    (void)unused;
    return 0;
}
static bne_session frontier(uint32_t proposed) {
    bne_session s;
    bnr_error e = {0};
    CHECK(!bne_session_init(&s, "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef",
                            16384, 4096, &e));
    CHECK(!bne_session_begin(&s, 0, 100, &e));
    CHECK(!bne_session_commit(&s, 0, &e));
    CHECK(!bne_session_begin(&s, 100, proposed + 1, &e));
    return s;
}
static int policy(void *userdata, bne_submission_policy *p, bnr_error *e) {
    (void)e;
    *p = (bne_submission_policy){.level = *(unsigned *)userdata, .max_prefill_tokens = 16};
    return 0;
}
static void failure_ownership(void) {
    bnr_gate gate = {.expected_gtt_bytes = UINT64_C(1900544) * 4096,
                     .memtotal_bytes = UINT64_C(7789) << 20,
                     .os_reserve_bytes = UINT64_C(400) << 20,
                     .package_bytes = UINT64_C(8) << 20,
                     .lease_check = lease};
    bnr_error e = {0};
    bnr_device *d = NULL;
    CHECK(!bnr_mock_open(NULL, &gate, &d, &e));
    bnr_bo *resources[2] = {0};
    CHECK(!bnr_bo_alloc(d, 4096, 4096, BNR_GTT_USWC, BNR_KERNARGS, &resources[0], &e));
    CHECK(!bnr_bo_alloc(d, 4096, 4096, BNR_GTT_CACHED, BNR_READBACK, &resources[1], &e));
    uint32_t commands[512];
    unsigned level = 3;
    bne_executor x;
    CHECK(!bne_executor_init(&x, d, (bne_buffer_table){0}, resources[0], resources[1], resources, 2,
                             commands, 512, policy, &level, &e));
    CHECK(!bne_executor_begin(&x, &e));
    CHECK(bne_executor_submit(&x, 3, 3, 1000000, &e) == 40);
    bne_session s = frontier(2);
    CHECK(bq_mtp_fail_stage(&s, &x, 40, &e) == 40);
    CHECK(s.poisoned && s.committed == 100 && !x.active && !x.fence.private_data);
    bnr_mock_stats stats;
    CHECK(!bnr_mock_get_stats(d, &stats) && !stats.submissions);
    /* A real mock-driver accepted fence times out. The same MTP failure
     * helper retains ownership; later retirement never clears package poison. */
    level = 0;
    s = frontier(2);
    CHECK(!bnr_mock_set_completion(d, false, 0, 0));
    CHECK(!bne_executor_begin(&x, &e));
    CHECK(!bne_executor_submit(&x, 3, 3, 1000000, &e));
    CHECK(bne_executor_wait(&x, 1000000, &e) == 20 && x.fence.private_data);
    void *owner = x.fence.private_data;
    CHECK(bq_mtp_fail_stage(&s, &x, 20, &e) == 20);
    CHECK(s.poisoned && s.committed == 100 && x.fence.private_data == owner);
    CHECK(bnr_bo_free(resources[0], &e) == 20 && bnr_device_close(d, &e) == 20);
    CHECK(!bnr_mock_set_completion(d, true, 0, 0));
    CHECK(!bne_executor_wait(&x, 1000000, &e));
    CHECK(s.poisoned && !x.fence.private_data);
    CHECK(!bnr_bo_free(resources[0], &e) && !bnr_bo_free(resources[1], &e));
    CHECK(!bnr_device_close(d, &e));
}
int main(void) {
    failure_ownership();
    bnr_error e = {0};
    bq_descriptor d;
    bq_spec_descriptor mtp;
    CHECK(!bq_read_control_index(BQ_ORACLE_INDEX, &d, &e));
    CHECK(!bq_read_mtp_index(BQ_TEST_MTP_INDEX, &mtp, &e));
    CHECK(mtp.draft_rows == 32768 && mtp.weight_bytes == 136923136 && mtp.table_bytes == 75497472);
    CHECK(mtp.tensors[BQS_FC].rows == 4096 && mtp.tensors[BQS_FC].columns == 8192);
    CHECK(mtp.tensors[BQS_QKV].rows == 10240 && mtp.tensors[BQS_QKV].format == 6);
    /* A valid-looking but altered PMTP descriptor must fail its source hash. */
    FILE *f = fopen(BQ_TEST_MTP_INDEX, "rb");
    CHECK(f);
    unsigned char data[588];
    CHECK(fread(data, 1, sizeof(data), f) == sizeof(data));
    CHECK(!fclose(f));
    char path[] = "/tmp/bonaire-mtp-index-XXXXXX";
    int fd = mkstemp(path);
    CHECK(fd >= 0);
    data[4] ^= 1;
    CHECK(write(fd, data, sizeof(data)) == sizeof(data));
    CHECK(!close(fd));
    CHECK(bq_read_mtp_index(path, &mtp, &e) == 10);
    CHECK(!unlink(path));
    bq_package_options o = {.context_cap = 16384,
                            .prefill_rows = 32,
                            .weight_domain = BNR_GTT_USWC,
                            .working_domain = BNR_GTT_USWC,
                            .weight_vram_bytes = UINT64_C(896) << 20,
                            .linux_vm = true,
                            .mtp_index_path = BQ_TEST_MTP_INDEX};
    bq_package_plan p;
    CHECK(!bq_plan_control(&d, &o, &p, &e));
    CHECK(p.mtp_total_bytes == 246218752 && p.gtt_bytes == 3598483456);
    CHECK(p.host_bytes == 82813976 && p.vram_bytes == 939524096);
    CHECK(p.mtp_cache_bytes == 17301504 && p.mtp_workspace_bytes[BQS_HC] == 540672);
    bnr_caps caps = {
        .gtt_total = 3623415808, .vram_total = 1055588352, .vram_used_snapshot = 9904128};
    bnr_gate gate;
    CHECK(!bq_plan_gate(&p, &caps, caps.gtt_total, 7260979200, UINT64_C(400) << 20,
                        UINT64_C(64) << 20, lease, NULL, &gate, &e));
    caps.gtt_total = p.gtt_bytes - 4096;
    CHECK(bq_plan_gate(&p, &caps, caps.gtt_total, 7260979200, UINT64_C(400) << 20,
                       UINT64_C(64) << 20, lease, NULL, &gate, &e) == 10);
    o.prefill_rows = 1;
    CHECK(bq_plan_control(&d, &o, &p, &e) == 10);
    /* Exact accepted frontier for all K0..K2 outcomes; proposed rows are never
     * committed on rejection. No shader execution is simulated here. */
    unsigned cases = 0;
    for (uint32_t k = 0; k <= 2; ++k)
        for (uint32_t kept = 0; kept <= k; ++kept) {
            bne_session s = frontier(k);
            uint32_t st[64] = {0}, a = UINT32_MAX, n = UINT32_MAX;
            st[BQS_ST_J] = kept;
            st[BQS_ST_NEXT] = 42;
            st[BQS_ST_COMMIT] = kept + 1;
            CHECK(!bq_mtp_commit_acceptance(&s, k, 248070, st, &a, &n, &e));
            CHECK(a == kept && n == 42 && s.committed == 100 + kept + 1 && !s.in_flight &&
                  !s.poisoned);
            ++cases;
        }
    for (unsigned wrong = 0; wrong < 4; ++wrong) {
        bne_session s = frontier(2);
        uint32_t st[64] = {0}, a = 0, n = 0;
        st[BQS_ST_J] = 1;
        st[BQS_ST_NEXT] = 42;
        st[BQS_ST_COMMIT] = 2;
        if (wrong == 0)
            st[BQS_ST_J] = 3;
        if (wrong == 1)
            st[BQS_ST_NEXT] = 248070;
        if (wrong == 2)
            st[BQS_ST_COMMIT] = 3;
        if (wrong == 3)
            st[BQS_ST_J] = st[BQS_ST_NEXT] = UINT32_MAX;
        CHECK(bq_mtp_commit_acceptance(&s, 2, 248070, st, &a, &n, &e) == 10);
        CHECK(s.poisoned && s.committed == 100);
        CHECK(bne_session_begin(&s, 100, 1, &e) == 10);
        ++cases;
    }
    printf("{\"provenance\":\"cpu-host\",\"mtp_frontier_cases\":%u,\"gtt_bytes\":3598483456,\"gpu_"
           "executed\":false,\"console_qualified\":false}\n",
           cases);
    return 0;
}
