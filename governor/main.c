/* SPDX-License-Identifier: GPL-3.0-only */
#define _POSIX_C_SOURCE 200809L
#include "governor.h"
#include <errno.h>
#include <inttypes.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

static volatile sig_atomic_t stopped;
static void stop_handler(int sig) {
    (void)sig;
    stopped = 1;
}
static void usage(void) {
    fputs("usage: bonaire-governor --lease FILE --telemetry FILE [--sys-root PATH] [--proc-root "
          "PATH] [--setpoint C] [--samples N]\n",
          stderr);
}
int main(int argc, char **argv) {
    const char *lease_path = NULL, *telemetry_path = NULL, *sys_root = "/sys", *proc_root = "/proc";
    double setpoint = 75;
    unsigned long samples = 0;
    for (int i = 1; i < argc; ++i) {
        if (!strcmp(argv[i], "--help")) {
            usage();
            return 0;
        }
        if (i + 1 >= argc) {
            usage();
            return 20;
        }
        const char *opt = argv[i], *v = argv[++i];
        if (!strcmp(opt, "--lease"))
            lease_path = v;
        else if (!strcmp(opt, "--telemetry"))
            telemetry_path = v;
        else if (!strcmp(opt, "--sys-root"))
            sys_root = v;
        else if (!strcmp(opt, "--proc-root"))
            proc_root = v;
        else if (!strcmp(opt, "--setpoint")) {
            char *end;
            errno = 0;
            setpoint = strtod(v, &end);
            if (errno || *end || !(setpoint >= 40 && setpoint <= 90))
                return 20;
        } else if (!strcmp(opt, "--samples")) {
            char *end;
            errno = 0;
            samples = strtoul(v, &end, 10);
            if (errno || *end || !samples || v[0] == '-')
                return 20;
        } else {
            usage();
            return 20;
        }
    }
    if (!lease_path || !telemetry_path) {
        usage();
        return 20;
    }
    bnr_lease lease = {0};
    if (bnr_boot_id(proc_root, lease.boot_id, sizeof(lease.boot_id))) {
        fputs("cannot identify current boot; no lease issued\n", stderr);
        return 20;
    }
    FILE *log = fopen(telemetry_path, "wx");
    if (!log) {
        perror("telemetry file");
        return 20;
    }
    fputs("monotonic_ns,ps4_c,k10_c,governor_level,mem_available_bytes,gtt_used_bytes,vram_used_"
          "bytes,dying_cgroups\n",
          log);
    bnr_governor g;
    bnr_governor_init(&g, setpoint);
    signal(SIGINT, stop_handler);
    signal(SIGTERM, stop_handler);
    unsigned long count = 0;
    int exit_code = 0;
    while (!stopped && (!samples || count < samples)) {
        bnr_telemetry t;
        bnr_telemetry_read(sys_root, proc_root, &t);
        bnr_governor_action a = bnr_governor_step(&g, &t);
        lease.monotonic_ns = bnr_monotonic_ns();
        lease.level = a.level;
        lease.prefill_chunk_limit = a.prefill_chunk_limit;
        lease.idle_gap_ms = a.idle_gap_ms;
        char ps4[32] = "", k10[32] = "";
        if (t.ps4_valid)
            snprintf(ps4, sizeof(ps4), "%.3f", t.ps4_c);
        if (t.k10_valid)
            snprintf(k10, sizeof(k10), "%.3f", t.k10_c);
        if (fprintf(log, "%" PRIu64 ",%s,%s,%u,%" PRIu64 ",%" PRIu64 ",%" PRIu64 ",%" PRIu64 "\n",
                    lease.monotonic_ns, ps4, k10, a.level, t.mem_available, t.gtt_used, t.vram_used,
                    t.dying_cgroups) < 0 ||
            fflush(log) || bnr_lease_write(lease_path, &lease)) {
            fputs("telemetry/lease write failed; submissions must stop\n", stderr);
            exit_code = 20;
            break;
        }
        if (a.level >= 3)
            exit_code = 40;
        ++count;
        if (samples && count >= samples)
            break;
        struct timespec delay = {1, 0};
        while (nanosleep(&delay, &delay) && errno == EINTR && !stopped) {
        }
    }
    /* Explicit revocation also covers normal operator termination. */
    lease.monotonic_ns = bnr_monotonic_ns();
    lease.level = 4;
    if (bnr_lease_write(lease_path, &lease))
        exit_code = 20;
    if (fclose(log))
        exit_code = 20;
    return exit_code;
}
