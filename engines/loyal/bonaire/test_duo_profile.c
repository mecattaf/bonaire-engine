/* SPDX-License-Identifier: GPL-3.0-only
 * Exercise calibration's packed key selection against complete paired and
 * scalar inference walks. No dispatch can run or acquire a usable cost. */
#include "profile.c"
#include "bonaire_mock.h"

#define CHECK(x) do { if (!(x)) { fprintf(stderr, "line %d: %s\n", __LINE__, #x); return 1; } } while (0)
#define MIB (UINT64_C(1) << 20)
static int policy(void *ctx, bne_submission_policy *p, bnr_error *e) {
    (void)ctx; (void)p; (void)e;
    return BNR_GOVERNOR_STOP;
}
static int lease(void *ctx) { (void)ctx; return 0; }

struct walk {
    struct loyal_profile *p;
    const char *shape;
    unsigned start, calls, added;
    bool calibrating, trace;
};

static int inspect(void *ctx, const bne_call *c, bnr_error *e) {
    struct walk *w = ctx;
    ++w->calls;
    if (w->calibrating && !probe_candidate(c)) return 0;
    struct sample *s;
    unsigned char key[32];
    CHECK(!lookup(w->p, c, &s, key, e));
    if (w->calibrating) {
        if (s->bound) return 0;
        memcpy(s->key, key, sizeof(key));
        s->bound = UINT64_MAX; /* Deliberately inadmissible. */
        ++w->added;
        if (w->trace)
            printf("%s,%u,%s,%u,%d,%u\n", w->shape, w->start, c->kernel->symbol,
                   c->position, c->layer, c->groups[0]);
        return 0;
    }
    if (!s->bound)
        fprintf(stderr, "missing %s at %u, %s position %u layer %d\n",
                w->shape, w->start, c->kernel->symbol, c->position, c->layer);
    CHECK(s->bound == UINT64_MAX);
    bne_executor *x = &w->p->arena->executor;
    unsigned char args[BNE_MAX_KERNARG_BYTES];
    size_t bytes;
    struct sample *packed;
    CHECK(!bne_call_pack(c, bne_resolve_buffer, &x->table, args, sizeof(args), &bytes, e));
    CHECK(!lookup_args(w->p, c, &packed, NULL, x, args, bytes, e) && packed == s);
    if (w->p->positions == 2 && w->p->cursor == MEMO_CALLS) {
        /* At the final head or journal entry, corrupt the memo only.
         * Each lookup must miss, rehash and recover the real sample. */
        struct loyal_profile *p = w->p;
        struct dispatch_memo *m = &p->memo[MEMO_CALLS-1];
        uint64_t hits = p->hits;
        CHECK(bytes && m->bytes == bytes);
        m->args[bytes-1] ^= 1;
        --p->cursor;
        CHECK(!lookup_args(p, c, &packed, NULL, x, args, bytes, e) && packed == s);
        CHECK(p->hits == hits && !memcmp(m->args, args, bytes));
        m->key[0] ^= 1;
        --p->cursor;
        CHECK(!lookup_args(p, c, &packed, NULL, x, args, bytes, e) && packed == s);
        CHECK(p->hits == hits && !memcmp(m->key, key, sizeof(key)));
    }
    return 0;
}

/* For the long case sample three contiguous ranges, including all four
 * sparse attention lengths before jumping to the end of the context. */
static bool selected(unsigned pos) {
    return pos < 171 || (pos >= 2046 && pos <= 2057) || pos >= 16379;
}

/* New scalar keys by position, or new second-row keys by pair start.
 * The first two repeats still have fresh recurrent ring addresses and
 * the first eight have fresh PLE addresses. Thereafter the 31 keys are
 * ten QKV, ten scores, ten partials and one shared merge. Sparse lengths
 * reuse the merge, then repeat every four steps except for QKV writes. */
static unsigned fresh(unsigned pos) {
    if (!pos) return 825;
    if (pos < 3) return 62;
    if (pos < 9) return 32;
    if (pos < 2051) return 31;
    return pos < 2055 ? 30 : 10;
}

static int exercise(struct loyal_arena *a, loyal_bindings *b, unsigned positions,
                    unsigned expected, bool trace) {
    struct loyal_profile p = {.arena=a, .device=a->executor.device, .bindings=b,
                              .positions=positions, .mask=32767};
    p.samples = calloc(p.mask+1, sizeof(*p.samples));
    p.memo = calloc(MEMO_CALLS, sizeof(*p.memo));
    CHECK(p.samples && p.memo);
    struct walk w = {.p=&p, .trace=trace};
    struct loyal_graph graph = {b, {inspect, &w}, boundary, &p};
    bnr_error e = {0};
    unsigned total = 0;
    for (unsigned pass = 0; pass < 2; ++pass) {
        w.calibrating = pass == 0;
        for (unsigned pos = 0; pos < positions; ++pos) {
            if (!selected(pos)) continue;
            w.start = pos;
            w.shape = "scalar";
            w.added = w.calls = 0;
            CHECK(!loyal_graph_emit(&graph, pos, true, &e));
            CHECK(w.calls == 1345 && w.added == (pass ? 0 : fresh(pos)));
            total += w.added;
            if (pass) {
                w.calls = 0;
                CHECK(!loyal_graph_emit(&graph, pos, false, &e) && w.calls == 1339);
            }
        }
        for (unsigned pos = 0; pos+1 < positions; ++pos) {
            if (!selected(pos) || !selected(pos+1)) continue;
            w.start = pos;
            w.shape = "duo";
            w.added = w.calls = 0;
            if (pos == 2050) {
                CHECK(!loyal_duo_fits(pos));
                CHECK(loyal_duo_emit(&graph, pos, true, &e) && !w.calls);
#ifdef LOYAL_TENTATIVE
                CHECK(loyal_tentative_emit(&graph, pos, &e) && !w.calls);
                CHECK(loyal_tentative_commit(&graph, pos, &e) && !w.calls);
#endif
                continue;
            }
            CHECK(loyal_duo_fits(pos));
            CHECK(!loyal_duo_emit(&graph, pos, true, &e));
            CHECK(w.calls == 2548 && w.added == (pass ? 0 : fresh(pos)));
            total += w.added;
            if (pass) {
                w.calls = 0;
                CHECK(!loyal_duo_emit(&graph, pos, false, &e) && w.calls == 2537);
            }
        }
#ifdef LOYAL_TENTATIVE
        for (unsigned pos = 0; pos+1 < positions; ++pos) {
            if (!pass && pos >= 9) break;
            if (!selected(pos) || !selected(pos+1)) continue;
            if (pos == 2050) continue;
            w.start = pos;
            w.shape = "tentative";
            w.added = w.calls = 0;
            CHECK(!loyal_tentative_emit(&graph, pos, &e) && w.calls == 2548);
            unsigned extra = pass ? 0 : !pos ? 61 : pos < 3 ? 31 : 1;
            CHECK(w.added == extra);
            w.shape = "commit";
            w.added = w.calls = 0;
            CHECK(!loyal_tentative_commit(&graph, pos, &e) && w.calls == 61);
            CHECK(w.added == extra);
            total += 2 * extra;
        }
#endif
    }
    fprintf(stderr, "%spositions=%u keys=%u\n", positions > 171 ? "sampled " : "",
            positions, total);
    CHECK(total == expected);
    if (positions == 2) {
        for (unsigned head = 0; head <= 1; ++head) {
            unsigned n = head ? 2548 : 2537;
            CHECK(!loyal_duo_emit(&graph, 0, head, &e) && p.cursor == n);
            uint64_t hits = p.hits;
            CHECK(!loyal_duo_emit(&graph, 0, head, &e) && p.cursor == n);
            CHECK(p.hits == hits + n);
        }
#ifdef LOYAL_TENTATIVE
        CHECK(!loyal_tentative_emit(&graph, 0, &e) && p.cursor == 2548);
        CHECK(!loyal_tentative_commit(&graph, 0, &e) && p.cursor == MEMO_CALLS);
        uint64_t hits = p.hits;
        CHECK(!loyal_tentative_emit(&graph, 0, &e) && p.hits == hits + 2548);
        CHECK(!loyal_tentative_commit(&graph, 0, &e) && p.hits == hits + 2609);
#endif
        fprintf(stderr, "paired memo: %u calls, %zu bytes, full hits and key drift checked\n",
                (unsigned)MEMO_CALLS, MEMO_CALLS * sizeof(*p.memo));
    }
    free(p.memo);
    free(p.samples);
    return 0;
}

int main(int argc, char **argv) {
    CHECK(argc == 2 || (argc == 4 && !strcmp(argv[2], "--trace")));
    bnr_caps caps = {.pci_id=0x9920, .gfx_major=7, .active_cu=17,
        .gtt_total=3623415808ull, .vram_total=1055588352, .visible_vram=1055588352,
        .timestamp_khz=27000, .ib_start_alignment=256, .ib_size_alignment=32};
    bnr_gate gate = {.expected_gtt_bytes=caps.gtt_total, .memtotal_bytes=7260979200ull,
        .os_reserve_bytes=432*MIB, .lease_check=lease, .placement_aware=true,
        .gtt_package_bytes=caps.gtt_total, .vram_package_bytes=896*MIB, .vram_reserve_bytes=64*MIB,
        .host_package_bytes=256*MIB};
    gate.package_bytes=gate.gtt_package_bytes+gate.vram_package_bytes+gate.host_package_bytes;
    bnr_error e = {0};
    bnr_device *d = NULL;
    loyal_bindings *b = NULL;
    struct loyal_arena a;
    CHECK(!bnr_mock_open(&caps, &gate, &d, &e));
    CHECK(!loyal_bindings_create(d, argv[1], &b, &e));
    CHECK(!loyal_arena_open(&a, d, b, 8, policy, NULL, &e));
    struct loyal_profile *out = NULL;
    CHECK(loyal_profile_calibrate(&out, &a, b, 1, stdout, &e) == BNR_UNSUPPORTED && !out);
    CHECK(loyal_profile_calibrate(&out, &a, b, 0, stdout, &e) == BNR_GATE_FAILED && !out);
    CHECK(!loyal_profile_cost(NULL));
    CHECK(!reset(&a, true, &e));
    const struct loyal_input *rows = a.buffers[LG_INPUT-1].bo->cpu;
    CHECK(!memcmp(rows, rows+1, sizeof(*rows)));
    const struct { unsigned positions, pair, tentative; } cases[] = {
        {1, 825, 825}, {2, 1712, 1834}, {54, 5041, 5299}, {61, 5475, 5733},
        {117, 8947, 9205}, {171, 12295, 12553}, {16384, 12954, 13212}
    };
    bool ran = false;
    for (unsigned i = 0; i < sizeof(cases)/sizeof(*cases); ++i) {
        char number[16];
        snprintf(number, sizeof(number), "%u", cases[i].positions);
        if (argc == 4 && strcmp(argv[3], number)) continue;
#ifdef LOYAL_TENTATIVE
        unsigned expected = cases[i].tentative;
#else
        unsigned expected = cases[i].pair;
#endif
        CHECK(!exercise(&a, b, cases[i].positions, expected, argc == 4));
        ran = true;
    }
    CHECK(ran && !ferror(stdout));
    CHECK(!reset(&a, false, &e));
    bnr_mock_stats stats;
    CHECK(!bnr_mock_get_stats(d, &stats) && !stats.submissions);
    CHECK(!loyal_arena_close(&a, &e));
    CHECK(!loyal_bindings_destroy(b, &e));
    CHECK(!bnr_device_close(d, &e));
    return 0;
}
