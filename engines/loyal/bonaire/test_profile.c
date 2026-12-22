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
        CHECK(w.calls == 1416 && w.keys > prev);
        printf("position %u, %u new dispatch keys\n", points[i], w.keys-prev);
        w.insert = false;
        w.calls = 0;
        CHECK(!loyal_graph_emit(&graph, points[i], false, &e));
        CHECK(w.calls == 1410);
    }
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
