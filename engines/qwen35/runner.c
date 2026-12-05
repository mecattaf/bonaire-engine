/* SPDX-License-Identifier: GPL-3.0-only */
#define _POSIX_C_SOURCE 200809L
#include "runner.h"
#include "governor.h"
#include "hash.h"
#include "package.h"
#include "pkrn.h"
#include "probes.h"
#include "tokenizer.h"
#include "visibility.h"
#include <errno.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>

#define MIB (UINT64_C(1) << 20)
#define WEIGHTS_SHA "3c06c19a93a00648c8032fa751324d6964ca84e4a19e08dcc62895391fef4bed"
#define TOKENIZER_SHA "e6bea74cc5bd47274e5913dce70b147d8bf945a1be92064ed3eed7abe23e3715"
typedef struct {
    const char *index, *weights, *bundle, *manifest, *diag, *lease, *prompt, *tokenizer, *cost,
        *out, *render, *mtp_index, *mtp_weights, *verification_component;
    uint64_t expected_gtt, weight_vram, gtt_cost, vram_cost;
    uint32_t cap, max_new, prefill_batch, prefill_idle_ms;
    char boot[64];
    bnr_caps caps;
    bne_visibility *visibility;
    FILE *pieces;
    bool source_inputs;
} arguments;

static int fail(bnr_error *e, int code, const char *text) {
    e->status = code;
    snprintf(e->message, sizeof(e->message), "%s", text);
    return code;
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
    return (uint64_t)kb * 1024;
}
static int lease_check(void *userdata) {
    arguments *a = userdata;
    bnr_lease l;
    if (bnr_lease_read(a->lease, &l))
        return 40;
    return bnr_lease_validate(&l, a->boot, bnr_monotonic_ns(), UINT64_C(5000000000));
}
static int policy(void *userdata, bne_submission_policy *p, bnr_error *e) {
    arguments *a = userdata;
    bnr_lease l;
    if (lease_check(a) || bnr_lease_read(a->lease, &l))
        return fail(e, 40, "fresh native governor lease required");
    *p = (bne_submission_policy){l.level, l.prefill_chunk_limit, l.idle_gap_ms};
    return 0;
}
static FILE *result_file(const arguments *a, const char *name) {
    char path[1200];
    int n = snprintf(path, sizeof(path), "%s/%s", a->out, name);
    return n > 0 && (size_t)n < sizeof(path) ? fopen(path, "wx") : NULL;
}
static int close_result(FILE *f) {
    int rc = ferror(f);
    if (fflush(f) || fsync(fileno(f)))
        rc = 1;
    if (fclose(f))
        rc = 1;
    return rc ? 20 : 0;
}
static int cost(void *userdata, const bne_call *call, uint64_t *ns, bnr_error *e) {
    arguments *a = userdata;
    if (strcmp(call->kernel->symbol, "checksum_u32") ||
        strcmp(call->kernel->bundle_sha256, BNR_DIAG_LINUX_BUNDLE_SHA256) ||
        call->argument_count != 3 || call->groups[0] != 64 || call->local[0] != 256 ||
        call->arguments[2].kind != BNE_U32 || !call->arguments[2].value.u32 ||
        call->arguments[2].value.u32 > 256 * MIB / 4)
        return fail(e, 30, "checksum geometry is outside measured profile");
    uint32_t id = call->arguments[0].value.ref.buffer;
    if (id == BNE_VISIBILITY_SOURCE_GTT)
        *ns = a->gtt_cost;
    else if (id == BNE_VISIBILITY_SOURCE_VRAM)
        *ns = a->vram_cost;
    else
        return fail(e, 30, "checksum placement is outside measured profile");
    return *ns && *ns < UINT64_C(495000000) ? 0
                                            : fail(e, 30, "checksum bound missing or too large");
}
static int verify_piece(void *userdata, bnr_bo *bo, const bne_piece_receipt *expected,
                        bnr_error *e) {
    arguments *a = userdata;
    int rc = bne_visibility_verify(a->visibility, bo, expected, e);
    const bne_visibility_receipt *r = bne_visibility_last_receipt(a->visibility);
    fprintf(a->pieces,
            "{\"component\":\"%s\",\"file_offset\":%" PRIu64 ",\"bytes\":%" PRIu64
            ",\"sha256\":\"%s\",\"domain\":%u,\"gpu_verified\":%s,\"status\":%d}\n",
            a->verification_component ? a->verification_component : "control",
            expected->file_offset, expected->bytes, expected->sha256, (unsigned)bo->domain,
            r && r->gpu_verified ? "true" : "false", rc);
    if (fflush(a->pieces) || ferror(a->pieces))
        return fail(e, 20, "weight visibility receipt write failed");
    return rc;
}
static int calibrate(arguments *a, bnr_error *e) {
    for (unsigned domain = 0; domain < 2; ++domain) {
        bnr_gate gate = {.expected_gtt_bytes = a->expected_gtt,
                         .memtotal_bytes = memtotal(),
                         .os_reserve_bytes = 400 * MIB,
                         .package_bytes = 288 * MIB,
                         .lease_check = lease_check,
                         .lease_userdata = a};
        if (domain) {
            gate.placement_aware = true;
            gate.gtt_package_bytes = 32 * MIB;
            gate.vram_package_bytes = 256 * MIB;
            gate.vram_reserve_bytes = 64 * MIB;
        }
        bnr_device *d = NULL;
        int rc = bnr_device_open(a->render, &gate, &d, e);
        if (rc)
            return rc;
        if (!domain) {
            FILE *f = result_file(a, "eop.json");
            if (!f)
                return fail(e, 20, "cannot create EOP receipt");
            fputc('{', f);
            rc = bnr_probe_timestamp_calibration(d, f, e);
            fputs("}\n", f);
            if (close_result(f) && !rc)
                rc = 20;
        }
        bnr_probe_timing timing = {0};
        bnr_probe_options options = {.bundle_path = a->diag,
                                     .proc_root = "/proc",
                                     .sys_root = "/sys",
                                     .target_bytes = 256 * MIB,
                                     .domain = domain ? BNR_VRAM : BNR_GTT_USWC,
                                     .linux_vm = true,
                                     .timing_out = &timing};
        FILE *f = result_file(a, domain ? "vram.json" : "gtt.json");
        if (!f && !rc)
            rc = fail(e, 20, "cannot create checksum calibration receipt");
        if (f) {
            fputc('{', f);
            if (!rc)
                rc = bnr_probe_capacity(d, &options, f, e);
            fprintf(f,
                    ",\"max_gpu_ticks\":%" PRIu64 ",\"max_wall_ns\":%" PRIu64 ",\"status\":%d}\n",
                    timing.max_gpu_ticks, timing.max_wall_ns, rc);
            if (close_result(f) && !rc)
                rc = 20;
        }
        bnr_error cleanup = {0};
        int closed = bnr_device_close(d, &cleanup);
        if (closed) {
            fprintf(stderr, "calibration device retained: %s\n", cleanup.message);
            for (;;)
                pause();
        }
        if (rc)
            return rc;
        if (!timing.max_wall_ns || timing.max_wall_ns >= UINT64_C(160000000))
            return fail(e, 30, "measured checksum cost cannot establish a sub-500ms bound");
        uint64_t bound = timing.max_wall_ns * 3 + UINT64_C(5000000);
        if (domain)
            a->vram_cost = bound;
        else
            a->gtt_cost = bound;
    }
    FILE *f = result_file(a, "checksum.cost");
    if (!f)
        return fail(e, 20, "cannot create checksum profile");
    fprintf(f, "BCOST1 %s %" PRIu64 " %" PRIu64 " %u %u %" PRIu64 " %" PRIu64 "\n", a->boot,
            a->caps.gtt_total, a->caps.vram_total, a->caps.pci_id, a->caps.active_cu, a->gtt_cost,
            a->vram_cost);
    return close_result(f);
}
static int load_cost(arguments *a, char hash[65], bnr_error *e) {
    FILE *f = fopen(a->cost, "r");
    if (!f)
        return fail(e, 20, "cannot open measured checksum profile");
    char magic[16], boot[64], extra;
    uint64_t gtt, vram;
    unsigned pci, cu;
    int n = fscanf(f, "%15s %63s %" SCNu64 " %" SCNu64 " %u %u %" SCNu64 " %" SCNu64 " %c", magic,
                   boot, &gtt, &vram, &pci, &cu, &a->gtt_cost, &a->vram_cost, &extra);
    fclose(f);
    if (n != 8 || strcmp(magic, "BCOST1") || strcmp(boot, a->boot) || gtt != a->caps.gtt_total ||
        vram != a->caps.vram_total || pci != a->caps.pci_id || cu != a->caps.active_cu ||
        !a->gtt_cost || !a->vram_cost || a->gtt_cost >= UINT64_C(495000000) ||
        a->vram_cost >= UINT64_C(495000000))
        return fail(e, 30, "checksum profile does not match this boot/device/map or work cap");
    return bnr_sha256_file(a->cost, hash) ? fail(e, 20, "cannot hash checksum profile") : 0;
}
static void *read_bounded(const char *path, size_t limit, size_t *bytes) {
    FILE *f = fopen(path, "rb");
    if (!f)
        return NULL;
    struct stat st;
    if (fstat(fileno(f), &st) || !S_ISREG(st.st_mode) || st.st_size <= 0 ||
        (uint64_t)st.st_size > limit) {
        fclose(f);
        return NULL;
    }
    *bytes = (size_t)st.st_size;
    void *p = malloc(*bytes);
    if (!p || fread(p, 1, *bytes, f) != *bytes) {
        free(p);
        p = NULL;
    }
    fclose(f);
    return p;
}
static int emit_token(const Tokenizer *tokenizer, uint32_t token, FILE *tokens, FILE *text,
                      bnr_error *e) {
    if (token >= tokenizer->n_vocab)
        return fail(e, 10, "generated token is outside pinned tokenizer");
    if (tokenizer->special[token] &&
        ((tokenizer->raw_len[token] == 10 && !memcmp(tokenizer->raw[token], "<|im_end|>", 10)) ||
         (tokenizer->raw_len[token] == 13 && !memcmp(tokenizer->raw[token], "<|endoftext|>", 13))))
        return 1;
    if (fwrite(&token, 4, 1, tokens) != 1)
        return fail(e, 20, "cannot write generated token");
    const uint8_t *piece = NULL;
    int length = tok_piece(tokenizer, token, &piece);
    if (length > 0 &&
        (fwrite(piece, 1, (size_t)length, text) != (size_t)length ||
         fwrite(piece, 1, (size_t)length, stdout) != (size_t)length || fflush(stdout)))
        return fail(e, 20, "cannot write decoded token text");
    return 0;
}
static int run(arguments *a, bnr_error *e) {
    char profile_sha[65], tokenizer_sha[65];
    int rc = load_cost(a, profile_sha, e);
    if (rc)
        return rc;
    if (bnr_sha256_file(a->tokenizer, tokenizer_sha) || strcmp(tokenizer_sha, TOKENIZER_SHA))
        return fail(e, 10, "control tokenizer differs from pinned Garlic asset");
    size_t prompt_bytes = 0, tokenizer_bytes = 0;
    uint32_t *prompt = read_bounded(a->prompt, (size_t)a->cap * 4, &prompt_bytes);
    unsigned char *tokenizer_data = read_bounded(a->tokenizer, 32 * MIB, &tokenizer_bytes);
    Tokenizer tokenizer = {0};
    if (!prompt || prompt_bytes % 4 || prompt_bytes / 4 + a->max_new > a->cap || !tokenizer_data ||
        tok_load(&tokenizer, tokenizer_data, tokenizer_bytes))
        return fail(e, 10, "bounded prompt/tokenizer cannot be loaded");
    bq_descriptor descriptor;
    bq_package_plan plan;
    bq_package_options options = {.context_cap = a->cap,
                                  .prefill_rows = 32,
                                  .weight_domain = BNR_GTT_USWC,
                                  .working_domain = BNR_GTT_USWC,
                                  .weight_vram_bytes = a->weight_vram,
                                  .linux_vm = true,
                                  .mtp_index_path = a->mtp_index};
    bnr_gate gate;
    rc = bq_read_control_index(a->index, &descriptor, e);
    if (!rc)
        rc = bq_plan_control(&descriptor, &options, &plan, e);
    if (!rc)
        rc = bq_plan_gate(&plan, &a->caps, a->expected_gtt, memtotal(), 400 * MIB, 64 * MIB,
                          lease_check, a, &gate, e);
    if (rc)
        return rc;
    bnr_device *device = NULL;
    bq_package *package = NULL;
    bne_cost_profile profile = {
        .sha256 = profile_sha, .estimate = cost, .userdata = a, .submission_overhead_ns = 5000000};
    a->pieces = result_file(a, "weight-visibility.jsonl");
    FILE *steps = result_file(a, "steps.jsonl"), *tokens = result_file(a, "tokens.u32"),
         *text = result_file(a, "response.txt");
    if (!a->pieces || !steps || !tokens || !text)
        return fail(e, 20, "cannot create model run evidence");
    uint64_t load_start = bnr_monotonic_ns();
    rc = bnr_device_open(a->render, &gate, &device, e);
    if (!rc)
        rc = bq_package_allocate(device, a->index, a->bundle, a->manifest, &options, policy, a,
                                 &package, e);
    if (!rc)
        rc =
            bne_visibility_create_linux_vm(device, a->diag, policy, a, &profile, &a->visibility, e);
    if (!rc)
        rc = bq_package_load(package, a->weights, WEIGHTS_SHA, verify_piece, a, e);
    if (!rc && a->mtp_index) {
        a->verification_component = "mtp";
        rc = bq_package_load_mtp(package, a->mtp_weights, verify_piece, a, e);
    }
    if (!rc)
        rc = bq_package_linux_trial_inputs(package, e);
    uint64_t loaded = bnr_monotonic_ns(), prefill_start = loaded, decode_start = 0, decode_end = 0;
    unsigned prompt_count = (unsigned)(prompt_bytes / 4), produced = 0, decode_steps = 0;
    uint32_t next = 0, position = 0;
    if (!rc)
        fprintf(stderr, "Pinned 9B weights loaded and GPU-verified; starting %u-token prompt.\n",
                prompt_count);
    for (unsigned i = 0; !rc && i < prompt_count;) {
        uint32_t count = prompt_count - i;
        if (count > a->prefill_batch)
            count = a->prefill_batch;
        if (count < 4)
            count = 1;
        uint64_t before = bnr_monotonic_ns();
        if (count == 1)
            rc = bq_package_decode_linux_trial(package, prompt[i], position, 0, 1,
                                               UINT64_C(500000000), &next, e);
        else
            rc = bq_package_prefill_linux_trial(package, prompt + i, count, position, 0, 1,
                                                UINT64_C(500000000), &next, e);
        uint64_t gpu_ticks = bq_package_last_gpu_ticks(package);
        if (!rc && (!gpu_ticks || gpu_ticks > UINT64_C(50000000)))
            rc =
                fail(e, 30, "prefill exceeded calibrated 500ms GPU work cap or omitted timestamps");
        fprintf(steps,
                "{\"phase\":\"%s\",\"position\":%u,\"count\":%u,\"next\":%u,"
                "\"wall_ns\":%" PRIu64 ",\"gpu_ticks\":%" PRIu64 ",\"status\":%d}\n",
                a->mtp_index ? "prefill-mtp-rows"
                             : (count == 1 ? "prefill-scalar" : "prefill-batch"),
                position, count, next, bnr_monotonic_ns() - before, gpu_ticks, rc);
        fflush(steps);
        if (!rc) {
            position += count;
            i += count;
            struct timespec delay = {(time_t)(a->prefill_idle_ms / 1000),
                                     (long)(a->prefill_idle_ms % 1000) * 1000000};
            while (nanosleep(&delay, &delay))
                if (errno != EINTR) {
                    rc = fail(e, 20, "prefill pacing failed");
                    break;
                }
        }
    }
    uint64_t prefilled = bnr_monotonic_ns();
    bool output_stop = false;
    while (!rc && !output_stop && produced < a->max_new) {
        uint32_t token = next;
        int emitted = emit_token(&tokenizer, token, tokens, text, e);
        if (emitted == 1)
            break;
        if (emitted) {
            rc = emitted;
            break;
        }
        ++produced;
        if (produced == a->max_new)
            break;
        uint64_t before = bnr_monotonic_ns();
        if (!decode_start)
            decode_start = before;
        if (a->mtp_index) {
            bq_mtp_step_receipt cycle;
            rc = bq_package_mtp_step_linux_trial(package, token, position, 0, 1,
                                                 a->max_new - produced, UINT64_C(500000000), &cycle,
                                                 e);
            decode_end = bnr_monotonic_ns();
            if (!rc) {
                position += cycle.committed;
                decode_steps += cycle.committed;
                next = cycle.next_token;
                for (uint32_t i = 0; !rc && i < cycle.accepted; ++i) {
                    emitted = emit_token(&tokenizer, cycle.accepted_tokens[i], tokens, text, e);
                    if (emitted == 1) {
                        output_stop = true;
                        break;
                    }
                    if (emitted)
                        rc = emitted;
                    else
                        ++produced;
                }
            }
            fprintf(steps,
                    "{\"phase\":\"mtp-cycle\",\"position\":%u,\"proposed\":%u,"
                    "\"accepted\":%u,\"committed\":%u,\"next\":%u,\"wall_ns\":%" PRIu64
                    ",\"gpu_ticks\":%" PRIu64 ",\"status\":%d}\n",
                    position, cycle.proposed, cycle.accepted, cycle.committed, next,
                    decode_end - before, cycle.gpu_ticks, rc);
        } else {
            rc = bq_package_decode_linux_trial(package, token, position, 0, 1, UINT64_C(500000000),
                                               &next, e);
            uint64_t gpu_ticks = bq_package_last_gpu_ticks(package);
            if (!rc && (!gpu_ticks || gpu_ticks > UINT64_C(50000000)))
                rc = fail(e, 30,
                          "decode exceeded calibrated 500ms GPU work cap or omitted timestamps");
            decode_end = bnr_monotonic_ns();
            if (!rc) {
                ++decode_steps;
                ++position;
            }
            fprintf(steps,
                    "{\"phase\":\"decode\",\"position\":%u,\"next\":%u,"
                    "\"wall_ns\":%" PRIu64 ",\"gpu_ticks\":%" PRIu64 ",\"status\":%d}\n",
                    position ? position - 1 : 0, next, decode_end - before, gpu_ticks, rc);
        }
        fflush(steps);
    }
    FILE *summary = result_file(a, "run.json");
    if (summary) {
        const bne_load_receipt *r = package ? bq_package_load_receipt(package) : NULL;
        const bne_load_receipt *mr = package ? bq_package_mtp_load_receipt(package) : NULL;
        fprintf(
            summary,
            "{\"schema_version\":1,\"platform\":\"ps4-linux\","
            "\"model\":\"garlic-qwen35-9b-q4s\",\"console_qualified\":false,"
            "\"orbis_input_parity\":false,\"input_origin\":\"linux-source-formula-and-donor-"
            "default-swar\","
            "\"mtp\":%s,\"context_cap\":%u,\"prefill_batch\":%u,\"prefill_idle_ms\":%u,"
            "\"prompt_tokens\":%u,\"committed_prompt_tokens\":%u,\"output_tokens\":%u,"
            "\"decode_steps\":%u,\"load_ns\":%" PRIu64 ",\"prefill_ns\":%" PRIu64
            ",\"decode_ns\":%" PRIu64 ",\"decode_tok_s\":%.6f,"
            "\"pieces_gpu_verified\":%zu,\"mtp_pieces_gpu_verified\":%zu,\"weights_sha256\":\"%s\","
            "\"mtp_index_sha256\":\"%s\",\"mtp_weights_sha256\":\"%s\",\"checksum_profile_sha256\":"
            "\"%s\",\"rope_sha256\":\"%s\",\"status\":%d}\n",
            a->mtp_index ? "true" : "false", a->cap, a->prefill_batch, a->prefill_idle_ms,
            prompt_count, position < prompt_count ? position : prompt_count, produced, decode_steps,
            loaded - load_start, prefilled - prefill_start,
            decode_start && decode_end > decode_start ? decode_end - decode_start : 0,
            decode_start && decode_end > decode_start
                ? (double)(produced ? produced - 1 : 0) * 1e9 / (decode_end - decode_start)
                : 0,
            r ? r->pieces_gpu_verified : 0, mr ? mr->pieces_gpu_verified : 0, WEIGHTS_SHA,
            a->mtp_index ? BQ_MTP_INDEX_SHA256 : "",
            a->mtp_index ? BQ_MTP_WEIGHTS_SHA256 : "",
            profile_sha, package ? bq_package_rope_sha256(package) : "", rc);
        if (close_result(summary) && !rc)
            rc = 20;
    } else if (!rc)
        rc = 20;
    FILE *files[] = {a->pieces, steps, tokens, text};
    for (unsigned i = 0; i < 4; ++i)
        if (close_result(files[i]) && !rc)
            rc = 20;
    bnr_error cleanup = {0};
    int closed = bne_visibility_destroy(a->visibility, &cleanup);
    if (!closed)
        closed = bq_package_free(package, &cleanup);
    if (!closed)
        closed = bnr_device_close(device, &cleanup);
    if (closed) {
        fprintf(stderr, "GPU ownership retained: %s\n", cleanup.message);
        rc = closed;
        /* Preserve FDs and mapped storage after an accepted timeout. */
        for (;;)
            pause();
    }
    free(prompt);
    free(tokenizer_data);
    free(tokenizer.raw);
    free(tokenizer.raw_len);
    free(tokenizer.special);
    free(tokenizer.keys);
    free(tokenizer.rank);
    free(tokenizer.merged);
    return rc;
}
int bq_run_cli(int argc, char **argv) {
    arguments a = {.render = "/dev/dri/renderD128",
                   .cap = 16384,
                   .max_new = 128,
                   .prefill_batch = 1,
                   .weight_vram = 896 * MIB};
    bool calibration = !strcmp(argv[1], "calibrate");
    for (int i = 2; i < argc; ++i) {
        const char *name = argv[i];
        if (!strcmp(name, "--allow-linux-source-inputs")) {
            a.source_inputs = true;
            continue;
        }
        if (++i >= argc)
            return 20;
        const char *v = argv[i];
        if (!strcmp(name, "--index"))
            a.index = v;
        else if (!strcmp(name, "--weights"))
            a.weights = v;
        else if (!strcmp(name, "--kernels"))
            a.bundle = v;
        else if (!strcmp(name, "--kernel-manifest"))
            a.manifest = v;
        else if (!strcmp(name, "--diag-kernels"))
            a.diag = v;
        else if (!strcmp(name, "--lease"))
            a.lease = v;
        else if (!strcmp(name, "--prompt-tokens"))
            a.prompt = v;
        else if (!strcmp(name, "--mtp-index"))
            a.mtp_index = v;
        else if (!strcmp(name, "--mtp-weights"))
            a.mtp_weights = v;
        else if (!strcmp(name, "--tokenizer"))
            a.tokenizer = v;
        else if (!strcmp(name, "--cost-profile"))
            a.cost = v;
        else if (!strcmp(name, "--out"))
            a.out = v;
        else if (!strcmp(name, "--render-node"))
            a.render = v;
        else {
            char *end;
            errno = 0;
            uint64_t n = strtoull(v, &end, 10);
            if (errno || *end || !v[0] || v[0] == '-')
                return 20;
            if (!strcmp(name, "--expected-gtt-bytes"))
                a.expected_gtt = n;
            else if (!strcmp(name, "--max-new") && n && n <= 1024)
                a.max_new = (uint32_t)n;
            else if (!strcmp(name, "--context") && (n == 8192 || n == 16384))
                a.cap = (uint32_t)n;
            else if (!strcmp(name, "--prefill-batch") && (n == 1 || n == 4 || n == 8 || n == 16))
                a.prefill_batch = (uint32_t)n;
            else if (!strcmp(name, "--prefill-idle-ms") && n <= 1000)
                a.prefill_idle_ms = (uint32_t)n;
            else if (!strcmp(name, "--weight-vram-mib") && n <= 4096)
                a.weight_vram = n * MIB;
            else
                return 20;
        }
    }
    if (!!a.mtp_index != !!a.mtp_weights || !a.diag || !a.lease || !a.out || strlen(a.out) > 1000 ||
        !a.expected_gtt ||
        (!calibration && (!a.source_inputs || !a.index || !a.weights || !a.bundle || !a.manifest ||
                          !a.prompt || !a.tokenizer || !a.cost))) {
        fputs("calibrate/run-linux-trial requires explicit lease, pinned artifacts, map and new "
              "output directory; "
              "run also requires --allow-linux-source-inputs.\n",
              stderr);
        return 20;
    }
    bnr_error e = {0};
    if (bnr_boot_id("/proc", a.boot, sizeof(a.boot)) || mkdir(a.out, 0750))
        return 20;
    int rc = lease_check(&a);
    if (!rc)
        rc = bnr_query_caps(a.render, &a.caps, &e);
    if (!rc && a.caps.gtt_total != a.expected_gtt)
        rc = fail(&e, 10, "live GTT differs from the declared map");
    if (!rc)
        rc = calibration ? calibrate(&a, &e) : run(&a, &e);
    if (rc)
        fprintf(stderr, "control %s: %s (status %d)\n", argv[1], e.message, rc);
    return rc;
}
