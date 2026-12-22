/* SPDX-License-Identifier: GPL-3.0-only
 * Mock emission. Check every journal interval and commit destination,
 * including both convolution rings at layer 1 and the sparse-index seam. */
#include "tentative.h"
#include "bonaire_mock.h"
#include <stddef.h>
#include <stdio.h>
#include <string.h>

#define CHECK(c) do { if (!(c)) { fprintf(stderr, "%d: %s\n", __LINE__, #c); return 1; } } while (0)
struct trace {
    unsigned first, calls, stops, failure, conv0, delta0;
    uint32_t conv, delta, conv_saved, delta_saved;
    bool commit;
};
enum { ROW = 8192*4, JOURNAL = 2*DUO_STRIDE };
static bool ref(bne_arg a, unsigned id, uint64_t offset) {
    return a.kind == BNE_POINTER && !a.allow_null && a.value.ref.buffer == id &&
           a.value.ref.offset == offset;
}

static int emit(void *ctx, const bne_call *c, bnr_error *e) {
    (void)e;
    struct trace *t = ctx;
    if (++t->calls == t->failure) return BNR_GOVERNOR_STOP;
    const char *name = c->kernel->symbol;
    const bne_arg *a = c->arguments;
    unsigned pos = t->first+1;
    unsigned layer = (unsigned)c->layer;
    unsigned i = layer-layer/4;
    unsigned slot = pos%3, phase = slot*3 + pos/3%3;
    if (t->commit) {
        CHECK(c->position == pos && c->position_count == 1 && layer<40 && layer%4!=3);
        if (!strcmp(name,"loyal_conv_commit")) {
            bool ple = layer == 1 && ref(a[0],LG_WORK,JOURNAL+30*ROW);
            unsigned row = ple ? 30 : i;
            CHECK(t->calls <= 31 && c->groups[0] == 32 && !(t->conv_saved & (1u<<row)));
            CHECK(ref(a[0],LG_WORK,JOURNAL+row*ROW));
            size_t ring = ple ? offsetof(struct loyal_graph_state,ple)+phase*ROW : (3*i+slot)*ROW;
            CHECK(ref(a[1],LG_STATE,ring));
            t->conv_saved |= 1u<<row;
        } else {
            CHECK(!strcmp(name,"loyal_delta_step") && c->groups[0] == 4096 && t->calls>31);
            CHECK(!(t->delta_saved & (1u<<i)));
            CHECK(ref(a[0],LG_WORK,JOURNAL+(31+i)*ROW));
            CHECK(ref(a[1],LG_WORK,JOURNAL+61*ROW+i*256));
            CHECK(ref(a[2],LG_STATE,offsetof(struct loyal_graph_state,delta)+i*2097152u));
            CHECK(ref(a[3],LG_WORK,DUO_STRIDE+offsetof(struct loyal_work,y)));
            t->delta_saved |= 1u<<i;
        }
    } else if (!strcmp(name,"loyal_conv_probe")) {
        bool ple = layer == 1 && ref(a[2],LG_STATE,offsetof(struct loyal_graph_state,ple));
        unsigned row = ple ? 30 : i;
        CHECK(layer<40 && layer%4!=3 && !(t->conv & (1u<<row)));
        CHECK(c->position == pos && c->position_count == 1 && c->groups[0] == 32);
        CHECK(ref(a[2],LG_STATE,ple ? offsetof(struct loyal_graph_state,ple) : 3*i*ROW));
        CHECK(ref(a[3],LG_WORK,JOURNAL+row*ROW));
        CHECK(a[4].value.u32 == (ple ? phase : slot));
        t->conv |= 1u<<row;
    } else if (!strcmp(name,"loyal_delta_probe")) {
        CHECK(layer<40 && layer%4!=3 && !(t->delta & (1u<<i)));
        CHECK(c->position == pos && c->position_count == 1 && c->groups[0] == 4096);
        CHECK(ref(a[2],LG_STATE,offsetof(struct loyal_graph_state,delta)+i*2097152u));
        CHECK(ref(a[4],LG_WORK,JOURNAL+(31+i)*ROW));
        CHECK(ref(a[5],LG_WORK,JOURNAL+61*ROW+i*256));
        t->delta |= 1u<<i;
    } else if (!strcmp(name,"loyal_delta_step") || !strcmp(name,"loyal_conv")) {
        CHECK(c->position == t->first && c->position_count == 1);
        if (!strcmp(name,"loyal_conv")) ++t->conv0;
        else ++t->delta0;
    } else {
        CHECK(strcmp(name,"loyal_conv_commit"));
    }
    return 0;
}

static int boundary(void *ctx, enum loyal_phase phase, int layer, unsigned pos, bnr_error *e) {
    (void)e;
    struct trace *t = ctx;
    CHECK(!t->commit && t->first == pos);
    if (phase == LG_FINISH)
        CHECK(layer == 40 && t->conv == 0x7fffffffu && t->delta == 0x3fffffffu);
    ++t->stops;
    return 0;
}
static int lease(void *ctx) { (void)ctx; return 0; }

int main(int argc, char **argv) {
    bnr_gate gate = {.expected_gtt_bytes = UINT64_C(1900544)*4096,
                     .memtotal_bytes = UINT64_C(7789)<<20, .os_reserve_bytes = UINT64_C(400)<<20,
                     .package_bytes = UINT64_C(8)<<20, .lease_check = lease};
    bnr_device *dev = NULL;
    bnr_error e = {0};
    loyal_bindings *b = NULL;
    CHECK(argc == 2 && !bnr_mock_open(NULL,&gate,&dev,&e));
    CHECK(!loyal_bindings_create(dev,argv[1],&b,&e));
    CHECK(loyal_tentative_bytes() == 2006528);
    CHECK(loyal_graph_bytes(LG_WORK,0) == JOURNAL+2006528u);
    struct trace t = {0};
    struct loyal_graph g = {b,{emit,&t},boundary,&t};
    const unsigned invalid[] = {2050,16383,16384,UINT32_MAX};
    for (unsigned i = 0; i < sizeof(invalid)/sizeof(*invalid); ++i) {
        CHECK(loyal_tentative_emit(&g,invalid[i],&e) == BNR_GATE_FAILED);
        CHECK(loyal_tentative_commit(&g,invalid[i],&e) == BNR_GATE_FAILED);
        CHECK(!t.calls && !t.stops);
    }
    const unsigned starts[] = {0,1,2,3,4,5,6,7,8,53,2047,2049,2051,2052,16382};
    for (unsigned j = 0; j < sizeof(starts)/sizeof(*starts); ++j) {
        t = (struct trace){.first=starts[j]};
        CHECK(!loyal_tentative_emit(&g,t.first,&e));
        CHECK(t.conv0 == 31 && t.delta0 == 30 && t.conv == 0x7fffffffu && t.delta == 0x3fffffffu);
        CHECK(t.stops == (t.first>=2051 ? 51u : 41u) && t.calls == 2548);
        t.calls = 0;
        t.commit = true;
        CHECK(!loyal_tentative_commit(&g,t.first,&e));
        CHECK(t.calls == 61 && t.conv_saved == t.conv && t.delta_saved == t.delta);
    }
    t = (struct trace){.failure=52};
    CHECK(loyal_tentative_emit(&g,0,&e) == BNR_GOVERNOR_STOP && t.calls == 52);
    t = (struct trace){.commit=true, .failure=34};
    CHECK(loyal_tentative_commit(&g,0,&e) == BNR_GOVERNOR_STOP && t.calls == 34);
    CHECK(!loyal_bindings_destroy(b,&e));
    bnr_mock_stats stats;
    CHECK(!bnr_mock_get_stats(dev,&stats) && !stats.live_bos && !stats.submissions);
    CHECK(!bnr_device_close(dev,&e));
    puts("Pups tentative schedule: 15 row pairs, all 61 commit destinations and both stop paths passed");
    return 0;
}
