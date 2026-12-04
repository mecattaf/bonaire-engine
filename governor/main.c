/* SPDX-License-Identifier: GPL-3.0-only */
#define _POSIX_C_SOURCE 200809L
#include "governor.h"
#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/file.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>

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
static int lock_lease(const char *lease_path) {
    char path[1200];
    int n = snprintf(path, sizeof(path), "%s.lock", lease_path);
    if (n < 0 || (size_t)n >= sizeof(path))
        return -1;
    /* A stable lock inode survives atomic lease replacement. Never unlink it:
     * flock releases ownership on process exit, including SIGKILL. */
    int fd = open(path, O_CREAT | O_RDWR | O_CLOEXEC | O_NOFOLLOW, 0600);
    if (fd < 0)
        return -1;
    struct stat st;
    if (fstat(fd, &st) || !S_ISREG(st.st_mode) || st.st_uid != geteuid() ||
        (st.st_mode & 0022) || flock(fd, LOCK_EX | LOCK_NB)) {
        close(fd);
        return -1;
    }
    return fd;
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
            if (errno || *end || !(setpoint >= 40 && setpoint <= 85))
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
    int lease_lock = lock_lease(lease_path);
    if (lease_lock < 0) {
        fputs("cannot acquire exclusive lease ownership; existing governor/unsafe lock, no lease issued\n",
              stderr);
        return 20;
    }
    /* Once ownership is ours, revoke a predecessor's still-fresh lease before
     * any further startup operation can fail. A competing producer that did
     * not get the lock never reaches this write. */
    lease.monotonic_ns = bnr_monotonic_ns();
    lease.level = 4;
    if (bnr_lease_write(lease_path, &lease)) {
        fputs("cannot revoke previous lease; no submissions authorized\n", stderr);
        close(lease_lock);
        return 20;
    }
    FILE *log = fopen(telemetry_path, "wx");
    if (!log) {
        perror("telemetry file");
        close(lease_lock);
        return 20;
    }
    fputs("monotonic_ns,ps4_c,k10_c,governor_level,mem_available_bytes,gtt_used_bytes,vram_used_"
          "bytes,dying_cgroups,fan_setpoint_c\n",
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
        char ps4[32] = "", k10[32] = "", fan[32] = "";
        if (t.ps4_valid)
            snprintf(ps4, sizeof(ps4), "%.3f", t.ps4_c);
        if (t.k10_valid)
            snprintf(k10, sizeof(k10), "%.3f", t.k10_c);
        if (t.fan_setpoint_valid)
            snprintf(fan, sizeof(fan), "%.3f", t.fan_setpoint_c);
        if (fprintf(log, "%" PRIu64 ",%s,%s,%u,%" PRIu64 ",%" PRIu64 ",%" PRIu64 ",%" PRIu64 ",%s\n",
                    lease.monotonic_ns, ps4, k10, a.level, t.mem_available, t.gtt_used, t.vram_used,
                    t.dying_cgroups, fan) < 0 ||
            fflush(log) || fsync(fileno(log)) || bnr_lease_write(lease_path, &lease)) {
            fputs("telemetry/lease write failed; submissions must stop\n", stderr);
            exit_code = 20;
            break;
        }
        if (a.level >= 3)
            exit_code = 40;
        if (a.level == 4) {
            fputs("governor latched: invalid or changed fan target, policy or clock; inspect telemetry\n",
                  stderr);
            break;
        }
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
    close(lease_lock);
    return exit_code;
}
