/* SPDX-License-Identifier: GPL-3.0-only
 * Isolated CPU test. Inspect private calibration keys and scratch initialization.
 * A mock must always be refused by the public calibration entry point.
 * No PM4, simulated clock or callback that could qualify a device. */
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
    unsigned keys, calls;
    bool insert;
};

static int check_shape(void *ctx, const bne_call *c, bnr_error *e) {
    struct walk *w = ctx;
    unsigned char key[32];
    struct sample *s;
    CHECK(!lookup(w->p, c, &s, key, e));
    uint64_t bound = 0;
    if (!s->bound) {
        CHECK(w->insert);
        CHECK(estimate(w->p, c, &bound, e) == BNR_UNSUPPORTED && !bound);
        /* Deliberately inadmissible sentinel. Never create an executable profile. */
        s->bound = UINT64_MAX;
        memcpy(s->key, key, sizeof(key));
        ++w->keys;
    }
    CHECK(estimate(w->p, c, &bound, e) == BNR_UNSUPPORTED && !bound);
    bne_call bad = *c;
    bad.position = w->p->positions;
    CHECK(lookup(w->p, &bad, &s, key, e) == BNR_UNSUPPORTED);
    ++w->calls;
    return 0;
}

static int check_memo(void *ctx, const bne_call *c, bnr_error *e) {
    struct walk *w = ctx;
    struct loyal_profile *p = w->p;
    unsigned char key[32];
    struct sample *full, *cached;
    CHECK(!lookup(p, c, &full, key, e) && full->bound == UINT64_MAX);
    bne_executor *x = &p->arena->executor;
    unsigned char args[BNE_MAX_KERNARG_BYTES];
    size_t bytes;
    CHECK(!bne_call_pack(c, bne_resolve_buffer, &x->table, args, sizeof(args), &bytes, e));
    CHECK(!lookup_args(p, c, &cached, NULL, x, args, bytes, e) && cached == full);
    ++w->calls;
    if (c->layer == -1 && !c->position && w->insert) {
        uint64_t before = p->hits;
        bne_executor other = *x;
        CHECK(lookup_args(p, c, &cached, NULL, &other, args, bytes, e) == BNR_GATE_FAILED);
        CHECK(lookup_args(p, c, &cached, NULL, x, args, bytes - 1, e) == BNR_GATE_FAILED);
        /* Reusing the ordinal with a changed, valid input address must
         * miss. A malformed call must still fail before reaching the cache. */
        bne_call bad = *c;
        bad.arguments[0].value.ref.offset += 16;
        CHECK(!lookup(p, &bad, &cached, NULL, e) && !cached->bound);
        CHECK(!bne_call_pack(&bad, bne_resolve_buffer, &x->table, args, sizeof(args), &bytes, e));
        CHECK(!lookup_args(p, &bad, &cached, NULL, x, args, bytes, e) && !cached->bound);
        bad = *c;
        bad.position = p->positions;
        CHECK(lookup(p, &bad, &cached, NULL, e) == BNR_UNSUPPORTED);
        CHECK(p->hits == before);
        p->memo[0].bundle[0] ^= 1;
        CHECK(!lookup(p, c, &cached, NULL, e) && cached == full && p->hits == before);
        p->memo[0].key[0] ^= 1;
        CHECK(!lookup(p, c, &cached, NULL, e) && cached == full && p->hits == before);
        uint64_t bound = 0;
        CHECK(estimate(p, c, &bound, e) == BNR_UNSUPPORTED && !bound);
        CHECK(p->hits == before + 1);
    }
    return 0;
}

int main(int argc, char **argv) {
    CHECK(argc == 2);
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
    const struct loyal_input *in = a.buffers[LG_INPUT-1].bo->cpu;
    for (unsigned j = 0; j < LOYAL_INDEX_MAX_IDS; ++j) CHECK(in->all[j] == j && in->ids[j] == j);
    for (unsigned j = 0; j < 8; ++j) {
        CHECK(in->gate[j][0] == j*LOYAL_SLOT_BYTES && in->gate[j][1] == j*2%5);
        CHECK(in->down[j][0] == j*LOYAL_SLOT_BYTES+567040 && in->down[j][1] == j%5);
        CHECK(in->down[j][2] + 65536 == (j+1)*LOYAL_SLOT_BYTES);
    }
    struct loyal_profile p = {.arena=&a, .device=d, .bindings=b, .positions=16384, .mask=16383};
    p.samples = calloc(p.mask+1, sizeof(*p.samples));
    CHECK(p.samples);
    struct walk w = {.p=&p, .insert=true};
    struct loyal_graph graph = {b, {check_shape, &w}, boundary, &p};
    unsigned points[] = {0, 1, 2, 53, 60, 64, 128, 163, 170, 2047, 2050, 2051, 16383};
    for (unsigned i = 0; i < sizeof(points)/sizeof(*points); ++i) {
        w.insert = true;
        w.calls = 0;
        unsigned prev = w.keys;
        CHECK(!loyal_graph_emit(&graph, points[i], true, &e));
        CHECK(w.calls == 1345 && w.keys > prev);
        printf("position %u, %u new dispatch keys\n", points[i], w.keys-prev);
        w.insert = false;
        w.calls = 0;
        CHECK(!loyal_graph_emit(&graph, points[i], false, &e));
        CHECK(w.calls == 1339);
    }
    p.memo = calloc(MEMO_CALLS, sizeof(*p.memo));
    CHECK(p.memo);
    struct loyal_graph memo = {b, {check_memo, &w}, boundary, &p};
    for (unsigned i = 0; i < sizeof(points)/sizeof(*points); ++i) {
        uint64_t before = p.hits;
        w.insert = true;
        w.calls = 0;
        CHECK(!loyal_graph_emit(&memo, points[i], true, &e));
        CHECK(w.calls == MEMO_CALLS);
        /* Most identities stay fixed even across large position jumps. */
        if (i) CHECK(p.hits - before >= MEMO_CALLS - 76);
        else CHECK(p.hits - before == 1); /* Extra sentinel probe at position zero. */
        uint64_t planned = p.hits;
        w.insert = false;
        CHECK(!loyal_graph_emit(&memo, points[i], true, &e));
        CHECK(p.hits - planned == MEMO_CALLS);
        CHECK(!loyal_graph_emit(&memo, points[i], false, &e));
        CHECK(p.hits - planned == MEMO_CALLS + 1339);
        printf("position %u, %" PRIu64 " repeated decode keys of %u, %zu bytes reserved\n",
               points[i], planned - before - (i == 0) + MEMO_CALLS, 2 * MEMO_CALLS,
               MEMO_CALLS * sizeof(*p.memo));
    }
    free(p.memo);
    CHECK(!reset(&a, false, &e));
    CHECK(!in->gate[7][0] && !in->down[7][0] && in->all[10] == 10);
    bnr_mock_stats stats;
    CHECK(!bnr_mock_get_stats(d, &stats) && !stats.submissions);
    free(p.samples);
    CHECK(!loyal_arena_close(&a, &e));
    CHECK(!loyal_bindings_destroy(b, &e));
    CHECK(!bnr_device_close(d, &e));
    return 0;
}
