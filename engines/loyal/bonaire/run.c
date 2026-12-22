/* SPDX-License-Identifier: GPL-3.0-only
 * One attended, boot-bound Pack of Pups session on a Linux Liverpool GPU.
 * The CPU owns verified sparse reads, index maintenance and greedy sampling. */
#define _POSIX_C_SOURCE 200809L
#include "executor.h"
#ifdef LOYAL_PAIR
#include "duo.h"
#include "draft_policy.h"
#include "branch.h"
#ifdef LOYAL_TENTATIVE
#define PAIR_BUILD "tentative"
#else
#define PAIR_BUILD "checkpoint"
#endif
#endif
#include "governor.h"
#include "hash.h"
#include "linux_vm_bundles.h"
#include "probes.h"
#include "profile.h"
#include "upload.h"
#include "visibility.h"
#include <inttypes.h>
#include <math.h>
#include <pthread.h>
#include <stdatomic.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

#define MIB (UINT64_C(1) << 20)
#define AGE UINT64_C(5000000000)
#define NODE "/dev/dri/renderD128"
#define VRAM (896 * MIB)
#define GTT UINT64_C(3623415808)
enum { VOCAB = 248320, MAX_OUTPUT = 64 };
struct owner {
    const char *path, *quarters;
    char boot[64], digest[65], checksum[65];
    atomic_uint_fast64_t issued;
    atomic_bool stopped, done, paused;
    uint64_t bounds[2], arena_bytes;
    bnr_device *dev;
    struct loyal_arena arena;
    loyal_bindings *bindings;
    bne_visibility *visibility;
    struct loyal_host *host;
    struct loyal_profile *profile;
    bne_session session;
    void *pool;
    unsigned positions, retention;
    pthread_mutex_t hold_lock;
    unsigned waiting;
    uint64_t hold_start, held_ns;
    /* Only the submitting thread performs direct checks. */
    uint64_t direct_ns, direct_reads;
    bool uploaded, repeat, placing, write_only;
#ifdef LOYAL_PAIR
    enum loyal_mode mode;
    const char *mode_name, *kernels;
    struct loyal_branch *branch;
    float *replay;
#endif
};
static int fail(bnr_error *e, int code, const char *msg) {
    if (e) {
        e->status = code;
        snprintf(e->message, sizeof e->message, "%s", msg);
    }
    return code;
}
static int expired(void *arg) {
    struct owner *o = arg;
    uint64_t issued = atomic_load(&o->issued), now = bnr_monotonic_ns();
    if (!issued || now < issued || now - issued > AGE)
        atomic_store(&o->stopped, true);
    return atomic_load(&o->stopped) ? BNR_GOVERNOR_STOP : 0;
}
static bool allowed(const bnr_lease *l, bool first) {
    return !l->idle_gap_ms && ((!l->level && l->prefill_chunk_limit == 64) ||
           (!first && l->level == 1 && l->prefill_chunk_limit == 16));
}
static int check(struct owner *o, bool first, uint64_t need) {
    bnr_lease l;
    bnr_telemetry t;
    if (bnr_lease_read(o->path, &l) || !allowed(&l, first) ||
        bnr_telemetry_read("/sys", "/proc", &t) || !t.ps4_valid || !t.k10_valid ||
        !t.fan_setpoint_valid || t.fan_setpoint_c != 80 || t.gpu_reset ||
        !(t.ps4_c > 0 && t.ps4_c < (first ? 72 : 82) && t.k10_c > 0 &&
          t.k10_c < (first ? 72 : 82)) ||
        t.mem_available < 432 * MIB + need ||
        bnr_lease_validate(&l, o->boot, bnr_monotonic_ns(), AGE) || (!first && expired(o))) {
        atomic_store(&o->stopped, true);
        return BNR_GOVERNOR_STOP;
    }
    atomic_store(&o->paused, l.level == 1);
    atomic_store(&o->issued, l.monotonic_ns);
    return 0;
}
static void *watch(void *arg) {
    struct owner *o = arg;
    while (!atomic_load(&o->done) && !check(o, false, 0))
        nanosleep(&(struct timespec){0, 200000000}, NULL);
    return NULL;
}
/* Count wall time with at least one blocked participant, even when
 * several reader threads pause together. This can overlap bank time. */
static void hold(struct owner *o, bool enter) {
    pthread_mutex_lock(&o->hold_lock);
    uint64_t now = bnr_monotonic_ns();
    if (enter) {
        if (!o->waiting++)
            o->hold_start = now;
    } else if (!o->waiting || !now || now < o->hold_start) {
        atomic_store(&o->stopped, true);
    } else if (!--o->waiting) {
        o->held_ns += now - o->hold_start;
    }
    pthread_mutex_unlock(&o->hold_lock);
}
/* A prompt input may still be waiting as its preceding group retires.
 * Sample wall time and the union of open and completed holds together,
 * otherwise a single pause could be charged entirely to the next group. */
static uint64_t timed_boundary(struct owner *o, uint64_t *held) {
    pthread_mutex_lock(&o->hold_lock);
    uint64_t now = bnr_monotonic_ns();
    if (!now || (o->waiting && (!o->hold_start || now < o->hold_start))) {
        atomic_store(&o->stopped, true);
        now = 0;
    }
    *held = o->held_ns + ((now && o->waiting) ? now - o->hold_start : 0);
    pthread_mutex_unlock(&o->hold_lock);
    return now;
}
/* Stop new work on a soft throttle. Only the independent watcher updates
 * sensor admission. Never block that thread or extend the lease ourselves. */
static int permit(struct owner *o, bool direct, bool submitting) {
    uint64_t start = 0;
    while (!expired(o)) {
        bool held = atomic_load(&o->paused);
        if (direct) {
            bnr_lease l;
            uint64_t begin = bnr_monotonic_ns();
            int rc = bnr_lease_read(o->path, &l);
            uint64_t end = bnr_monotonic_ns();
            if (!begin || end < begin)
                break;
            o->direct_ns += end - begin;
            ++o->direct_reads;
            if (rc || !allowed(&l, false) ||
                bnr_lease_validate(&l, o->boot, bnr_monotonic_ns(), AGE))
                break;
            held |= l.level == 1;
        }
        uint64_t now = bnr_monotonic_ns();
        if (!now || now < start || (start && now - start >= UINT64_C(90000000000)))
            break;
        if (!held) {
            if (start)
                hold(o, false);
            return expired(o);
        }
        if (!start) {
            start = now;
            hold(o, true);
        }
        /* Only credit completed requested sleep on the submitter. Keep all
         * wake-up latency, policy checks and interrupted sleeps in the cost. */
        if (!nanosleep(&(struct timespec){0, 100000000}, NULL) && submitting)
            o->arena.governor_sleep_ns += UINT64_C(100000000);
    }
    atomic_store(&o->stopped, true);
    if (start)
        hold(o, false);
    return BNR_GOVERNOR_STOP;
}
static int stop(void *arg) { return permit(arg, false, false); }
static int live_lease(void *arg) { return permit(arg, true, true); }
static int policy(void *arg, bne_submission_policy *p, bnr_error *e) {
    struct owner *o = arg;
    if (o->placing) {
        bnr_telemetry t;
        if (bnr_telemetry_read("/sys", "/proc", &t) ||
            t.mem_available < (432 + 256 + 256 + 8) * MIB)
            return fail(e, 40, "insufficient memory for next BO");
    }
    if (permit(o, false, true))
        return fail(e, 40, "governor no longer permits work");
    *p = (bne_submission_policy){0, 64, 0};
    return 0;
}
static int estimate(void *arg, const bne_call *c, uint64_t *ns, bnr_error *e) {
    struct owner *o = arg;
    if (strcmp(c->kernel->symbol, "checksum_u32") ||
        strcmp(c->kernel->bundle_sha256, BNR_DIAG_LINUX_BUNDLE_SHA256) || c->argument_count != 3 ||
        c->groups[0] != 64 || c->local[0] != 256 || c->arguments[2].kind != BNE_U32 ||
        !c->arguments[2].value.u32 || c->arguments[2].value.u32 > 256 * MIB / 4)
        return fail(e, 30, "unmeasured checksum geometry");
    uint32_t id = c->arguments[0].value.ref.buffer;
    if (id != BNE_VISIBILITY_SOURCE_GTT && id != BNE_VISIBILITY_SOURCE_VRAM)
        return fail(e, 30, "unknown checksum placement");
    *ns = o->bounds[id == BNE_VISIBILITY_SOURCE_VRAM];
    return *ns && *ns < 495000000 ? 0 : fail(e, 30, "missing checksum calibration");
}
static void digest(const void *p, size_t n, char out[65]) {
    uint8_t bytes[32];
    bnr_sha256 hash;
    bnr_sha256_init(&hash);
    bnr_sha256_update(&hash, p, n);
    bnr_sha256_final(&hash, bytes);
    bnr_sha256_hex(bytes, out);
}
static int calibrate(struct owner *o, const char *diag, bnr_error *e) {
    fputs("{\"stage\":\"clock\",", stdout);
    int rc = bnr_probe_timestamp_calibration(o->dev, stdout, e);
    printf(",\"status\":%d}\n", rc);
    if (rc)
        return rc;
    for (unsigned i = 0; i < 2; i++) {
        bnr_probe_timing t = {0};
        bnr_probe_options opt = {.bundle_path = diag,
                                 .proc_root = "/proc",
                                 .sys_root = "/sys",
                                 .target_bytes = 256 * MIB,
                                 .domain = i ? BNR_VRAM : BNR_GTT_USWC,
                                 .linux_vm = true,
                                 .timing_out = &t};
        printf("{\"stage\":\"%s\",", i ? "vram" : "gtt");
        rc = bnr_probe_capacity(o->dev, &opt, stdout, e);
        printf(",\"max_ns\":%" PRIu64 ",\"status\":%d}\n", t.max_wall_ns, rc);
        if (rc)
            return rc;
        if (!t.max_wall_ns || t.max_wall_ns >= 160000000)
            return fail(e, 30, "checksum calibration exceeds work cap");
        o->bounds[i] = t.max_wall_ns * 3 + 5000000;
    }
    *e = (bnr_error){0};
    digest(o->bounds, sizeof o->bounds, o->checksum);
    return 0;
}
static int qualify(void *arg, const struct loyal_execution *r, unsigned pos, bool head,
                   bnr_error *e) {
    struct owner *o = arg;
    (void)head;
    if (stop(o))
        return fail(e, 40, "expired lease");
    if (!o->uploaded || pos >= o->positions || r->arena != &o->arena ||
        r->arena->executor.device != o->dev || r->host != o->host || r->bindings != o->bindings ||
        r->session != &o->session || strcmp(o->digest, r->session->package_sha256) ||
        o->arena.vram_bytes != VRAM || o->arena.gtt_bytes != o->arena_bytes ||
        bnr_device_caps(o->dev)->mock || r->cost != loyal_profile_cost(o->profile))
        return fail(e, 10, "session identity or placement changed");
    return 0;
}
static uint64_t page(uint64_t n) {
    return (n + 4095) & ~UINT64_C(4095);
}
/* The write-only cache authenticates a pair of rows before publishing
 * offsets. Reserve its eight additional staging slots and metadata. */
static uint64_t host_extra(const struct owner *o) {
    return o->write_only ? 8 * MIB : 0;
}
static uint64_t branch_reserve(const struct owner *o) {
#ifdef LOYAL_PAIR
#ifdef LOYAL_TENTATIVE
    return o->mode == PREFIX_REPLAY ? loyal_branch_gtt_bytes() : 0;
#else
    return o->mode > BATCH ? loyal_branch_gtt_bytes() : 0;
#endif
#else
    (void)o;
    return 0;
#endif
}
static int plan(struct owner *o, unsigned slots, unsigned host, bnr_gate *g, bnr_error *e) {
    bnr_caps c = {0};
    int rc = bnr_query_caps(NODE, &c, e);
    if (rc)
        return rc;
    if (c.mock || c.pci_id != 0x9920 || c.active_cu != 17 || c.gfx_major != 7 ||
        c.gtt_total != GTT || c.vram_total != 1055588352 || c.visible_vram < VRAM)
        return fail(e, 10, "unexpected CUH-1003A memory map or identity");
    FILE *f = fopen("/proc/meminfo", "r");
    unsigned long long kb = 0;
    if (!f)
        return fail(e, 20, "no meminfo");
    int n = fscanf(f, "MemTotal: %llu kB", &kb);
    fclose(f);
    if (n != 1 || kb != 7090800)
        return fail(e, 10, "different RAM map");
    uint64_t bytes = loyal_bindings_code_bytes() + 20480;
    for (unsigned i = LG_SHARED; i <= LG_LAST; i++)
        bytes += page(loyal_graph_bytes(i, slots));
    o->arena_bytes = bytes - VRAM;
    *g = (bnr_gate){.expected_gtt_bytes = GTT,
                    .memtotal_bytes = kb * 1024,
                    .os_reserve_bytes = 432 * MIB,
                    .lease_check = live_lease,
                    .lease_userdata = o,
                    .placement_aware = true,
                    .gtt_package_bytes = o->arena_bytes + 8 * MIB + branch_reserve(o),
                    .vram_package_bytes = VRAM,
                    .vram_reserve_bytes = 64 * MIB,
                    .host_package_bytes = 256 * MIB + host_extra(o) + (uint64_t)host * LOYAL_SLOT_BYTES};
    g->package_bytes = g->gtt_package_bytes + VRAM + g->host_package_bytes;
    rc = bnr_check_ledger(&c, g, e);
    if (!rc)
        printf("{\"stage\":\"plan\",\"gpu_slots\":%u,\"host_slots\":%u,"
               "\"gtt\":%" PRIu64 ",\"vram\":%" PRIu64 ",\"host\":%" PRIu64
               #ifdef LOYAL_PAIR
               ",\"dispatch\":false%s,\"pair_build\":\"" PAIR_BUILD "\",\"mode\":\"%s\"}\n",
#else
               ",\"dispatch\":false%s}\n",
#endif
               slots, host, g->gtt_package_bytes, g->vram_package_bytes, g->host_package_bytes,
               o->write_only ? ",\"write_only\":true" : ""
#ifdef LOYAL_PAIR
               , o->mode_name
#endif
        );
    return rc;
}
/* Stable descending order, scanning every logit once for finiteness. */
static int top_five(const float *logits, unsigned n, uint32_t best[5]) {
    float scores[5] = {0};
    for (unsigned i = 0; i < n; i++) {
        float v = logits[i];
        if (!isfinite(v))
            return -1;
        if (i >= 5 && v <= scores[4])
            continue;
        unsigned j = i < 5 ? i : 4;
        while (j && scores[j - 1] < v) {
            scores[j] = scores[j - 1];
            best[j] = best[j - 1];
            j--;
        }
        scores[j] = v;
        best[j] = i;
    }
    return 0;
}
#ifdef LOYAL_PAIR
#include "generate_duo.inc"
#endif
static int generate(struct owner *o, const uint32_t *tokens, unsigned n, bnr_error *e) {
    struct loyal_execution run = {.arena = &o->arena,
                                  .host = o->host,
                                  .bindings = o->bindings,
                                  .session = &o->session,
                                  .cost = loyal_profile_cost(o->profile),
                                  .max_submission_ns = 500000000,
                                  .wait_timeout_ns = 2000000000,
                                  .qualify = qualify,
                                  .ctx = o};
    bne_executor *x = &o->arena.executor;
    x->measure_eop = true;
#ifdef LOYAL_PAIR
    if (o->mode != SCALAR) {
        if (branch_reserve(o)) {
            o->replay = malloc(sizeof(float)*VOCAB);
            if (!o->replay) return fail(e,20,"no branch comparison scratch");
            int rc = loyal_branch_open(&run, o->kernels, &o->branch, e);
            if (rc) return rc;
        }
        return generate_duo(o, &run, tokens, n, e);
    }
#endif
    uint32_t next = 0;
    for (unsigned pos = 0; pos < o->positions; pos++) {
        uint32_t input = pos < n ? tokens[pos] : next;
        bool head = pos + 1 >= n;
        uint64_t held, total;
        uint64_t before = timed_boundary(o, &held);
        if (!before) return fail(e, 20, "invalid position clock");
        uint64_t ticks = x->eop_ticks, submissions = x->eop_count;
        uint64_t direct = o->direct_ns, reads = o->direct_reads;
        uint64_t work = loyal_host_prefetch_ns(o->host);
        uint64_t wait = loyal_host_prefetch_wait_ns(o->host);
        struct loyal_timing t = {.clock_ns = bnr_monotonic_ns};
        run.timing = &t;
        /* Only the prompt has a known successor. During feedback the
         * current token's verified read can still overlap the plan walk. */
        if (loyal_host_prefetch(o->host, pos, input, pos + 1 < n ? &tokens[pos + 1] : NULL))
            return fail(e, stop(o) ? 40 : 10, "host input prefetch rejected");
        int rc = loyal_execute_one(&run, pos, input, head, e);
        if (rc) {
            loyal_host_poison(o->host);
            return rc;
        }
        if (stop(o))
            return fail(e, 40, "governor stopped during token");
        uint32_t best[5] = {0};
        const struct loyal_output *out = o->arena.buffers[LG_READ - 1].bo->cpu;
        uint64_t sample = bnr_monotonic_ns();
        if (head) {
            if (top_five(out->logits, VOCAB, best))
                return fail(e, 10, "nonfinite logits");
            next = best[0];
        }
        uint64_t after = timed_boundary(o, &total);
        if (after <= before || total < held || total - held > after - before)
            return fail(e, 20, "inconsistent position clocks");
        printf("{\"position\":%u,\"input\":%u,\"step_ns\":%" PRIu64 ",\"expert_bytes\":%" PRIu64
               ",\"page_bytes\":%" PRIu64 ",\"gpu_execution\":true,\"console_qualified\":false",
               pos, input, after - before, loyal_host_expert_bytes(o->host),
               loyal_host_page_bytes(o->host));
        printf(",\"gpu_ticks\":%" PRIu64 ",\"submissions\":%" PRIu64, x->eop_ticks - ticks,
               x->eop_count - submissions);
        printf(",\"plan_ns\":%" PRIu64 ",\"input_ns\":%" PRIu64 ",\"route_ns\":%" PRIu64
               ",\"finish_ns\":%" PRIu64 ",\"lease_ns\":%" PRIu64 ",\"lease_reads\":%" PRIu64
               ",\"sample_ns\":%" PRIu64,
               t.plan, t.input, t.route, t.finish, o->direct_ns - direct, o->direct_reads - reads,
               head ? after - sample : UINT64_C(0));
        printf(",\"prefetch_ns\":%" PRIu64 ",\"prefetch_wait_ns\":%" PRIu64,
               loyal_host_prefetch_ns(o->host) - work,
               loyal_host_prefetch_wait_ns(o->host) - wait);
        printf(",\"hold_ns\":%" PRIu64, total - held);
        const struct loyal_io_stats *st = loyal_host_bank_stats(o->host);
        printf(",\"bank_ns\":%" PRIu64, st->fetch_ns + st->verify_copy_ns + st->fused_ns);
        printf(",\"bank_batches\":%" PRIu64 ",\"singles\":%" PRIu64 ",\"doubles\":%" PRIu64
               ",\"quarter_jobs\":%" PRIu64 ",\"read_worker_ns\":%" PRIu64
               ",\"verify_worker_ns\":%" PRIu64 ",\"memo_hits\":%" PRIu64,
               st->batches, st->singles, st->doubles, st->quarter_jobs, st->read_worker_ns,
               st->verify_worker_ns, loyal_profile_hits(o->profile));
        const struct loyal_transfers *tr = loyal_host_transfers(o->host);
        if (tr)
            printf(",\"hits_gpu\":%" PRIu64 ",\"hits_host\":%" PRIu64 ",\"gpu_reads\":%" PRIu64
                   ",\"gpu_writes\":%" PRIu64,
                   tr->gpu_hit, tr->host_hit, tr->gpu_reads, tr->gpu_writes);
        if (head) {
            fputs(",\"top5\":[", stdout);
            for (unsigned j = 0; j < 5; j++)
                printf("%s%u", j ? "," : "", best[j]);
            fputs("],\"logits\":[", stdout);
            for (unsigned j = 0; j < 5; j++)
                printf("%s%.8g", j ? "," : "", out->logits[best[j]]);
            putchar(']');
        }
        puts("}");
        if (fflush(stdout) || ferror(stdout))
            return fail(e, 20, "output error");
    }
    return 0;
}
static int execute(struct owner *o, const bnr_gate *gate, const char *dir, const char *kernels,
                   unsigned slots, unsigned host, const uint32_t *tokens, unsigned n,
                   bnr_error *e) {
    char path[4096];
    int len = snprintf(path, sizeof path, "%s/trials/MODEL.sha256", dir);
    if (len < 0 || (size_t)len >= sizeof path || bnr_sha256_file(path, o->digest) ||
        strcmp(o->digest, "0525d3df55a5a22ee9f68cfd6a8df0be597e1aa1096bbb6dce44da3f868c1a11"))
        return fail(e, 10, "v2 model manifest mismatch");
    len = snprintf(path, sizeof path, "%s/diagnostic-linux-vm/kernels.bin", kernels);
    if (len < 0 || (size_t)len >= sizeof path)
        return fail(e, 20, "diagnostic path");
    int rc = bnr_device_open(NODE, gate, &o->dev, e);
    if (rc)
        return rc;
    uint64_t start = bnr_monotonic_ns();
    if ((rc = calibrate(o, path, e)))
        return rc;
    if ((rc = loyal_bindings_create(o->dev, kernels, &o->bindings, e)))
        return rc;
    struct loyal_arena *a = &o->arena;
    o->placing = true;
    if ((rc = loyal_arena_open(a, o->dev, o->bindings, slots, policy, o, e)))
        return rc;
    o->placing = false;
    if (a->gtt_bytes != o->arena_bytes || a->vram_bytes != VRAM)
        return fail(e, 10, "placement differs from plan");
    bne_cost_profile checksum = {o->checksum, estimate, o, 5000000};
    rc = bne_visibility_create_linux_vm(o->dev, path, policy, o, &checksum, &o->visibility, e);
    if (rc)
        return rc;
    puts("{\"stage\":\"upload\"}");
    uint8_t *small = NULL;
    rc = loyal_upload(a, dir, stop, o, &small, o->visibility, e);
    if (rc)
        return rc;
    const bne_visibility_receipt *v = bne_visibility_last_receipt(o->visibility);
    uint64_t bytes = 0, pieces = 0;
    for (unsigned i = LG_SHARED; i <= LG_HEAD; i++) {
        bytes += page(loyal_graph_bytes(i, 0));
        pieces += a->parts[i - 1];
    }
    if (!v || !v->gpu_verified || v->mock || v->fence_retained || v->pieces_verified != pieces ||
        v->bytes_verified != bytes) {
        free(small);
        return fail(e, 10, "incomplete GPU verification");
    }
    printf("{\"stage\":\"uploaded\",\"verified_pieces\":%" PRIu64 ",\"verified_bytes\":%" PRIu64
           ",\"elapsed_ns\":%" PRIu64 "}\n",
           pieces, bytes, bnr_monotonic_ns() - start);
    o->uploaded = true;
    /* Linux can recycle driver pool pages on BO allocation. Measure remaining
     * free memory after actual placement instead of assuming reuse. Keep
     * the full worst-case ledger, auxiliary budget and OS reserve. */
    bnr_telemetry t;
    uint64_t reserve = gate->os_reserve_bytes + 256 * MIB + 8 * MIB + host_extra(o) + branch_reserve(o);
    if (bnr_telemetry_read("/sys", "/proc", &t) || t.mem_available < reserve || stop(o)) {
        free(small);
        return fail(e, 40, "insufficient post-placement headroom");
    }
    uint64_t room = (t.mem_available - reserve) / LOYAL_SLOT_BYTES;
    if (room < host)
        host = (unsigned)room;
    /* Each layer intervenes once before the same ID can recur. A tiny
     * probationary pool would lose new slots before a second touch. */
    unsigned age = host >= 320 ? o->retention : 0;
    printf("{\"stage\":\"cache\",\"active_host_slots\":%u,\"retention\":%u,"
           "\"quarters\":%s,\"available_bytes\":%" PRIu64 "}\n",
           host, age, o->quarters ? "true" : "false", t.mem_available);
    size_t size = (size_t)host * LOYAL_SLOT_BYTES;
    if (size)
        o->pool = malloc(size);
    o->host = loyal_host_open(dir, small, loyal_graph_bytes(LG_SMALL, 0), a->experts,
                              a->parts[LG_EXPERTS - 1], o->pool, size, LOYAL_IO_RANDOM, stop, o);
    free(small);
    if (!o->host)
        return fail(e, stop(o) ? 40 : 10, "host cache or authenticated sparse input rejected");
    if (o->quarters && loyal_host_quarters(o->host, o->quarters))
        return fail(e, stop(o) ? 40 : 10, "quarter table rejected");
    if (o->write_only && !age)
        return fail(e, 40, "write-only cache requires a host working set");
    if (age && (o->write_only ? loyal_host_write_only(o->host, age)
                              : loyal_host_retention(o->host, age)))
        return fail(e, 10, "expert staging rejected");
    loyal_host_trace_first(o->host);
    if ((rc = bne_session_init(&o->session, o->digest, LOYAL_INDEX_CONTEXT,
                               sizeof(struct loyal_graph_state), e)))
        return rc;
    /* Keep checksum probes unchanged. Charge the private IB to the existing
     * auxiliary GTT budget, then measure on the actual inference path. */
    if ((rc = bnr_device_reserve_ib(o->dev, a->executor.ib.capacity_dw, e)))
        return rc;
    rc = loyal_profile_calibrate(&o->profile, a, o->bindings, o->positions, stdout, e);
    if (rc)
        return rc;
    printf("{\"stage\":\"ready\",\"elapsed_ns\":%" PRIu64 "}\n", bnr_monotonic_ns() - start);
    rc = generate(o, tokens, n, e);
    if (rc || !o->repeat)
        return rc;
    if (stop(o) || o->session.poisoned || o->session.in_flight || o->session.pending ||
        o->session.committed != o->positions)
        return fail(e, 10, "unretired sequence");
    uint64_t before = bnr_monotonic_ns();
    if ((rc = loyal_profile_reset_sequence(o->profile, e)))
        return rc;
    if (loyal_host_reset_sequence(o->host))
        return fail(e, 10, "host reset failed");
    if ((rc = bne_session_reset(&o->session, e)))
        return rc;
    printf("{\"stage\":\"warm\",\"reset_ns\":%" PRIu64 "}\n", bnr_monotonic_ns() - before);
    return generate(o, tokens, n, e);
}
static int close_owner(struct owner *o, bnr_error *e) {
    int rc = 0;
#ifdef LOYAL_PAIR
    if (o->branch) {
        rc = loyal_branch_retire(o->branch, UINT64_C(2000000000), e);
        if (!rc) rc = loyal_branch_close(o->branch, e);
        if (rc) return rc;
        o->branch = NULL;
    }
    free(o->replay);
#endif
    if (o->visibility)
        rc = bne_visibility_destroy(o->visibility, e);
    if (!rc && o->arena.count)
        rc = loyal_arena_close(&o->arena, e);
    if (!rc && o->bindings)
        rc = loyal_bindings_destroy(o->bindings, e);
    if (!rc && o->dev)
        rc = bnr_device_close(o->dev, e);
    if (rc)
        return rc;
    loyal_profile_free(o->profile);
    loyal_host_close(o->host);
    free(o->pool);
    return 0;
}
int main(int argc, char **argv) {
    setvbuf(stdout, NULL, _IOLBF, 0);
    bool dry = argc == 2 && !strcmp(argv[1], "plan");
    bool valid = argc == 7 || argc == 9 || argc == 10;
    bool repeat = valid && !strcmp(argv[1], "repeat");
#ifdef LOYAL_PAIR
    /* Keep scalar trials for isolated admission. Multi-position runs
     * need explicit paired mode and the joint cache policy. */
    const char *mode_name = dry ? "trial" : valid ? argv[1] : "";
    enum loyal_mode mode = SCALAR;
    if (!strcmp(mode_name,"batch")) mode=BATCH;
    if (!strcmp(mode_name,"lookup")) mode=LOOKUP;
    if (!strcmp(mode_name,"syntax")) mode=SYNTAX;
    if (!strcmp(mode_name,"reject")) mode=CHALLENGE;
    if (!strcmp(mode_name,"prefix")) mode=PREFIX_REPLAY;
    if ((mode==SCALAR && strcmp(mode_name,"trial")) ||
        (mode!=SCALAR && (argc!=10 || strcmp(argv[8],"write128")))) {
        fputs("usage: pair plan | trial PREPARED KERNELS LEASE ONE.u32 1 | (batch|lookup|syntax|reject|prefix) PREPARED KERNELS LEASE INPUT.u32 OUTPUT_COUNT HOST_SLOTS write128 QUARTER_TABLE\n", stderr);
        return 20;
    }
#else
    if (!dry && !repeat && (!valid || strcmp(argv[1], "trial"))) {
        fputs(
            "usage: pups-gpu plan | (trial|repeat) PREPARED KERNELS LEASE INPUT.u32 OUTPUT_COUNT [HOST_SLOTS (64|96|128|write128) [QUARTER_TABLE]]\n",
            stderr);
        return 20;
    }
#endif
    uint32_t tokens[LOYAL_INDEX_CONTEXT];
    unsigned n = 0, want = 1;
    if (!dry) {
        char *end = NULL;
        unsigned long parsed = strtoul(argv[6], &end, 10);
        if (!parsed || parsed > MAX_OUTPUT || *end)
            return 20;
        want = (unsigned)parsed;
        FILE *f = fopen(argv[5], "rb");
        if (!f)
            return 20;
        size_t bytes = fread(tokens, 1, sizeof tokens, f);
        bool valid = bytes && bytes % 4 == 0 && fgetc(f) == EOF && !ferror(f);
        fclose(f);
        n = bytes / 4;
        if (!valid || n + want - 1 > LOYAL_INDEX_CONTEXT)
            return 20;
        for (unsigned j = 0; j < n; j++)
            if (tokens[j] >= VOCAB)
                return 20;
    }
    struct owner o = {.repeat = repeat, .positions = dry ? 1 : n + want - 1,
                      .hold_lock = PTHREAD_MUTEX_INITIALIZER, .retention = 64};
#ifdef LOYAL_PAIR
    o.mode = mode;
    o.mode_name = mode_name;
    o.kernels = dry ? NULL : argv[3];
    if ((mode == SCALAR) != (o.positions == 1) || (mode == PREFIX_REPLAY && n < 2)) return 20;
#endif
    unsigned slots = o.positions == 1 ? 320 : 1958, host = o.positions == 1 ? 0 : 2048;
    if (argc >= 9) {
        if (o.positions == 1 ||
            (strcmp(argv[7], "2048") && strcmp(argv[7], "2304") && strcmp(argv[7], "2560")) ||
            (strcmp(argv[8], "64") && strcmp(argv[8], "96") && strcmp(argv[8], "128") &&
             strcmp(argv[8], "write128")))
            return 20;
        host = (unsigned)atoi(argv[7]);
        o.write_only = !strcmp(argv[8], "write128");
        o.retention = o.write_only ? 128 : (unsigned)atoi(argv[8]);
        if (argc == 10) o.quarters = argv[9];
    }
    bnr_gate g;
    bnr_error e = {0};
    int rc = plan(&o, slots, host, &g, &e);
    if (rc || dry)
        goto done;
    o.path = argv[4];
    if (bnr_boot_id("/proc", o.boot, sizeof o.boot) || check(&o, true, (256 + 256 + 8) * MIB)) {
        rc = fail(&e, 40, "missing fresh lease, cooldown, memory or sensors");
        goto done;
    }
    pthread_t thread;
    if (pthread_create(&thread, NULL, watch, &o))
        return 20;
    rc = execute(&o, &g, argv[2], argv[3], slots, host, tokens, n, &e);
    bnr_error cleanup = {0};
    if (close_owner(&o, &cleanup)) {
        fprintf(stderr, "GPU ownership retained: %s (%s)\n", cleanup.message, e.message);
        for (;;)
            pause();
    }
    atomic_store(&o.done, true);
    pthread_join(thread, NULL);
    if (!rc && expired(&o))
        rc = fail(&e, 40, "expired before completion");
done:
    pthread_mutex_destroy(&o.hold_lock);
    if (rc)
        fprintf(stderr, "Pup GPU status %d: %s\n", rc, e.message);
    return rc;
}
