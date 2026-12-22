/* SPDX-License-Identifier: GPL-3.0-only
 * Exercise the real single-row executor and BNE session with its existing
 * CPU-only stream double. The callbacks below add shared KV sentinels, the
 * real host index and an experimental tiled cache owner. No device linkage.
 */
#include "executor.h"
#include "age_tile.h"
#include "buffer_ranges.h"
#define main executor_fixture_main
#define bne_stream_emit fixture_emit
#define loyal_host_begin fixture_begin
#define loyal_host_after_wait fixture_after_wait
#define loyal_host_poison fixture_poison
#include "test_executor.c"
#undef main
#undef bne_stream_emit
#undef loyal_host_begin
#undef loyal_host_after_wait
#undef loyal_host_poison

struct probe {
    struct loyal_tile *tile;
    struct loyal_graph_state *state;
    struct loyal_index *index;
    struct loyal_mapping parts[2];
    void *host;
    unsigned first, next[10], pending_layer, checked, indexed, reads;
    uint64_t ticket;
};
static struct probe g;

static int load_one(void *ctx, uint32_t key, void *dst) {
    (void)ctx;
    ++key;
    memcpy(dst, &key, sizeof(key));
    return 0;
}
static int load_many(void *ctx, const uint32_t *ids, size_t count, void *dst) {
    for (size_t j = 0; j < count; ++j)
        load_one(ctx, ids[j], (unsigned char *)dst + j * LOYAL_SLOT_BYTES);
    return 0;
}

/* Subtraction-based extent check includes the complete trailing vector.
 * The generic BNE pointer resolver checks only the start address. */
static bool fits(uint64_t bytes, uint64_t base, uint64_t pos, uint64_t stride) {
    return stride && base <= bytes && pos < (bytes - base) / stride;
}

static uint16_t *kv(const bne_call *c, unsigned arg, bool value, unsigned pos) {
    unsigned l = c->layer / 4;
    bne_ref ref = c->arguments[arg].value.ref;
    size_t base = value ? offsetof(struct loyal_graph_state, v[l])
                        : offsetof(struct loyal_graph_state, k[l]);
    bne_buffer *b = &f.arena.buffers[LG_STATE - 1];
    size_t row = sizeof(g.state->k[0][0]);
    CHECK(l < 10 && pos < LOYAL_INDEX_CONTEXT && c->layer % 4 == 3);
    CHECK(b->bo->cpu == g.state && ref.buffer == LG_STATE && ref.offset == base);
    CHECK(fits(b->bytes, base, pos, row) && fits(b->bo->size, base, pos, row));
    return (uint16_t *)((unsigned char *)b->bo->cpu + base + row * pos);
}

static void mark(const bne_call *c) {
    unsigned l = c->layer / 4;
    CHECK(l < 10 && g.next[l]++ == f.pos && c->arguments[9].value.u32 == f.pos);
    for (unsigned v = 0; v < 2; ++v) {
        uint16_t *p = kv(c, 7 + v, v, f.pos);
        CHECK(!p[0] && !p[511]);
        p[0] = f.pos + 1;
        p[511] = l + 1 + v * 10;
    }
}

static void read_visible(const bne_call *c, bool values) {
    unsigned n = c->arguments[4].value.u32;
    bool sparse = f.pos >= LOYAL_INDEX_MAX_IDS;
    bne_ref selected = c->arguments[2].value.ref;
    CHECK(selected.buffer == LG_INPUT &&
          selected.offset == (sparse ? offsetof(struct loyal_input, ids)
                                     : offsetof(struct loyal_input, all)));
    CHECK(n == (sparse ? 2048 + (f.pos + 1) % 4 : f.pos + 1));
    const uint16_t *ids = sparse ? f.input.ids : f.input.all;
    for (unsigned j = 0; j < n; ++j) {
        unsigned pos = ids[j];
        CHECK(pos <= f.pos && (!j || pos > ids[j-1]));
        uint16_t *p = kv(c, 1, values, pos);
        if (pos < g.first) CHECK(!p[0] && !p[511]);
        else CHECK(p[0] == pos + 1 && p[511] == (unsigned)c->layer / 4 + 1 + values * 10);
        ++g.reads;
    }
}

int bne_stream_emit(void *ctx, const bne_call *c, bnr_error *error) {
    int rc = fixture_emit(ctx, c, error);
    if (rc || ((bne_stream *)ctx)->plan_only) return rc;
    const char *op = c->kernel->symbol;
    if (!strcmp(op, "loyal_prepare_qkv")) mark(c);
    if (!strcmp(op, "loyal_index_score")) read_visible(c, false);
    if (!strcmp(op, "loyal_attn_part")) read_visible(c, true);
    if (!strcmp(op, "loyal_router")) {
        for (unsigned i = 0; i < 8; ++i) f.output.ids[i] = (f.pos + i * 31) % 256;
        f.output.valid = 1;
    }
    if (!strcmp(op, "loyal_gate_up") || !strcmp(op, "loyal_down")) {
        struct loyal_tile_stats stats;
        CHECK(!loyal_tile_stats(g.tile, &stats) && stats.pending && !stats.poisoned);
        CHECK(g.ticket && g.pending_layer == (unsigned)c->layer && f.session.in_flight);
        CHECK(loyal_tile_begin_decode(g.tile) && loyal_tile_destroy(g.tile));
        for (unsigned i = 0; i < 8; ++i) {
            uint32_t tag, off = f.input.gate[i][0], slot = off / LOYAL_SLOT_BYTES;
            CHECK(slot < 264 && !(off % LOYAL_SLOT_BYTES) && f.input.down[i][0] == off + 567040);
            unsigned char *base = g.parts[slot / 256].base;
            memcpy(&tag, base + (slot % 256) * LOYAL_SLOT_BYTES, sizeof(tag));
            CHECK(tag == g.pending_layer * 256 + (f.pos + i * 31) % 256 + 1);
            ++g.checked;
        }
    }
    return 0;
}

int loyal_host_begin(struct loyal_host *h, unsigned pos, uint32_t token, struct loyal_input *in) {
    CHECK(!g.ticket);
    for (unsigned j = 0; j < LOYAL_INDEX_MAX_IDS; ++j) in->all[j] = j;
    return fixture_begin(h, pos, token, in);
}

int loyal_host_after_wait(struct loyal_host *h, enum loyal_phase phase, int layer, unsigned pos,
                          const struct loyal_output *out, struct loyal_input *in) {
    if (fixture_after_wait(h, phase, layer, pos, out, in)) return -1;
    if (g.ticket) {
        CHECK(loyal_tile_retire(g.tile, g.ticket - 1, LOYAL_TILE_SUCCESS));
        CHECK(!loyal_tile_retire(g.tile, g.ticket, LOYAL_TILE_SUCCESS));
        g.ticket = 0;
    }
    if (layer % 4 == 3 && (phase == LG_SELECT || pos < LOYAL_INDEX_MAX_IDS)) {
        const float norm[128] = {0};
        int n = loyal_index_append(g.index + layer / 4, pos, out->qk, norm, norm, in->ids);
        CHECK(n == (int)(phase == LG_SELECT ? 2048 + (pos + 1) % 4 : pos + 1));
        ++g.indexed;
    }
    if (phase == LG_ROUTE) {
        struct loyal_offsets planes_out;
        CHECK(out->valid && !loyal_tile_stage(g.tile, layer, 1, out->ids, &planes_out, &g.ticket));
        memcpy(in->gate, planes_out.gate_up, sizeof(in->gate));
        memcpy(in->down, planes_out.down, sizeof(in->down));
        g.pending_layer = layer;
    }
    return 0;
}

void loyal_host_poison(struct loyal_host *h) {
    if (g.ticket) {
        bool held = f.arena.executor.fence.private_data != NULL;
        CHECK(loyal_tile_retire(g.tile, g.ticket, held ? LOYAL_TILE_RETAINED : LOYAL_TILE_FAILED));
        if (!held) g.ticket = 0;
    }
    fixture_poison(h);
}

static void open_probe(unsigned pos) {
    g = (struct probe){.first = pos};
    g.state = calloc(1, sizeof(*g.state));
    g.index = calloc(10, sizeof(*g.index));
    g.parts[0] = (struct loyal_mapping){calloc(256, LOYAL_SLOT_BYTES), 256};
    g.parts[1] = (struct loyal_mapping){calloc(8, LOYAL_SLOT_BYTES), 8};
    g.host = calloc(24, LOYAL_SLOT_BYTES);
    g.tile = loyal_tile_create(g.parts, 2, g.host, 24 * LOYAL_SLOT_BYTES, load_one, load_many, NULL, 2);
    CHECK(g.tile && g.state && g.index);
    for (unsigned i = 0; i < 10; ++i) g.next[i] = g.index[i].count = pos;
}

static void setup_row(unsigned pos, bool head, enum fault fault) {
    bne_session previous = f.session;
    setup(pos, head, fault);
    if (pos > g.first) f.session = previous;
    f.arena.buffers[LG_STATE - 1].bo->cpu = g.state;
    for (unsigned i = 0; i < 2; ++i) {
        f.arena.experts[i] = g.parts[i];
        f.host.parts[i] = g.parts[i];
        f.arena.resources[f.arena.first[LG_EXPERTS - 1] + i]->cpu = g.parts[i].base;
    }
}

static void close_probe(void) {
    CHECK(!g.ticket && !loyal_tile_destroy(g.tile));
    free(g.state); free(g.index); free(g.parts[0].base); free(g.parts[1].base); free(g.host);
}

static void pair(unsigned pos) {
    open_probe(pos);
    for (unsigned j = 0; j < 2; ++j) {
        setup_row(pos + j, j == 1, OK);
        CHECK(!execute() && !g.ticket && !f.session.in_flight && !f.session.pending);
        CHECK(f.session.committed == pos + j + 1 && g.indexed == (j + 1) * 10);
        if (!j) CHECK(!loyal_tile_begin_decode(g.tile));
        for (unsigned l = 0; l < 10; ++l) {
            CHECK(g.next[l] == f.session.committed && g.index[l].count == g.next[l]);
            for (unsigned i = pos; i <= pos + j; ++i) {
                CHECK(g.state->k[l][i][0] == i + 1 && g.state->k[l][i][511] == l + 1);
                CHECK(g.state->v[l][i][0] == i + 1 && g.state->v[l][i][511] == l + 11);
            }
        }
    }
    CHECK(g.checked == 2 * 40 * 8 * 2);
    printf("positions %u and %u, %u KV references, %u expert references\n",
           pos, pos + 1, g.reads, g.checked);
    close_probe();
}

static void failure_case(enum fault fault) {
    open_probe(0);
    setup_row(0, true, fault);
    CHECK(execute() && f.session.poisoned && f.host.poisoned && !f.session.committed);
    struct loyal_tile_stats s;
    CHECK(!loyal_tile_stats(g.tile, &s) && s.poisoned);
    CHECK(s.pending == !!g.ticket && s.pending == !!f.session.in_flight);
    if (fault == LATE_FENCE) {
        CHECK(g.ticket && f.session.pending == 1 && f.arena.executor.fence.private_data);
        CHECK(loyal_tile_destroy(g.tile) && loyal_tile_begin_decode(g.tile));
        /* External test owner establishes retirement solely for teardown. */
        f.arena.executor.fence.private_data = NULL;
        CHECK(loyal_tile_retire(g.tile, g.ticket, LOYAL_TILE_FAILED));
        g.ticket = 0;
        CHECK(bne_session_commit(&f.session, BNR_INFRA, NULL));
    } else CHECK(!g.ticket && !f.session.pending);
    CHECK(execute() == BNR_GATE_FAILED);
    close_probe();
}

static void bounds(void) {
    bnr_bo bo = {.size = UINT64_MAX};
    bne_buffer left = {.bo = &bo, .bytes = 100}, right = left;
    right.offset = 100;
    CHECK(loyal_buffer_fits(&right) && !loyal_buffer_overlap(&left, &right));
    CHECK(!loyal_buffer_overlap(&right, &left));
    right.offset = 99;
    CHECK(loyal_buffer_overlap(&right, &left) && loyal_buffer_overlap(&left, &right));
    right.offset = UINT64_MAX - right.bytes;
    CHECK(loyal_buffer_fits(&right) && !loyal_buffer_overlap(&left, &right));
    ++right.offset;
    CHECK(!loyal_buffer_fits(&right));
    left.bo = right.bo = NULL;
    left.span = right.span = (bnr_va_span *)(void *)&bo;
    right.offset = 101;
    CHECK(!loyal_buffer_overlap(&left, &right));
    right.offset = 0;
    CHECK(loyal_buffer_overlap(&left, &right));
    unsigned char space[32];
    struct loyal_mapping bad = {space, SIZE_MAX};
    CHECK(!loyal_tile_create(&bad, 1, space, SIZE_MAX, load_one, load_many, NULL, 2));
    CHECK(!loyal_tile_create(&bad, 1, space, 8 * LOYAL_SLOT_BYTES, load_one, load_many, NULL, 2));
    bad.slots = 32;
    bad.base = (void *)(UINTPTR_MAX - 128);
    CHECK(!loyal_tile_create(&bad, 1, space, 8 * LOYAL_SLOT_BYTES, load_one, load_many, NULL, 2));
    CHECK(!loyal_tile_create(&bad, SIZE_MAX, space, 8 * LOYAL_SLOT_BYTES, load_one, load_many, NULL, 2));
    CHECK(!fits(UINT64_MAX, UINT64_MAX - 8, 0, 1024));
    CHECK(!fits(UINT64_MAX, 0, UINT64_MAX, 1024));
    CHECK(!fits(1024, 1025, 0, 1) && !fits(1024, 0, 0, 0));
    CHECK(!loyal_graph_bytes(LG_EXPERTS, UINT32_MAX));
    setup(16383, true, OK);
    CHECK(bne_session_begin(&f.session, 16383, UINT32_MAX, NULL));
    CHECK(bne_session_begin(&f.session, 16383, 2, NULL));
    CHECK(!f.session.pending && !f.session.in_flight);
    f.arena.buffers[LG_WORK - 1].bytes++;
    CHECK(execute() == BNR_GATE_FAILED && !f.qualified);
    setup(0, false, OK);
    f.arena.first[LG_EXPERTS - 1] = SIZE_MAX;
    CHECK(execute() == BNR_GATE_FAILED && !f.qualified);
    setup(0, true, OK);
    f.arena.buffers[LG_WORK - 1].bo = f.arena.buffers[LG_SMALL - 1].bo;
    CHECK(execute() == BNR_GATE_FAILED && !f.qualified && !f.writes);
    setup(0, true, OK);
    f.arena.buffers[LG_STATE - 1].bo = NULL;
    f.arena.buffers[LG_STATE - 1].span = f.arena.buffers[LG_EXPERTS - 1].span;
    CHECK(execute() == BNR_GATE_FAILED && !f.qualified && !f.writes);
    setup(0, true, OK);
    --f.arena.buffers[LG_STATE - 1].bo->size;
    CHECK(execute() == BNR_GATE_FAILED && !f.qualified && !f.writes);
}

int main(void) {
    bounds();
    pair(0);
    pair(2050);
    pair(16382);
    failure_case(LATE_FENCE);
    failure_case(FINISH_REJECT);
    puts("CPU executor, KV and ticket checks passed");
    return 0;
}
