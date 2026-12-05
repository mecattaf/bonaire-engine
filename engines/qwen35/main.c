/* SPDX-License-Identifier: GPL-3.0-only */
#define _POSIX_C_SOURCE 200809L
#include "package.h"
#include "runner.h"
#include <errno.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static void usage(FILE *f) {
    fputs(
        "usage: bonaire-control plan --index FILE [--render-node NODE] "
        "[--context 8192|16384] [--prefill-rows N] [--weight-vram-mib N] [--mtp-index FILE]\n"
        "Queries memory and validates the control allocation plan. "
        "No GPU allocation, submission or inference.\n"
        "bonaire-control calibrate --diag-kernels FILE --lease FILE --expected-gtt-bytes N --out "
        "NEWDIR\n"
        "bonaire-control run-linux-trial --allow-linux-source-inputs --index FILE --weights FILE\n"
        "  --kernels FILE --kernel-manifest FILE --diag-kernels FILE --lease FILE\n"
        "  --expected-gtt-bytes N --cost-profile FILE --prompt-tokens FILE --tokenizer FILE\n"
        "  --out NEWDIR [--max-new N] [--context 8192|16384] [--weight-vram-mib N]\n"
        "  [--prefill-batch 1|4|8|16] [--prefill-idle-ms 0..1000]\n"
        "  [--mtp-index FILE --mtp-weights FILE] (explicit unqualified K2 MTP trial)\n"
        "Linux trials preserve weight/device guards and do not establish Orbis input parity.\n",
        f);
}
static int number(const char *text, uint64_t *value) {
    char *end;
    if (!text[0] || text[0] == '-')
        return -1;
    errno = 0;
    *value = strtoull(text, &end, 10);
    return errno || *end ? -1 : 0;
}
static uint64_t memtotal(void) {
    FILE *f = fopen("/proc/meminfo", "r");
    if (!f)
        return 0;
    char line[256];
    unsigned long long kb = 0;
    while (fgets(line, sizeof(line), f))
        if (sscanf(line, "MemTotal: %llu kB", &kb) == 1)
            break;
    fclose(f);
    return kb <= UINT64_MAX / 1024 ? (uint64_t)kb * 1024 : 0;
}
int main(int argc, char **argv) {
    if (argc > 1 && (!strcmp(argv[1], "calibrate") || !strcmp(argv[1], "run-linux-trial")))
        return bq_run_cli(argc, argv);
    if (argc == 2 && !strcmp(argv[1], "--help")) {
        usage(stdout);
        return 0;
    }
    if (argc < 2 || strcmp(argv[1], "plan")) {
        usage(stderr);
        return 20;
    }
    const char *index = NULL, *render = "/dev/dri/renderD128";
    bq_package_options options = {.context_cap = 16384,
                                  .prefill_rows = 32,
                                  .weight_domain = BNR_GTT_USWC,
                                  .working_domain = BNR_GTT_USWC};
    for (int i = 2; i < argc; i += 2) {
        if (i + 1 >= argc) {
            usage(stderr);
            return 20;
        }
        const char *name = argv[i], *value = argv[i + 1];
        if (!strcmp(name, "--index"))
            index = value;
        else if (!strcmp(name, "--mtp-index"))
            options.mtp_index_path = value;
        else if (!strcmp(name, "--render-node"))
            render = value;
        else {
            uint64_t parsed;
            if (number(value, &parsed))
                return 20;
            if (!strcmp(name, "--context") && parsed <= UINT32_MAX)
                options.context_cap = (uint32_t)parsed;
            else if (!strcmp(name, "--prefill-rows") && parsed <= UINT32_MAX)
                options.prefill_rows = (uint32_t)parsed;
            else if (!strcmp(name, "--weight-vram-mib") && parsed <= UINT64_MAX / (1u << 20))
                options.weight_vram_bytes = parsed * (UINT64_C(1) << 20);
            else
                return 20;
        }
    }
    if (!index) {
        usage(stderr);
        return 20;
    }
    bnr_error error = {0};
    bq_descriptor descriptor;
    bq_package_plan plan;
    bnr_caps caps;
    bnr_gate gate;
    uint64_t total = memtotal();
    int rc = bq_read_control_index(index, &descriptor, &error);
    if (!rc)
        rc = bq_plan_control(&descriptor, &options, &plan, &error);
    if (!rc)
        rc = bnr_query_caps(render, &caps, &error);
    /* No lease callback is supplied: this is a memory-only check, and its
     * result cannot authorize bnr_device_open or a GPU submission. */
    if (!rc)
        rc = bq_plan_gate(&plan, &caps, caps.gtt_total, total, UINT64_C(400) << 20,
                          UINT64_C(64) << 20, NULL, NULL, &gate, &error);
    if (rc) {
        fprintf(stderr, "control plan: %s\n", error.message);
        return rc;
    }
    fprintf(stdout,
            "{\"schema_version\":1,\"provenance\":\"console-query\","
            "\"memory_plan_fits\":true,\"execution_authorized\":false,"
            "\"gpu_allocated\":false,\"gpu_dispatched\":false,\"inference_ready\":false,"
            "\"index_sha256\":\"%s\",\"control_bundle_sha256\":\"%s\","
            "\"memtotal_bytes\":%" PRIu64 ",\"gtt_usable_bytes\":%" PRIu64
            ",\"vram_usable_bytes\":%" PRIu64 ",\"active_cu_number\":%u,\"plan\":",
            BQ_CONTROL_INDEX_SHA256, BQ_CONTROL_BUNDLE_SHA256, total, caps.gtt_total,
            caps.vram_total, caps.active_cu);
    rc = bq_plan_json(stdout, &plan, &error);
    fputs("}\n", stdout);
    return rc || ferror(stdout) ? 20 : 0;
}
