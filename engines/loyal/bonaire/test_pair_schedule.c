/* SPDX-License-Identifier: GPL-3.0-only
 * Project the paired dispatches back onto each independent scalar trace.
 * This is schedule parity on a mock. No kernel is executed. */
#include "duo.h"
#include "bonaire_mock.h"
#include <stdio.h>
#include <string.h>

#define CHECK(c) do { if (!(c)) { fprintf(stderr, "%d: %s\n", __LINE__, #c); return 1; } } while (0)
enum { LIMIT = 1345, STOPS = 51 };
struct event {
    unsigned cursor, pos;
    int layer;
    enum loyal_phase phase;
};
struct trace {
    unsigned count, done, stops, passed;
    struct event events[STOPS];
    bne_call calls[LIMIT];
};
struct test {
    struct trace row[2];
    unsigned base, pairs, joined, calls, stops;
    uint64_t saved;
};

static int record(void *ctx, const bne_call *c, bnr_error *e) {
    (void)e;
    struct trace *t = ctx;
    CHECK(t->count < LIMIT && c->position_count == 1);
    t->calls[t->count++] = *c;
    return 0;
}
static int mark(void *ctx, enum loyal_phase phase, int layer, unsigned pos, bnr_error *e) {
    (void)e;
    struct trace *t = ctx;
    CHECK(t->stops < STOPS);
    t->events[t->stops++] = (struct event){t->count, pos, layer, phase};
    return 0;
}

static int match_arg(bne_arg a, bne_arg b, unsigned row) {
    CHECK(a.kind == b.kind && a.allow_null == b.allow_null);
    if (a.kind == BNE_POINTER) {
        bne_ref src = a.value.ref, dst = b.value.ref;
        size_t stride = 0;
        if (src.buffer == LG_WORK) stride = DUO_STRIDE;
        if (src.buffer == LG_INPUT) stride = sizeof(struct loyal_input);
        if (src.buffer == LG_READ) stride = sizeof(struct loyal_output);
        CHECK(src.buffer == dst.buffer && src.offset+row*stride == dst.offset);
        CHECK(dst.offset < loyal_graph_bytes(dst.buffer,1958));
    } else {
        CHECK(a.kind == BNE_U32 && a.value.u32 == b.value.u32);
    }
    return 0;
}

static int project(void *ctx, const bne_call *c, bnr_error *e) {
    (void)e;
    struct test *f = ctx;
    int pair = !strcmp(c->kernel->symbol, "loyal_u8_pair");
    CHECK(c->position_count == (pair ? 2u : 1u));
    CHECK(c->position == f->base + (!pair && f->row[0].done != f->row[1].done));
    ++f->calls;
    if (pair) {
        CHECK(f->row[0].done == f->row[1].done && c->argument_count == 6);
        ++f->pairs;
        if (c->groups[0] == 1024 || c->groups[0] == 10240) ++f->joined;
        f->saved += (uint64_t)c->groups[0]*2080;
    }
    for (unsigned j = 0; j < c->position_count; ++j) {
        unsigned row = c->position+j-f->base;
        CHECK(row < 2);
        struct trace *t = &f->row[row];
        CHECK(t->done < t->count);
        const bne_call *a = &t->calls[t->done++];
        CHECK(a->position == c->position+j && a->layer == c->layer && a->dependency == c->dependency);
        CHECK(!memcmp(a->groups,c->groups,sizeof(c->groups)) && !memcmp(a->local,c->local,sizeof(c->local)));
        int eligible = !strcmp(a->kernel->symbol,"loyal_u8_mv") && a->argument_count == 5 &&
                       a->arguments[4].kind == BNE_U32 && a->arguments[4].value.u32 == 2048;
        CHECK(pair == eligible);
        if (pair) {
            unsigned map[] = {0, 1, 2+row, 4+row};
            for (unsigned i = 0; i < 4; ++i)
                CHECK(!match_arg(a->arguments[i],c->arguments[map[i]],row));
        } else {
            CHECK(a->kernel == c->kernel && a->argument_count == c->argument_count);
            for (unsigned i = 0; i < a->argument_count; ++i)
                CHECK(!match_arg(a->arguments[i],c->arguments[i],row));
        }
    }
    return 0;
}
static int boundary(void *ctx, enum loyal_phase phase, int layer, unsigned pos, bnr_error *e) {
    (void)e;
    struct test *f = ctx;
    CHECK(pos == f->base);
    ++f->stops;
    for (unsigned r = 0; r < 2; ++r) {
        struct trace *t = &f->row[r];
        CHECK(t->passed < t->stops);
        struct event *v = &t->events[t->passed++];
        CHECK(v->cursor == t->done && v->pos == pos+r && v->phase == phase && v->layer == layer);
    }
    return 0;
}
static int lease(void *ctx) { (void)ctx; return 0; }

int main(int argc, char **argv) {
    static struct test f;
    bnr_gate gate = {.expected_gtt_bytes = UINT64_C(1900544)*4096,
                     .memtotal_bytes = UINT64_C(7789)<<20, .os_reserve_bytes = UINT64_C(400)<<20,
                     .package_bytes = UINT64_C(8)<<20, .lease_check = lease};
    bnr_device *dev = NULL;
    bnr_error e = {0};
    loyal_bindings *b = NULL;
    CHECK(argc == 2 && !bnr_mock_open(NULL,&gate,&dev,&e));
    CHECK(!loyal_bindings_create(dev,argv[1],&b,&e));
    struct loyal_graph duo = {b,{project,&f},boundary,&f};
    const unsigned invalid[] = {2050,16383,16384,UINT32_MAX};
    for (unsigned i = 0; i < sizeof(invalid)/sizeof(*invalid); ++i) {
        CHECK(loyal_duo_emit(&duo,invalid[i],true,&e) == BNR_GATE_FAILED);
        CHECK(!f.calls && !f.stops);
    }
    const unsigned starts[] = {0,1,2,53,63,2047,2049,2051,2052,4095,16382};
    for (unsigned head = 0; head < 2; ++head) {
        for (unsigned i = 0; i < sizeof(starts)/sizeof(*starts); ++i) {
            memset(&f,0,sizeof(f));
            f.base = starts[i];
            for (unsigned r = 0; r < 2; ++r) {
                struct loyal_graph one = {b,{record,&f.row[r]},mark,&f.row[r]};
                CHECK(!loyal_graph_emit(&one,f.base+r,head,&e));
            }
            int rc = loyal_duo_emit(&duo,f.base,head,&e);
            if (rc) fprintf(stderr,"Duo at %u: %s\n",f.base,e.message);
            CHECK(!rc);
            for (unsigned r = 0; r < 2; ++r) {
                CHECK(f.row[r].count == (head ? 1345u : 1339u));
                CHECK(f.row[r].done == f.row[r].count && f.row[r].passed == f.row[r].stops);
            }
            CHECK(f.stops == (f.base >= 2051 ? 51u : 41u));
            CHECK(f.pairs == 141+head && f.joined == 41);
            CHECK(f.calls == 2*f.row[0].count-f.pairs);
            CHECK(f.saved == (head ? 1594777600u : 1078272000u));
        }
        printf("head=%u positions=%zu calls=%u pairs=%u packed_bytes_reused=%llu\n",
               head,sizeof(starts)/sizeof(*starts),f.calls,f.pairs,(unsigned long long)f.saved);
    }
    CHECK(!loyal_bindings_destroy(b,&e));
    bnr_mock_stats stats;
    CHECK(!bnr_mock_get_stats(dev,&stats) && !stats.live_bos && !stats.submissions);
    CHECK(!bnr_device_close(dev,&e));
    return 0;
}
