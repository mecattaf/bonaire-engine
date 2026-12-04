/* SPDX-License-Identifier: GPL-3.0-only */
#include "probes.h"
#include "governor.h"
#include "pkrn.h"
#include <ctype.h>
#include <errno.h>
#include <inttypes.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#define MIB UINT64_C(1048576)
typedef struct {
    bnr_device *device;
    bnr_bundle bundle;
    bnr_bo *code, *args, *readback;
} context;
typedef struct {
    uint64_t ticks, wall_ns;
} timing;
static int fail(bnr_error *e, int code, const char *message) {
    e->status = code;
    snprintf(e->message, sizeof(e->message), "%s", message);
    return code;
}
static void put64(void *p, unsigned offset, uint64_t v) {
    memcpy((char *)p + offset, &v, 8);
}
static void put32(void *p, unsigned offset, uint32_t v) {
    memcpy((char *)p + offset, &v, 4);
}
static uint64_t get64(const void *p, unsigned offset) {
    uint64_t v;
    memcpy(&v, (const char *)p + offset, 8);
    return v;
}
static int close_context(context *c, bnr_error *e) {
    bnr_bo *buffers[] = {c->readback, c->args, c->code};
    int result = 0;
    for (unsigned i = 0; i < 3; ++i)
        if (buffers[i]) {
            bnr_error local = {0};
            int rc = bnr_bo_free(buffers[i], &local);
            if (rc) {
                fprintf(stderr, "diagnostic cleanup: %s\n", local.message);
                if (!result) {
                    result = rc;
                    *e = local;
                }
            }
        }
    bnr_bundle_free(&c->bundle);
    return result;
}
static int open_context(bnr_device *d, const char *path, bool linux_vm, context *c, bnr_error *e) {
    memset(c, 0, sizeof(*c));
    c->device = d;
    int rc = bnr_bundle_load(path, linux_vm ? BNR_DIAG_LINUX_BUNDLE_SHA256 : BNR_DIAG_BUNDLE_SHA256,
                             &c->bundle, e);
    if (rc)
        return rc;
    rc = bnr_bo_alloc(d, c->bundle.text_bytes, 4096, BNR_GTT_USWC, BNR_CODE, &c->code, e);
    if (rc)
        goto failed;
    rc = bnr_bo_alloc(d, 4096, 4096, BNR_GTT_USWC, BNR_KERNARGS, &c->args, e);
    if (rc)
        goto failed;
    rc = bnr_bo_alloc(d, 4096, 4096, BNR_GTT_CACHED, BNR_READBACK, &c->readback, e);
    if (rc)
        goto failed;
    memcpy(c->code->cpu, c->bundle.text, c->bundle.text_bytes);
    return 0;
failed: {
    bnr_error cleanup = {0};
    int c_rc = close_context(c, &cleanup);
    if (c_rc)
        fprintf(stderr, "diagnostic initialization cleanup: %s\n", cleanup.message);
}
    return rc;
}
static int launch(context *c, const char *symbol, uint32_t arg_bytes, uint32_t local_x,
                  uint32_t groups_x, bnr_bo *data, timing *time, bnr_error *e) {
    uint32_t local[3] = {local_x, 1, 1}, groups[3] = {groups_x, 1, 1}, words[256];
    bnr_kernel k;
    int rc = bnr_bundle_kernel(&c->bundle, symbol, c->code->gpu_va, arg_bytes, local, &k, e);
    if (rc)
        return rc;
    memset(c->readback->cpu, 0, 32);
    bnr_pm4 ib;
    bnr_pm4_init(&ib, words, 256);
    rc = bnr_pm4_begin(&ib, c->readback->gpu_va, e);
    if (rc)
        return rc;
    rc = bnr_pm4_dispatch(&ib, &k, c->args->gpu_va, groups, e);
    if (rc)
        return rc;
    rc = bnr_pm4_finish(&ib, c->readback->gpu_va + 8, c->readback->gpu_va + 16, 0xb04a1e01, e);
    if (rc)
        return rc;
    bnr_bo *resources[] = {c->code, c->args, c->readback, data};
    size_t count = data ? 4 : 3;
    bnr_fence f = {0};
    bnr_cpu_write_complete();
    uint64_t start = bnr_monotonic_ns();
    rc = bnr_submit(c->device, &ib, resources, count, 0, UINT64_C(500000000), &f, e);
    if (rc)
        return rc;
    rc = bnr_wait(c->device, &f, UINT64_C(2000000000), e);
    uint64_t end = bnr_monotonic_ns();
    if (f.complete) {
        bnr_error release = {0};
        int c_rc = bnr_fence_release(c->device, &f, &release);
        if (c_rc) {
            fprintf(stderr, "diagnostic fence release: %s\n", release.message);
            if (!rc) {
                rc = c_rc;
                *e = release;
            }
        }
    }
    if (rc)
        return rc;
    bnr_cpu_read_begin();
    uint32_t label;
    memcpy(&label, (char *)c->readback->cpu + 16, 4);
    if (label != 0xb04a1e01)
        return fail(e, 10, "GPU completion label differs from submitted value");
    uint64_t a = get64(c->readback->cpu, 0), b = get64(c->readback->cpu, 8);
    if (b <= a)
        return fail(e, 10, "EOP timestamps are missing or non-monotonic");
    if (time)
        *time = (timing){b - a, end - start};
    return 0;
}
static uint32_t pattern(uint32_t seed, uint32_t index) {
    return seed ^ (index * 0x9e3779b9u);
}
static uint32_t checksum_mix(uint32_t value, uint32_t index) {
    value ^= index * 0x85ebca6bu;
    value ^= value >> 16;
    value *= 0x7feb352du;
    value ^= value >> 15;
    value *= 0x846ca68bu;
    value ^= value >> 16;
    return value;
}
static uint32_t rotate(uint32_t value, uint32_t index) {
    unsigned shift = index & 31;
    return (value << shift) | (value >> ((32 - shift) & 31));
}
int bnr_probe_capacity_headroom(const char *proc_root, enum bnr_domain domain,
                                uint64_t pending_bytes, uint64_t *available, bnr_error *e) {
    if (!proc_root || !available ||
        (domain != BNR_GTT_USWC && domain != BNR_GTT_CACHED && domain != BNR_VRAM))
        return fail(e, 20, "invalid capacity headroom inputs");
    *available = 0;
    uint64_t backing = domain == BNR_VRAM ? 0 : pending_bytes;
    const uint64_t reserve = BNR_DIAG_OS_RESERVE_BYTES + BNR_DIAG_CONTEXT_BUDGET_BYTES;
    if (backing > UINT64_MAX - reserve)
        return fail(e, 20, "capacity backing plus reserve overflows");
    char path[1200], line[256];
    int written = snprintf(path, sizeof(path), "%s/meminfo", proc_root);
    if (written < 0 || (size_t)written >= sizeof(path))
        return fail(e, 20, "capacity meminfo path is too long");
    FILE *f = fopen(path, "r");
    if (!f)
        return fail(e, 20, "capacity requires readable MemAvailable before allocation/touch");
    bool found = false, malformed = false;
    while (fgets(line, sizeof(line), f)) {
        if (strncmp(line, "MemAvailable:", 13))
            continue;
        if (found) {
            malformed = true;
            break;
        }
        char *number = line + 13, *end;
        while (*number == ' ' || *number == '\t')
            ++number;
        if (!isdigit((unsigned char)*number)) {
            malformed = true;
            break;
        }
        errno = 0;
        unsigned long long kb = strtoull(number, &end, 10);
        if (errno || end == number || kb > UINT64_MAX / 1024) {
            malformed = true;
            break;
        }
        while (*end == ' ' || *end == '\t')
            ++end;
        if (strncmp(end, "kB", 2)) {
            malformed = true;
            break;
        }
        end += 2;
        while (isspace((unsigned char)*end))
            ++end;
        if (*end) {
            malformed = true;
            break;
        }
        *available = (uint64_t)kb * 1024;
        found = true;
    }
    if (ferror(f))
        malformed = true;
    if (fclose(f))
        malformed = true;
    if (!found || malformed)
        return fail(e, 20, "capacity requires one valid MemAvailable value in kB");
    if (*available < backing + reserve)
        return fail(e, 10, "MemAvailable below pending system backing plus diagnostic reserve");
    return 0;
}
/* Calibrate timestamps without a shader. Differences between successive EOP
 * endpoints span a CPU idle interval; fixed ioctl/fence overhead largely
 * cancels. This can precede the unchanged-kernel execution gate. */
int bnr_probe_timestamp_calibration(bnr_device *d, FILE *out, bnr_error *e) {
    bnr_bo *readback = NULL;
    int rc = bnr_bo_alloc(d, 4096, 4096, BNR_GTT_CACHED, BNR_READBACK, &readback, e);
    if (rc)
        return rc;
    const long gaps[4] = {0, 20000000, 50000000, 100000000};
    uint64_t stamps[4] = {0}, wall[4] = {0};
    unsigned complete = 0;
    for (unsigned i = 0; i < 4; ++i) {
        if (gaps[i]) {
            struct timespec gap = {0, gaps[i]};
            while (nanosleep(&gap, &gap))
                if (errno != EINTR) {
                    rc = fail(e, 20, "timestamp calibration CPU interval failed");
                    goto measured;
                }
        }
        memset(readback->cpu, 0, 32);
        uint32_t words[128];
        bnr_pm4 ib;
        bnr_pm4_init(&ib, words, 128);
        rc = bnr_pm4_begin(&ib, readback->gpu_va, e);
        if (rc)
            break;
        rc = bnr_pm4_finish(&ib, readback->gpu_va + 8, readback->gpu_va + 16, i + 1, e);
        if (rc)
            break;
        bnr_fence fence = {0};
        bnr_bo *resources[] = {readback};
        bnr_cpu_write_complete();
        rc = bnr_submit(d, &ib, resources, 1, 0, UINT64_C(1000000), &fence, e);
        if (rc)
            break;
        rc = bnr_wait(d, &fence, UINT64_C(2000000000), e);
        wall[i] = bnr_monotonic_ns();
        if (fence.complete) {
            bnr_error local = {0};
            int cleanup = bnr_fence_release(d, &fence, &local);
            if (cleanup && !rc) {
                rc = cleanup;
                *e = local;
            }
        }
        if (rc)
            break;
        bnr_cpu_read_begin();
        stamps[i] = get64(readback->cpu, 8);
        uint32_t label;
        memcpy(&label, (char *)readback->cpu + 16, 4);
        if (!stamps[i] || label != i + 1) {
            rc = fail(e, 10, "timestamp calibration EOP endpoint missing");
            break;
        }
        ++complete;
    }
measured:
    fprintf(out, "\"samples_completed\":%u,\"samples\":[", complete);
    for (unsigned i = 0; i < complete; ++i)
        fprintf(out, "%s{\"eop_ticks\":%" PRIu64 ",\"monotonic_ns\":%" PRIu64 "}", i ? "," : "",
                stamps[i], wall[i]);
    fputs("],\"interval_hz\":[", out);
    bool valid = complete == 4;
    for (unsigned i = 1; i < complete; ++i) {
        double hz = 0;
        if (stamps[i] > stamps[i - 1] && wall[i] > wall[i - 1])
            hz = (double)(stamps[i] - stamps[i - 1]) * 1e9 / (wall[i] - wall[i - 1]);
        if (!isfinite(hz) || fabs(hz / 1e8 - 1) > 0.03)
            valid = false;
        fprintf(out, "%s%.6f", i == 1 ? "" : ",", hz);
    }
    fprintf(out, "],\"eop_100mhz_calibrated\":%s", valid ? "true" : "false");
    bnr_error cleanup = {0};
    int c_rc = bnr_bo_free(readback, &cleanup);
    if (c_rc && !rc) {
        rc = c_rc;
        *e = cleanup;
    }
    if (!rc && !valid)
        rc = fail(e, 10, "EOP tick calibration differs from predeclared 100MHz range");
    return rc;
}
static int checksum(context *c, bnr_bo *source, uint32_t sum, uint32_t x, timing *t, bnr_error *e) {
    memset(c->args->cpu, 0, 64);
    put64(c->args->cpu, 0, source->gpu_va);
    put64(c->args->cpu, 8, c->readback->gpu_va + 256);
    put32(c->args->cpu, 16, (uint32_t)(source->size / 4));
    memset((char *)c->readback->cpu + 256, 0xff, 512);
    int rc = launch(c, "checksum_u32", 20, 256, 64, source, t, e);
    if (rc)
        return rc;
    uint32_t actual_sum = 0, actual_x = 0, *values = (uint32_t *)((char *)c->readback->cpu + 256);
    for (unsigned i = 0; i < 64; ++i) {
        actual_sum += values[i * 2];
        actual_x ^= values[i * 2 + 1];
    }
    if (actual_sum != sum || actual_x != x)
        return fail(e, 10, "GPU mix-sum32-xor32-v1 checksum differs from CPU pattern");
    return 0;
}
int bnr_probe_capacity(bnr_device *d, const bnr_probe_options *o, FILE *out, bnr_error *e) {
    context c = {0};
    bool context_open = false;
    int rc = 0;
    bnr_bo *buffers[32] = {0};
    unsigned count = 0;
    uint64_t remaining = o->target_bytes, allocated = 0, minimum_available = UINT64_MAX;
    unsigned checked = 0;
    if (!remaining || remaining > UINT64_C(7066) * MIB) {
        rc = fail(e, 20, "capacity target must be in (0, 7066 MiB]");
        goto done;
    }
    uint64_t available = 0;
    /* Reject before even the diagnostic code/argument/readback BOs. Snapshot
     * checks cannot reserve pages against unrelated processes; re-read them
     * at every allocation/touch boundary as well. */
    rc = bnr_probe_capacity_headroom(o->proc_root, o->domain, (remaining + 4095) & ~UINT64_C(4095),
                                     &available, e);
    if (available < minimum_available)
        minimum_available = available;
    if (rc)
        goto done;
    rc = open_context(d, o->bundle_path, o->linux_vm, &c, e);
    if (rc)
        goto done;
    context_open = true;
    /* Allocate every destination before writing any data. */
    while (remaining) {
        uint64_t bytes = remaining > 256 * MIB ? 256 * MIB : remaining;
        if (count == 32) {
            rc = fail(e, 20, "capacity buffer count exceeds policy");
            goto done;
        }
        rc = bnr_probe_capacity_headroom(o->proc_root, o->domain,
                                         (remaining + 4095) & ~UINT64_C(4095), &available, e);
        if (available < minimum_available)
            minimum_available = available;
        if (rc)
            goto done;
        rc = bnr_bo_alloc(d, bytes, 4096, o->domain, BNR_WORKSPACE, &buffers[count], e);
        if (rc)
            goto done;
        allocated += buffers[count]->size;
        remaining = remaining > buffers[count]->size ? remaining - buffers[count]->size : 0;
        ++count;
    }
    for (unsigned j = 0; j < count; ++j) {
        rc = bnr_probe_capacity_headroom(o->proc_root, o->domain, 0, &available, e);
        if (available < minimum_available)
            minimum_available = available;
        if (rc)
            goto done;
        bnr_telemetry telemetry;
        bnr_telemetry_read(o->sys_root, o->proc_root, &telemetry);
        if (telemetry.mem_available < minimum_available)
            minimum_available = telemetry.mem_available;
        if (telemetry.mem_available < 128 * MIB) {
            rc = fail(e, 10, "MemAvailable below capacity free floor");
            goto done;
        }
        uint32_t seed = 0x13579bdfu + j, *p = buffers[j]->cpu, sum = 0, x = 0,
                 n = (uint32_t)(buffers[j]->size / 4);
        for (uint32_t i = 0; i < n; ++i) {
            uint32_t value = pattern(seed, i);
            p[i] = value;
            uint32_t mixed = checksum_mix(value, i);
            sum += mixed;
            x ^= rotate(mixed, i);
        }
        timing t;
        rc = checksum(&c, buffers[j], sum, x, &t, e);
        if (rc)
            goto done;
        if (o->timing_out) {
            if (t.ticks > o->timing_out->max_gpu_ticks)
                o->timing_out->max_gpu_ticks = t.ticks;
            if (t.wall_ns > o->timing_out->max_wall_ns)
                o->timing_out->max_wall_ns = t.wall_ns;
        }
        ++checked;
    }
    {
        bnr_telemetry telemetry;
        bnr_telemetry_read(o->sys_root, o->proc_root, &telemetry);
        if (telemetry.mem_available < minimum_available)
            minimum_available = telemetry.mem_available;
        if (telemetry.mem_available < 128 * MIB)
            rc = fail(e, 10, "MemAvailable below floor at high water");
    }
done:
    fprintf(out,
            "\"target_bytes\":%" PRIu64 ",\"allocated_bytes\":%" PRIu64
            ",\"checked_bos\":%u,\"total_bos\":%u,\"minimum_mem_available_bytes\":%" PRIu64
            ",\"os_reserve_bytes\":%" PRIu64 ",\"context_budget_bytes\":%" PRIu64
            ",\"checksum_algorithm\":\"mix-sum32-xor32-v1\",\"background_load_qualified\":false,"
            "\"ttm_swapout_observation\":null",
            o->target_bytes, allocated, checked, count,
            minimum_available == UINT64_MAX ? 0 : minimum_available, BNR_DIAG_OS_RESERVE_BYTES,
            BNR_DIAG_CONTEXT_BUDGET_BYTES);
    for (unsigned j = 0; j < count; ++j) {
        bnr_error local = {0};
        int cleanup = bnr_bo_free(buffers[j], &local);
        if (cleanup) {
            fprintf(stderr, "capacity BO retained: %s\n", local.message);
            if (!rc) {
                rc = cleanup;
                *e = local;
            }
        }
    }
    if (context_open) {
        bnr_error local = {0};
        int cleanup = close_context(&c, &local);
        if (cleanup && !rc) {
            rc = cleanup;
            *e = local;
        }
    }
    if (!rc) {
        snprintf(e->message, sizeof(e->message),
                 "allocation, CPU touch and GPU checksum passed; A3 background-load and kernel-log "
                 "evidence remains external");
    }
    return rc;
}
int bnr_probe_coherence(bnr_device *d, const bnr_probe_options *o, FILE *out, bnr_error *e) {
    context c;
    int rc = open_context(d, o->bundle_path, o->linux_vm, &c, e);
    if (rc)
        return rc;
    bnr_bo *data = NULL;
    unsigned complete = 0;
    uint64_t mismatches = 0;
    if (!o->rounds || o->rounds > 1000) {
        rc = fail(e, 20, "coherence rounds must be in [1,1000]");
        goto done;
    }
    rc = bnr_bo_alloc(d, MIB, 4096, o->domain,
                      o->domain == BNR_GTT_CACHED ? BNR_READBACK : BNR_WORKSPACE, &data, e);
    if (rc)
        goto done;
    uint32_t *p = data->cpu, n = (uint32_t)(data->size / 4);
    for (unsigned round = 0; round < o->rounds; ++round) {
        uint32_t seed = 0x5a00ab00u + round, salt = seed * 0x85ebca6bu;
        for (uint32_t i = 0; i < n; ++i)
            p[i] = pattern(seed, i);
        memset(c.args->cpu, 0, 64);
        put64(c.args->cpu, 0, data->gpu_va);
        put32(c.args->cpu, 8, n);
        put32(c.args->cpu, 12, salt);
        rc = launch(&c, "xor_u32", 16, 256, (n + 255) / 256, data, NULL, e);
        if (rc)
            break;
        for (uint32_t i = 0; i < n; ++i)
            mismatches += p[i] != (pattern(seed, i) ^ (salt + i * 0x9e3779b9u));
        ++complete;
        if (mismatches) {
            rc = fail(e, 10, "CPU-write GPU-XOR CPU-read mismatch");
            break;
        }
    }
done:
    fprintf(out,
            "\"rounds_requested\":%u,\"rounds_completed\":%u,\"mismatches\":%" PRIu64
            ",\"bo_domain\":%u,\"flush_sequence\":\"sfence; initial ACQUIRE_MEM; "
            "CS_PARTIAL_FLUSH+ACQUIRE_MEM; EOP writeback/invalidate; DRM fence; "
            "mfence+lfence\",\"minimal_flush_sequence_qualified\":false",
            o->rounds, complete, mismatches, o->domain);
    if (data) {
        bnr_error local = {0};
        int cleanup = bnr_bo_free(data, &local);
        if (cleanup && !rc) {
            rc = cleanup;
            *e = local;
        }
    }
    {
        bnr_error local = {0};
        int cleanup = close_context(&c, &local);
        if (cleanup && !rc) {
            rc = cleanup;
            *e = local;
        }
    }
    return rc;
}
int bnr_probe_clocks(bnr_device *d, const bnr_probe_options *o, FILE *out, bnr_error *e) {
    context c;
    int rc = open_context(d, o->bundle_path, o->linux_vm, &c, e);
    if (rc)
        return rc;
    const uint32_t loops[3] = {32768, 65536, 131072};
    timing measured[3] = {{0}};
    uint64_t counters[3] = {0};
    unsigned complete = 0;
    for (unsigned i = 0; i < 3; ++i) {
        memset(c.args->cpu, 0, 64);
        put64(c.args->cpu, 0, c.readback->gpu_va + 256);
        put32(c.args->cpu, 8, loops[i]);
        rc = launch(&c, "clock_chain", 12, 64, 1, NULL, &measured[i], e);
        if (rc)
            break;
        uint64_t a = get64(c.readback->cpu, 256), b = get64(c.readback->cpu, 264),
                 value = get64(c.readback->cpu, 272);
        if (b <= a || value != (uint64_t)loops[i] * 64) {
            rc = fail(e, 10, "dependent VALU probe output/counter mismatch");
            break;
        }
        counters[i] = b - a;
        ++complete;
        if (i == 0 && measured[i].wall_ns > UINT64_C(250000000)) {
            rc = fail(
                e, 10,
                "pilot clock probe exceeded conservative work envelope; larger probes skipped");
            break;
        }
    }
    double tick_hz = 0, sclk_mhz = 0, chain_mhz = 0;
    if (!rc && complete == 3) {
        if (measured[2].wall_ns <= measured[0].wall_ns || measured[2].ticks <= measured[0].ticks ||
            counters[2] <= counters[0])
            rc = fail(e, 10, "clock calibration has non-monotonic deltas");
        else {
            tick_hz = (double)(measured[2].ticks - measured[0].ticks) * 1e9 /
                      (measured[2].wall_ns - measured[0].wall_ns);
            /* Sea Islands ISA S_MEMTIME counts shader-core cycles. Use its
             * slope against EOP, then cross-check the independent dependent-
             * add latency estimate; never equate these two clock domains. */
            sclk_mhz = (double)(counters[2] - counters[0]) * tick_hz /
                       (double)(measured[2].ticks - measured[0].ticks) / 1e6;
            chain_mhz = (double)(loops[2] - loops[0]) * 64 * 4 * tick_hz /
                        (double)(measured[2].ticks - measured[0].ticks) / 1e6;
            if (!isfinite(tick_hz) || fabs(tick_hz / 1e8 - 1) > 0.03 || !isfinite(sclk_mhz) ||
                fabs(sclk_mhz / 800 - 1) > 0.03 || !isfinite(chain_mhz) ||
                fabs(chain_mhz / 800 - 1) > 0.03)
                rc = fail(e, 10, "EOP calibration or SCLK cross-check outside predeclared range");
        }
    }
    fprintf(out,
            "\"cases_completed\":%u,\"eop_hz_candidate\":%.6f,\"sclk_counter_mhz_candidate\":%.6f,"
            "\"sclk_chain_mhz_candidate\":%.6f,\"mclk_qualified\":false,\"timings\":[",
            complete, tick_hz, sclk_mhz, chain_mhz);
    for (unsigned i = 0; i < complete; ++i)
        fprintf(out,
                "%s{\"loops\":%u,\"dependent_adds\":%u,\"eop_ticks\":%" PRIu64
                ",\"wall_ns\":%" PRIu64 ",\"s_memtime_ticks\":%" PRIu64 "}",
                i ? "," : "", loops[i], loops[i] * 64, measured[i].ticks, measured[i].wall_ns,
                counters[i]);
    fputc(']', out);
    {
        bnr_error local = {0};
        int cleanup = close_context(&c, &local);
        if (cleanup && !rc) {
            rc = cleanup;
            *e = local;
        }
    }
    if (!rc) {
        rc = 30;
        snprintf(e->message, sizeof(e->message),
                 "SCLK/counter candidates collected; console validation and MCLK route cross-check "
                 "remain required");
    }
    return rc;
}
