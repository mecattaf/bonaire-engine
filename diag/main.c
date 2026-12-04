/* SPDX-License-Identifier: GPL-3.0-only */
#define _POSIX_C_SOURCE 200809L
#include "bonaire_device.h"
#include "bonaire_mock.h"
#include "governor.h"
#include "hash.h"
#include "pkrn.h"
#include "probes.h"
#include "selftest.h"
#include <ctype.h>
#include <errno.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/utsname.h>
#include <time.h>
#include <unistd.h>
#ifndef BNR_ENGINE_COMMIT
#define BNR_ENGINE_COMMIT ""
#endif
typedef struct {
    const char *probe, *out, *render, *sys, *proc, *bundle, *diag_bundle, *lease, *cuh,
        *southbridge, *firmware, *config;
    bool dry, linux_vm;
    uint64_t expected_gtt, memtotal, target_mib;
    unsigned rounds;
    enum bnr_domain domain;
    char hostname[256], cmdline[8192], kernel[256], runtime_hash[65], boot_id[64];
    char started_utc[32];
    uint64_t started_monotonic_ns;
    bnr_caps caps;
    bnr_bundle kernels;
} options;
static void quoted(FILE *f, const char *s) {
    if (!s) {
        fputs("null", f);
        return;
    }
    fputc('"', f);
    for (const unsigned char *p = (const unsigned char *)s; *p; ++p) {
        if (*p == '"' || *p == '\\') {
            fputc('\\', f);
            fputc(*p, f);
        } else if (*p < 32)
            fprintf(f, "\\u%04x", *p);
        else
            fputc(*p, f);
    }
    fputc('"', f);
}
static bool nonblank(const char *s) {
    if (!s)
        return false;
    for (; *s; ++s)
        if (!isspace((unsigned char)*s))
            return true;
    return false;
}
static int read_text(const char *path, char *out, size_t size) {
    FILE *f = fopen(path, "r");
    if (!f)
        return -1;
    int ok = fgets(out, (int)size, f) != NULL;
    fclose(f);
    if (!ok)
        return -1;
    out[strcspn(out, "\r\n")] = 0;
    return 0;
}
static uint64_t memory_total(const char *proc) {
    char path[1024], line[256];
    snprintf(path, sizeof(path), "%s/meminfo", proc);
    FILE *f = fopen(path, "r");
    if (!f)
        return 0;
    unsigned long long kb = 0;
    while (fgets(line, sizeof(line), f))
        if (sscanf(line, "MemTotal: %llu kB", &kb) == 1)
            break;
    fclose(f);
    return (uint64_t)kb * 1024;
}
static int path_for(char *dst, size_t n, const options *o, const char *name) {
    int len = snprintf(dst, n, "%s/%s", o->out, name);
    return len >= 0 && (size_t)len < n ? 0 : -1;
}
static int snapshot_meminfo(const options *o, const char *name) {
    char src[1200], dst[1200];
    snprintf(src, sizeof(src), "%s/meminfo", o->proc);
    if (path_for(dst, sizeof(dst), o, name))
        return -1;
    FILE *in = fopen(src, "r");
    if (!in)
        return -1;
    FILE *out = fopen(dst, "wx");
    if (!out) {
        fclose(in);
        return -1;
    }
    char bytes[4096];
    size_t n;
    int rc = 0;
    while ((n = fread(bytes, 1, sizeof(bytes), in)))
        if (fwrite(bytes, 1, n, out) != n) {
            rc = -1;
            break;
        }
    if (ferror(in) || ferror(out))
        rc = -1;
    if (fclose(in))
        rc = -1;
    if (fclose(out))
        rc = -1;
    return rc;
}
static int write_run(const options *o, int code, const char *verdict, const char *message) {
    char path[1200], tmp[1200];
    if (path_for(path, sizeof(path), o, "run.json") ||
        path_for(tmp, sizeof(tmp), o, "run.json.tmp"))
        return 20;
    FILE *f = fopen(tmp, "w");
    if (!f)
        return 20;
    fputs("{\n\"schema_version\":1,\"platform\":", f);
    quoted(f, o->dry ? "mock" : "linux");
    fputs(",\"provenance\":", f);
    quoted(f, o->dry ? "mock" : "console");
    bool passed = !o->dry && code == 0 && !strcmp(o->probe, "selftest") && nonblank(o->cuh) &&
                  nonblank(o->southbridge) && nonblank(o->firmware) && o->config &&
                  o->caps.active_cu && o->hostname[0] && o->cmdline[0] && o->kernel[0] &&
                  strlen(BNR_ENGINE_COMMIT) == 40;
    fprintf(f, ",\"dry_run\":%s,\"passed_gate\":%s,\"probe\":", o->dry ? "true" : "false",
            passed ? "true" : "false");
    quoted(f, o->probe);
    fputs(",\"started_utc\":", f);
    quoted(f, o->started_utc[0] ? o->started_utc : NULL);
    fprintf(f, ",\"started_monotonic_ns\":%" PRIu64, o->started_monotonic_ns);
    if (code >= 0)
        fprintf(f, ",\"finished_monotonic_ns\":%" PRIu64, bnr_monotonic_ns());
    fputs(",\"exit_code\":", f);
    if (code < 0)
        fputs("null", f);
    else
        fprintf(f, "%d", code);
    fputs(",\"gate_verdict\":", f);
    quoted(f, verdict);
    fputs(",\"message\":", f);
    quoted(f, message);
    fputs(",\"unit\":{\"hostname\":", f);
    quoted(f, o->hostname[0] ? o->hostname : NULL);
    fputs(",\"cuh_model\":", f);
    quoted(f, o->cuh);
    fputs(",\"southbridge\":", f);
    quoted(f, o->southbridge);
    fputs(",\"firmware\":", f);
    quoted(f, o->firmware);
    fputs(",\"active_cu_number\":", f);
    if (o->caps.active_cu)
        fprintf(f, "%u", o->caps.active_cu);
    else
        fputs("null", f);
    fputs(",\"boot_config\":", f);
    quoted(f, o->config);
    fputs(",\"cmdline\":", f);
    quoted(f, o->cmdline[0] ? o->cmdline : NULL);
    fputs(",\"kernel_release\":", f);
    quoted(f, o->kernel[0] ? o->kernel : NULL);
    fputs("},\"artifacts\":{\"engine_commit\":", f);
    quoted(f, strlen(BNR_ENGINE_COMMIT) == 40 ? BNR_ENGINE_COMMIT : NULL);
    fputs(",\"runtime_sha256\":", f);
    quoted(f, o->runtime_hash[0] ? o->runtime_hash : NULL);
    fputs(",\"kernels_sha256\":", f);
    quoted(f, o->kernels.sha256[0] ? o->kernels.sha256 : NULL);
    fputs(",\"text_sha256\":", f);
    quoted(f, o->kernels.text_sha256[0] ? o->kernels.text_sha256 : NULL);
    fputs(",\"model_package_hashes\":{},\"prompt_sha256\":null},\"settings\":{\"kv_codec\":null,"
          "\"context_cap\":null,\"mtp\":false,\"tokens_per_submission\":0,\"temperature\":0,"
          "\"seed\":1,\"linux_vm_descriptors\":",
          f);
    fputs(o->linux_vm ? "true}}\n" : "false}}\n", f);
    int fail = ferror(f);
    if (fflush(f) || fsync(fileno(f)))
        fail = 1;
    if (fclose(f))
        fail = 1;
    if (fail || rename(tmp, path))
        return 20;
    return 0;
}
static int callback(void *p) {
    options *o = p;
    bnr_lease l;
    if (!o->lease || bnr_lease_read(o->lease, &l))
        return 40;
    int rc = bnr_lease_validate(&l, o->boot_id, bnr_monotonic_ns(), UINT64_C(5000000000));
    if (rc)
        return rc;
    if (l.idle_gap_ms) {
        if (l.idle_gap_ms > 1000)
            return 40;
        struct timespec gap = {(time_t)(l.idle_gap_ms / 1000),
                               (long)(l.idle_gap_ms % 1000) * 1000000};
        while (nanosleep(&gap, &gap))
            if (errno != EINTR)
                return 40;
        if (bnr_lease_read(o->lease, &l))
            return 40;
        return bnr_lease_validate(&l, o->boot_id, bnr_monotonic_ns(), UINT64_C(5000000000));
    }
    return 0;
}
static int mock_lease(void *p) {
    (void)p;
    return 0;
}
static int identity(options *o, FILE *f, bnr_error *e) {
    bnr_telemetry t;
    bnr_telemetry_read(o->sys, o->proc, &t);
    int rc = bnr_query_caps(o->render, &o->caps, e);
    fprintf(f,
            "\"memtotal_bytes\":%" PRIu64 ",\"gtt_total_bytes\":%" PRIu64
            ",\"vram_total_bytes\":%" PRIu64
            ",\"active_cu_number\":%u,\"reported_timestamp_khz\":%u,\"eop_calibrated\":false,\"ps4_"
            "sensor_readable\":%s,\"k10_sensor_readable\":%s",
            o->memtotal, o->caps.gtt_total, o->caps.vram_total, o->caps.active_cu,
            o->caps.timestamp_khz, t.ps4_valid ? "true" : "false", t.k10_valid ? "true" : "false");
    if (rc)
        return rc;
    if (o->expected_gtt && o->expected_gtt != o->caps.gtt_total) {
        snprintf(e->message, sizeof(e->message), "GTT total differs from expected pages_limit");
        return 10;
    }
    if (o->config) {
        double expected_mib = !strcmp(o->config, "G") ? 7789.2 : 3883.2;
        double observed = (double)o->memtotal / (1024 * 1024);
        if (observed < expected_mib - 10 || observed > expected_mib + 10) {
            snprintf(e->message, sizeof(e->message), "MemTotal differs from map model");
            return 10;
        }
    }
    if (o->lease && o->expected_gtt && t.ps4_valid && t.k10_valid) {
        bnr_gate gate = {.expected_gtt_bytes = o->expected_gtt,
                         .memtotal_bytes = o->memtotal,
                         .os_reserve_bytes = BNR_DIAG_OS_RESERVE_BYTES,
                         .package_bytes = UINT64_C(8) << 20,
                         .lease_check = callback,
                         .lease_userdata = o};
        bnr_device *device = NULL;
        rc = bnr_device_open(o->render, &gate, &device, e);
        fputs(",\"timestamp_calibration\":{", f);
        if (!rc) {
            rc = bnr_probe_timestamp_calibration(device, f, e);
            bnr_error local = {0};
            int cleanup = bnr_device_close(device, &local);
            if (cleanup && !rc) {
                rc = cleanup;
                *e = local;
            }
        }
        fputc('}', f);
        if (rc)
            return rc;
    }
    snprintf(e->message, sizeof(e->message),
             "identity collected; A1 requires joined board/MTRR/PAT/AHCI boot evidence; EOP "
             "calibration additionally requires live lease and expected GTT");
    return 30;
}
static int dry_probe(options *o, FILE *f, bnr_error *e) {
    bnr_gate gate = {.expected_gtt_bytes = UINT64_C(1900544) * 4096,
                     .memtotal_bytes = UINT64_C(7789) << 20,
                     .os_reserve_bytes = BNR_DIAG_OS_RESERVE_BYTES,
                     .package_bytes = UINT64_C(8) << 20,
                     .lease_check = mock_lease};
    bnr_device *d = NULL;
    int rc = bnr_mock_open(NULL, &gate, &d, e);
    if (rc)
        return rc;
    o->caps = *bnr_device_caps(d);
    bnr_bo *b = NULL;
    rc = bnr_bo_alloc(d, 4096, 4096, BNR_GTT_USWC, BNR_WORKSPACE, &b, e);
    bool distinct = b && (uint64_t)(uintptr_t)b->cpu != b->gpu_va;
    fprintf(f,
            "\"backend\":\"mock\",\"cpu_gpu_addresses_differ\":%s,\"gpu_dispatched\":false,"
            "\"measured_values\":null",
            distinct ? "true" : "false");
    if (b) {
        int c = bnr_bo_free(b, e);
        if (!rc)
            rc = c;
    }
    int c = bnr_device_close(d, e);
    if (!rc)
        rc = c;
    return rc;
}
static void usage(void) {
    fputs("usage: bonaire-diag PROBE --out NEW_DIRECTORY [--dry-run] [--render-node PATH] "
          "[--kernels FILE] [--diag-kernels FILE] [--lease FILE] [--expected-gtt-bytes N] "
          "[--boot-config V|G] [--cuh-model NAME] [--southbridge NAME] [--firmware VERSION] "
          "[--target-mib N] [--rounds N] [--domain uswc|cached|vram]\nprobes: identity selftest "
          "clocks capacity coherence route dispatch submissions reset kernel-lab\n",
          stderr);
}
int main(int argc, char **argv) {
    options o = {.render = "/dev/dri/renderD128",
                 .sys = "/sys",
                 .proc = "/proc",
                 .target_mib = 64,
                 .rounds = 1000,
                 .domain = BNR_GTT_USWC};
    if (argc < 2 || !strcmp(argv[1], "--help")) {
        usage();
        return argc < 2 ? 20 : 0;
    }
    o.probe = argv[1];
    const char *probes[] = {"identity", "selftest", "clocks",      "capacity", "coherence",
                            "route",    "dispatch", "submissions", "reset",    "kernel-lab"};
    bool known = false;
    for (unsigned i = 0; i < sizeof(probes) / sizeof(probes[0]); ++i)
        if (!strcmp(o.probe, probes[i]))
            known = true;
    if (!known) {
        usage();
        return 20;
    }
    for (int i = 2; i < argc; ++i) {
        const char *a = argv[i];
        if (!strcmp(a, "--dry-run")) {
            o.dry = true;
            continue;
        }
        if (!strcmp(a, "--linux-vm")) {
            o.linux_vm = true;
            continue;
        }
        if (i + 1 >= argc) {
            usage();
            return 20;
        }
        const char *v = argv[++i];
        if (!strcmp(a, "--out"))
            o.out = v;
        else if (!strcmp(a, "--render-node"))
            o.render = v;
        else if (!strcmp(a, "--sys-root"))
            o.sys = v;
        else if (!strcmp(a, "--proc-root"))
            o.proc = v;
        else if (!strcmp(a, "--kernels"))
            o.bundle = v;
        else if (!strcmp(a, "--diag-kernels"))
            o.diag_bundle = v;
        else if (!strcmp(a, "--lease"))
            o.lease = v;
        else if (!strcmp(a, "--cuh-model"))
            o.cuh = v;
        else if (!strcmp(a, "--southbridge"))
            o.southbridge = v;
        else if (!strcmp(a, "--firmware"))
            o.firmware = v;
        else if (!strcmp(a, "--boot-config")) {
            if (strcmp(v, "V") && strcmp(v, "G"))
                return 20;
            o.config = v;
        } else if (!strcmp(a, "--expected-gtt-bytes")) {
            char *end;
            errno = 0;
            o.expected_gtt = strtoull(v, &end, 10);
            if (errno || *end || !o.expected_gtt || v[0] == '-')
                return 20;
        } else if (!strcmp(a, "--target-mib") || !strcmp(a, "--rounds")) {
            char *end;
            errno = 0;
            unsigned long n = strtoul(v, &end, 10);
            if (errno || *end || !n || v[0] == '-')
                return 20;
            if (!strcmp(a, "--rounds")) {
                if (n > 1000)
                    return 20;
                o.rounds = (unsigned)n;
            } else {
                if (n > 7066)
                    return 20;
                o.target_mib = n;
            }
        } else if (!strcmp(a, "--domain")) {
            if (!strcmp(v, "uswc"))
                o.domain = BNR_GTT_USWC;
            else if (!strcmp(v, "cached"))
                o.domain = BNR_GTT_CACHED;
            else if (!strcmp(v, "vram"))
                o.domain = BNR_VRAM;
            else
                return 20;
        } else {
            usage();
            return 20;
        }
    }
    if (!o.out || strlen(o.out) > 1000) {
        usage();
        return 20;
    }
    if (!o.dry && (strcmp(o.sys, "/sys") || strcmp(o.proc, "/proc"))) {
        fputs("alternate observation roots require --dry-run\n", stderr);
        return 20;
    }
    if (mkdir(o.out, 0700)) {
        perror("new output directory");
        return 20;
    }
    gethostname(o.hostname, sizeof(o.hostname) - 1);
    o.started_monotonic_ns = bnr_monotonic_ns();
    time_t now_utc = time(NULL);
    struct tm utc;
    if (now_utc != (time_t)-1 && gmtime_r(&now_utc, &utc))
        strftime(o.started_utc, sizeof(o.started_utc), "%Y-%m-%dT%H:%M:%SZ", &utc);
    struct utsname u;
    if (!uname(&u))
        snprintf(o.kernel, sizeof(o.kernel), "%s", u.release);
    char path[1200];
    snprintf(path, sizeof(path), "%s/cmdline", o.proc);
    read_text(path, o.cmdline, sizeof(o.cmdline));
    o.memtotal = memory_total(o.proc);
    bnr_boot_id(o.proc, o.boot_id, sizeof(o.boot_id));
    if (bnr_sha256_file("/proc/self/exe", o.runtime_hash)) {
        fputs("cannot hash diagnostic binary\n", stderr);
        return 20;
    }
    if (write_run(&o, -1, o.dry ? "dry_run" : "incomplete", "started; no gate passed"))
        return 20;
    if (snapshot_meminfo(&o, "meminfo.before")) {
        write_run(&o, 20, "infrastructure-error", "cannot capture meminfo.before");
        return 20;
    }
    path_for(path, sizeof(path), &o, "probe.json");
    FILE *f = fopen(path, "wx");
    if (!f)
        return 20;
    fputs("{\"schema_version\":1,\"probe\":", f);
    quoted(f, o.probe);
    fputs(",\"dry_run\":", f);
    fputs(o.dry ? "true," : "false,", f);
    bnr_error e = {0};
    int rc = 30;
    if (o.dry)
        rc = dry_probe(&o, f, &e);
    else if (!strcmp(o.probe, "identity"))
        rc = identity(&o, f, &e);
    else if (!strcmp(o.probe, "selftest")) {
        if (!o.bundle || !o.expected_gtt || !o.lease) {
            rc = 20;
            snprintf(e.message, sizeof(e.message),
                     "selftest requires pinned --kernels, --expected-gtt-bytes and a live --lease");
        } else if ((rc = bnr_bundle_load(o.bundle,
                                         o.linux_vm ? BNR_CONTROL_LINUX_BUNDLE_SHA256
                                                    : BNR_CONTROL_BUNDLE_SHA256,
                                         &o.kernels, &e)) == 0) {
            bnr_gate gate = {.expected_gtt_bytes = o.expected_gtt,
                             .memtotal_bytes = o.memtotal,
                             .os_reserve_bytes = BNR_DIAG_OS_RESERVE_BYTES,
                             .package_bytes = UINT64_C(8) << 20,
                             .lease_check = callback,
                             .lease_userdata = &o};
            bnr_device *d = NULL;
            rc = bnr_device_open(o.render, &gate, &d, &e);
            if (!rc) {
                o.caps = *bnr_device_caps(d);
                bnr_selftest_result r = {0};
                rc = bnr_selftest_run(d, &o.kernels, &r, &e);
                fprintf(f,
                        "\"checked_elements\":%" PRIu64 ",\"mismatches\":%" PRIu64
                        ",\"addresses_differ\":%s,\"chained_add_pass\":%s,\"rewrite_pass\":%s,"
                        "\"copy_pass\":%s,\"rmsnorm_pass\":%s,\"q4s_pass\":%s,",
                        r.checked_elements, r.mismatches, r.addresses_differ ? "true" : "false",
                        r.chained_add_pass ? "true" : "false", r.rewrite_pass ? "true" : "false",
                        r.copy_pass ? "true" : "false", r.rmsnorm_pass ? "true" : "false",
                        r.q4s_pass ? "true" : "false");
                bnr_error close_e = {0};
                int close = bnr_device_close(d, &close_e);
                if (close) {
                    fprintf(stderr, "device close: %s\n", close_e.message);
                    if (!rc) {
                        rc = close;
                        e = close_e;
                    }
                }
                if (!rc)
                    snprintf(e.message, sizeof(e.message),
                             "unchanged control copy, chained-add, rewrite, RMSNorm and Q4S "
                             "fixtures passed");
            }
        }
        fprintf(f, "\"selftest_complete\":%s", rc == 0 ? "true" : "false");
    } else if (!strcmp(o.probe, "capacity") || !strcmp(o.probe, "coherence") ||
               !strcmp(o.probe, "clocks")) {
        fputs("\"measurements\":{", f);
        if (!o.diag_bundle || !o.expected_gtt || !o.lease) {
            rc = 20;
            snprintf(
                e.message, sizeof(e.message),
                "GPU probe requires pinned --diag-kernels, --expected-gtt-bytes and live --lease");
        } else if ((rc = bnr_bundle_load(o.diag_bundle,
                                         o.linux_vm ? BNR_DIAG_LINUX_BUNDLE_SHA256
                                                    : BNR_DIAG_BUNDLE_SHA256,
                                         &o.kernels, &e)) == 0) {
            bnr_gate gate = {
                .expected_gtt_bytes = o.expected_gtt,
                .memtotal_bytes = o.memtotal,
                .os_reserve_bytes = BNR_DIAG_OS_RESERVE_BYTES,
                .package_bytes =
                    BNR_DIAG_CONTEXT_BUDGET_BYTES +
                    (!strcmp(o.probe, "capacity") ? o.target_mib * (UINT64_C(1) << 20) : 0),
                .lease_check = callback,
                .lease_userdata = &o};
            if (o.domain == BNR_VRAM && strcmp(o.probe, "clocks")) {
                gate.placement_aware = true;
                gate.gtt_package_bytes = BNR_DIAG_CONTEXT_BUDGET_BYTES;
                gate.vram_package_bytes = !strcmp(o.probe, "capacity")
                                              ? o.target_mib * (UINT64_C(1) << 20)
                                              : UINT64_C(1) << 20;
                gate.vram_reserve_bytes = UINT64_C(64) << 20;
                gate.package_bytes = gate.gtt_package_bytes + gate.vram_package_bytes;
            }
            bnr_device *d = NULL;
            rc = bnr_device_open(o.render, &gate, &d, &e);
            if (!rc) {
                o.caps = *bnr_device_caps(d);
                bnr_probe_options po = {.bundle_path = o.diag_bundle,
                                        .sys_root = o.sys,
                                        .proc_root = o.proc,
                                        .target_bytes = o.target_mib * (UINT64_C(1) << 20),
                                        .rounds = o.rounds,
                                        .domain = o.domain,
                                        .linux_vm = o.linux_vm};
                if (!strcmp(o.probe, "capacity"))
                    rc = bnr_probe_capacity(d, &po, f, &e);
                else if (!strcmp(o.probe, "coherence"))
                    rc = bnr_probe_coherence(d, &po, f, &e);
                else
                    rc = bnr_probe_clocks(d, &po, f, &e);
                bnr_error close_e = {0};
                int close = bnr_device_close(d, &close_e);
                if (close) {
                    fprintf(stderr, "device close: %s\n", close_e.message);
                    if (!rc) {
                        rc = close;
                        e = close_e;
                    }
                }
            }
        }
        fputc('}', f);
    } else {
        fputs("\"implemented\":false,\"gpu_dispatched\":false", f);
        snprintf(e.message, sizeof(e.message), "probe not implemented; no hardware work performed");
    }
    fputs(",\"exit_code\":", f);
    fprintf(f, "%d,\"message\":", rc);
    quoted(f, e.message);
    fputs("}\n", f);
    int write_error = ferror(f);
    if (fflush(f) || fsync(fileno(f)))
        write_error = 1;
    if (fclose(f))
        write_error = 1;
    if (write_error)
        rc = 20;
    const char *verdict = o.dry ? (rc ? "infrastructure-error" : "dry_run")
                                : (rc == 0    ? "probe_pass"
                                   : rc == 30 ? "unsupported"
                                   : rc == 40 ? "governor-stop"
                                   : rc == 10 ? "failed"
                                              : "infrastructure-error");
    if (snapshot_meminfo(&o, "meminfo.after")) {
        rc = 20;
        verdict = "infrastructure-error";
        snprintf(e.message, sizeof(e.message), "cannot capture meminfo.after");
    }
    if (write_run(&o, rc, verdict, e.message))
        rc = 20;
    bnr_bundle_free(&o.kernels);
    if (e.message[0])
        fprintf(stderr, "%s\n", e.message);
    return rc;
}
