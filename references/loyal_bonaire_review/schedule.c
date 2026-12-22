/* SPDX-License-Identifier: GPL-3.0-only
 * CPU-only lowering experiment. Reorder actual graph segments across known
 * prompt positions. No kernel text, device library or packet encoder linked.
 */
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "arena.h"
/* Use the production schema checks, populating only the manifest fields. */
#include "bindings.c"

#define CHECK(test, why) do { if (!(test)) { fprintf(stderr, "%s\n", why); exit(2); } } while (0)
#include "tag_cache.h"

enum { WIDTH = 32, CALLS = 1345, SEGMENTS = 51 };
/* The replay models the scalar stream. Paired builds have a larger IB. */
enum { IB_WORDS = sizeof(((struct loyal_arena *)0)->ib) /
                  sizeof(((struct loyal_arena *)0)->ib[0]) };
_Static_assert(IB_WORDS == 4096, "review scalar IB geometry before replaying");
struct segment {
    enum loyal_phase phase;
    int layer;
    unsigned end;
};
struct lane {
    bne_call call[CALLS];
    struct segment segment[SEGMENTS];
    unsigned pos, ncall, nseg, cursor;
    unsigned nids;
    uint16_t ids[LOYAL_INDEX_MAX_IDS];
    uint8_t routes[40][8];
};
struct counts {
    unsigned positions, tiles, route, select, finish, calls, head, streams;
    unsigned checked_slots, state_steps, indexed;
    struct traffic transfer;
};
struct bag {
    unsigned calls, args, closed, retired;
};
static struct lane *lane;
static struct loyal_index *idx;
static struct loyal_bindings binding;
static struct counts prompt, decode, *stats;
static bne_session session;
static const char *fault;
static bool mode(const char *s) { return !strcmp(fault, s); }
static bool grouped_age(void) { return mode("age-tile") || mode("age-ramp"); }
static uint64_t align_to(uint64_t n, unsigned a) { return (n + a - 1) / a * a; }

static int emit(void *ctx, const bne_call *call, bnr_error *error) {
    (void)error;
    struct lane *t = ctx;
    CHECK(t->ncall < CALLS && t->pos == call->position, "call order");
    t->call[t->ncall++] = *call;
    return 0;
}
static int boundary(void *ctx, enum loyal_phase phase, int layer, unsigned pos, bnr_error *error) {
    (void)error;
    struct lane *t = ctx;
    CHECK(t->nseg < SEGMENTS && pos == t->pos, "boundary position");
    t->segment[t->nseg++] = (struct segment){phase, layer, t->ncall};
    return 0;
}

/* Model the actual input, work and readback objects. Only live-across-boundary
 * fields need extra copies. The first lane uses the original layout. Constants,
 * transient work and the single final vocabulary output remain shared. */
#define WO(f) offsetof(struct loyal_work, f)
#define IO(f) offsetof(struct loyal_input, f)
#define RO(f) offsetof(struct loyal_output, f)
struct held {
    float x[8192], h[2048], inject[4], weights[8], q[4096], qg[8192];
};
static uint64_t stride[LG_LAST + 1], bytes[LG_LAST + 1];
static unsigned *owners[LG_LAST + 1];
static uint64_t arena(unsigned width, unsigned capacity) {
    uint64_t gtt = LOYAL_CODE_BYTES + 16384 + 4096;
    for (unsigned id = 1; id <= LG_LAST; ++id) {
        bytes[id] = loyal_graph_bytes(id, capacity);
        if (stride[id] && width > 1)
            bytes[id] = align_to(bytes[id], 64) + (width - 1) * stride[id];
        gtt += align_to(bytes[id], 4096);
    }
    return gtt - (896u << 20);
}
static uint64_t relocate(unsigned id, uint64_t off, unsigned row) {
    CHECK(id && id <= LG_LAST && off < loyal_graph_bytes(id, slots), "unknown graph reference");
    if (!row || !stride[id]) return off;
    uint64_t start = align_to(loyal_graph_bytes(id, slots), 64) + (row - 1) * stride[id];
    if (id == LG_INPUT) {
        if (off == IO(ids) && mode("input-alias")) return off;
        return off < IO(all) ? start + off : off;
    }
    if (id == LG_READ) return off < RO(logits) && !mode("read-alias") ? start + off : off;
    if (mode("work-alias") && off == WO(x)) return off;
#define MOVE(field) case WO(field): { \
    _Static_assert(sizeof(((struct loyal_work *)0)->field) == sizeof(((struct held *)0)->field), \
                   "private field shape"); return start + offsetof(struct held, field); }
    switch (off) {
        MOVE(x); MOVE(h); MOVE(inject); MOVE(weights); MOVE(q); MOVE(qg);
        default: return off;
    }
#undef MOVE
}
static unsigned *owner(unsigned id, uint64_t off, unsigned row) {
    uint64_t at = relocate(id, off, row);
    CHECK(owners[id] && at % 4 == 0 && at + 4 <= bytes[id], "unmapped field");
    return owners[id] + at / 4;
}
static unsigned stamp(unsigned pos, int layer) { return 64 * (pos + 1) + layer + 1; }

/* Pointer argument access contracts from the kernels. w produces a fresh
 * value, x updates in place, r consumes, s advances persistent state, k
 * reads a causal KV subset. u is an unsigned scalar. Fail closed on changes. */
static const struct { const char *name, *spec; } operations[] = {
    {"embed","rrw"}, {"hc_norm","rrw"}, {"u8_mv","rrrwu"}, {"bf16_mv","rrwu"},
    {"hc_silu","x"}, {"hc_blend","rrw"}, {"ple_row","rw"}, {"ple_gate","rrrw"},
    {"conv","xrsu"}, {"ple_add","xrr"}, {"delta_params","xrrrrw"},
    {"delta_step","rrsw"}, {"delta_out","xrr"}, {"prepare_qkv","rrrrrrwssu"},
    {"index_score","rkrwu"}, {"attn_part","rkrwu"}, {"attn_merge","rrwu"},
    {"residual","xrr"}, {"router","rwww"}, {"shared_mul","rrw"}, {"fwht","rrwu"},
    {"gate_up","rrrrrrw"}, {"silu_fwht","rrw"}, {"down","rrrrrrw"},
    {"mix","rrw"}, {"mlp_add","xrrrr"}
};
static const char *accesses[COUNT(loyal_pins)];
static void schemas(void) {
    binding.ready = true;
    for (size_t j = 0; j < COUNT(loyal_pins); ++j) {
        const struct loyal_kernel_pin *p = &loyal_pins[j];
        bne_kernel *k = &binding.kernels[j];
        strcpy(k->symbol, p->symbol);
        strcpy(k->argument_spec, p->spec);
        k->device.local[0] = p->threads;
        k->device.local[1] = k->device.local[2] = 1;
        k->device.kernarg_size = p->bytes;
        for (size_t i = 0; i < COUNT(operations); ++i)
            if (!strcmp(p->symbol + 6, operations[i].name))
                accesses[j] = operations[i].spec;
    }
}

/* Each physical ring, recurrent matrix and K/V bank advances once per
 * position. Prior positions in a synthetic window have zero key history. */
static unsigned conv[30], delta[30], ple, key[10], value[10];
static void state_access(const bne_call *c, struct lane *t, uint64_t off, char how) {
    CHECK(c->layer >= 0 && c->layer < 40, "state layer");
    unsigned layer = (unsigned)c->layer, a = layer / 4, r = layer - a;
    unsigned *next = NULL;
#define SO(f) offsetof(struct loyal_graph_state, f)
    if (off == SO(ple) && layer == 1) next = &ple;
    else if (layer % 4 != 3) {
        if (off == SO(conv[r])) next = &conv[r];
        if (off == SO(delta[r])) next = &delta[r];
    } else {
        if (off == SO(k[a])) next = &key[a];
        if (off == SO(v[a])) next = &value[a];
    }
    CHECK(next, "state address");
    if (how == 's') {
        CHECK(*next == t->pos, "state update order");
        ++*next;
        ++stats->state_steps;
    } else {
        unsigned n = c->arguments[c->argument_count - 1].value.u32;
        bool sparse = t->pos >= LOYAL_INDEX_MAX_IDS;
        CHECK(how == 'k' && *next > t->pos && layer % 4 == 3 &&
              c->arguments[2].value.ref.buffer == LG_INPUT &&
              c->arguments[2].value.ref.offset == (sparse ? IO(ids) : IO(all)) &&
              (sparse ? n == t->nids : n == t->pos + 1), "causal KV selection");
    }
#undef SO
}

/* Synthetic address labels only. No device or packet encoder is present. */
static int label(void *ctx, bne_ref r, uint64_t *at, bnr_error *error) {
    (void)ctx; (void)error;
    CHECK(r.buffer && r.buffer <= LG_LAST && r.offset < bytes[r.buffer], "label bounds");
    *at = ((uint64_t)r.buffer << 32) + r.offset;
    return 0;
}
static void close_chunk(struct bag *bag, bool retain) {
    CHECK(bag->calls && bag->closed == bag->retired, "unretired predecessor");
    ++stats->streams;
    ++bag->closed;
    if (!retain) ++bag->retired;
    bag->calls = bag->args = 0;
}

static void lower(bne_call *c, unsigned row, struct bag *bag) {
    struct lane *t = &lane[row];
    const char *spec = accesses[c->kernel - binding.kernels];
    CHECK(spec && strlen(spec) == c->argument_count && c->position == t->pos,
          "kernel access contract");
    for (unsigned i = 0; i < c->argument_count; ++i) {
        bne_arg *arg = &c->arguments[i];
        char how = spec[i];
        CHECK(arg->kind == (how == 'u' ? BNE_U32 : BNE_POINTER), "kernel argument");
        if (how == 'u') continue;
        bne_ref *p = &arg->value.ref;
        unsigned id = p->buffer;
        uint64_t off = p->offset;
        if (id == LG_WORK) {
            unsigned *tag = owner(id, off, row);
            if (how != 'w') CHECK(*tag == t->pos + 1, "stale work");
            if (how != 'r') *tag = t->pos + 1;
            /* The paired projection writes a second adjacent field in the
             * same dispatch. Require the exact output extent to tag it. */
            if (how == 'w') {
                if (off == WO(key) && c->groups[0] == 10240)
                    *owner(id, WO(value), row) = t->pos + 1;
                if (off == WO(sg) && c->groups[0] == 1024)
                    *owner(id, WO(su), row) = t->pos + 1;
                if (off == WO(a) && c->groups[0] == 64)
                    *owner(id, WO(b), row) = t->pos + 1;
            }
        } else if (id == LG_READ) {
            CHECK(how == 'w', "unexpected device readback access");
            *owner(id, off, row) = stamp(t->pos, c->layer);
            if (off == RO(logits)) ++stats->head;
        } else if (id == LG_INPUT) {
            CHECK(how == 'r', "input mutation");
            if (off < IO(all)) {
                bool source = off == IO(codes) || off == IO(scale) || off == IO(packet) || off == IO(cs);
                CHECK(*owner(id, off, row) == stamp(t->pos, source ? -1 : c->layer), "stale input");
            }
        } else if (id == LG_STATE) state_access(c, t, off, how);
        else CHECK(how == 'r', "weight mutation");
        p->offset = relocate(id, off, row);
    }
    unsigned char packed[BNE_MAX_KERNARG_BYTES];
    size_t n;
    CHECK(!bne_call_pack(c, label, NULL, packed, sizeof(packed), &n, NULL) &&
          n == c->kernel->device.kernarg_size, "lowered ABI");
    /* Same geometric admission as stream.c, before any cost/governor cap. */
    unsigned offset = (unsigned)align_to(bag->args, 64);
    if ((bag->calls + 3) * 64 > IB_WORDS || offset + n > 16384) {
        close_chunk(bag, false);
        offset = 0;
    }
    ++bag->calls;
    bag->args = offset + n;
    ++stats->calls;
}

static void host_index(unsigned row, int layer) {
    struct lane *t = &lane[row];
    CHECK(*owner(LG_READ, RO(qk), row) == stamp(t->pos, layer), "stale key");
    const float qk[640] = {0}, norm[128] = {0};
    int n = loyal_index_append(&idx[layer / 4], t->pos, qk, norm, norm, t->ids);
    bool sparse = t->pos >= LOYAL_INDEX_MAX_IDS;
    CHECK(n == (int)(sparse ? LOYAL_INDEX_BUDGET + (t->pos + 1) % 4 : t->pos + 1),
          "index append");
    if (sparse && mode("future-kv")) t->ids[n - 1] = t->pos + 1;
    for (int j = 0; j < n; ++j)
        CHECK(t->ids[j] <= t->pos && (!j || t->ids[j] > t->ids[j - 1]), "noncausal index");
    t->nids = n;
    if (sparse) *owner(LG_INPUT, IO(ids), row) = stamp(t->pos, layer);
    ++stats->indexed;
}

static void stage(unsigned n, int layer) {
    uint32_t ids[WIDTH * 8];
    struct loyal_offsets planes_out[WIDTH];
    for (unsigned j = 0; j < n; ++j) {
        unsigned tag = stamp(lane[j].pos, layer);
        CHECK(*owner(LG_READ, RO(ids), j) == tag && *owner(LG_READ, RO(valid), j) == tag,
              "stale route");
        for (int i = 0; i < 8; ++i) ids[8 * j + i] = lane[j].routes[layer][i];
    }
    if (n > 1 && grouped_age()) {
        stage_rows(layer, n, ids, planes_out);
    } else if (n > 1 && !mode("expired")) {
        CHECK(!loyal_cache_prefill(cache, layer, n, ids, planes_out), "prefill cache");
    } else {
        /* Only the deliberate negative control uses expired age32 offsets. */
        for (unsigned j = 0; j < n; ++j)
            CHECK(!loyal_cache_route(cache, layer, ids + j * 8,
                                     planes_out[j].gate_up, planes_out[j].down), "route cache");
    }
    for (unsigned j = 0; j < n; ++j) {
        check_planes(layer, ids + j * 8, &planes_out[j]);
        *owner(LG_INPUT, IO(gate), j) = *owner(LG_INPUT, IO(down), j) = stamp(lane[j].pos, layer);
        stats->checked_slots += 8;
    }
}

static void tile(unsigned begin, unsigned n, bool head) {
    for (unsigned j = 0; j < n; ++j) {
        struct lane *t = &lane[j];
        t->pos = begin + j;
        t->cursor = t->ncall = t->nseg = t->nids = 0;
        CHECK(fread(t->routes, 1, sizeof(t->routes), stdin) == sizeof(t->routes), "short routes");
        struct loyal_graph graph = {&binding, {emit, t}, boundary, t};
        bool final = head && j == n - 1;
        CHECK(!loyal_graph_emit(&graph, t->pos, final, NULL) &&
              t->ncall == 1339 + 6u * final &&
              t->nseg == (begin >= LOYAL_INDEX_MAX_IDS ? 51u : 41u), "graph shape");
    }
    CHECK(!bne_session_begin(&session, begin, n, NULL), "begin tile");
    for (unsigned j = 0; j < n; ++j) {
        unsigned tag = stamp(lane[j].pos, -1);
        *owner(LG_INPUT, IO(codes), j) = *owner(LG_INPUT, IO(scale), j) = tag;
        *owner(LG_INPUT, IO(packet), j) = *owner(LG_INPUT, IO(cs), j) = tag;
    }
    int layer = 0;
    bool selected = false;
    for (unsigned step = 0; step < lane->nseg; ++step) {
        bool full = layer % 4 == 3;
        bool select = full && !selected && begin >= LOYAL_INDEX_MAX_IDS;
        enum loyal_phase phase = layer == 40 ? LG_FINISH : select ? LG_SELECT : LG_ROUTE;
        struct bag bag = {0};
        for (unsigned j = 0; j < n; ++j) {
            unsigned row = mode("reversed") ? n - 1 - j : j;
            struct lane *t = &lane[row];
            struct segment seg = t->segment[step];
            CHECK(seg.phase == phase && seg.layer == layer && seg.end > t->cursor, "segment order");
            while (t->cursor < seg.end) lower(&t->call[t->cursor++], row, &bag);
        }
        /* Every stream here is *assumed* retired. The negative control
         * retains the tile and forbids host changes when a wait is unknown. */
        close_chunk(&bag, mode("retained") && layer == 20);
        CHECK(session.in_flight && session.pending == n && session.committed == begin,
              "unexpected tile ownership");
        CHECK(bag.closed == bag.retired, "retained tile");
        if (phase == LG_FINISH) {
            CHECK(step + 1 == lane->nseg && !selected, "finish placement");
            ++stats->finish;
            break;
        }
        if (full && !selected)
            for (unsigned j = 0; j < n; ++j) host_index(j, layer);
        if (select) {
            ++stats->select;
            selected = true;
        } else {
            stage(n, layer++);
            ++stats->route;
            selected = false;
        }
    }
    for (unsigned j = 0; j < n; ++j)
        CHECK(lane[j].cursor == lane[j].ncall, "unconsumed calls");
    CHECK(!head || *owner(LG_READ, RO(logits), n - 1) == stamp(begin + n - 1, 40), "logits");
    CHECK(layer == 40 && !bne_session_commit(&session, 0, NULL), "commit tile");
    stats->positions += n;
    ++stats->tiles;
}

static void print_counts(const char *name, const struct counts *c) {
    const struct traffic *t = &c->transfer;
    printf("\"%s\":{\"positions\":%u,\"tiles\":%u,\"route\":%u,\"select\":%u,\"finish\":%u,"
           "\"calls\":%u,\"logits\":%u,\"stream_floor\":%u,\"checked_slots\":%u,"
           "\"state_updates\":%u,\"index_appends\":%u,\"file\":%u,\"uswc_read\":%u,"
           "\"uswc_write\":%u,\"single_callbacks\":%u,\"batch_callbacks\":%u,\"avoided\":%u}",
           name, c->positions, c->tiles, c->route, c->select, c->finish, c->calls, c->head,
           c->streams, c->checked_slots, c->state_steps, c->indexed, t->file, t->read,
           t->write, t->serial, t->batches, t->avoided);
}

static unsigned number(const char *s) {
    char *end;
    unsigned long n = strtoul(s, &end, 10);
    CHECK(*s && !*end && n <= LOYAL_INDEX_CONTEXT, "integer range");
    return (unsigned)n;
}

int main(int argc, char **argv) {
    CHECK(argc == 6, "width first prompt-count decode-count mode");
    unsigned width = number(argv[1]), first = number(argv[2]), count = number(argv[3]);
    unsigned end = first + count + number(argv[4]);
    fault = argv[5];
    CHECK(width && width <= WIDTH && count && end <= LOYAL_INDEX_CONTEXT, "window bounds");
    CHECK(mode("lru") || grouped_age() || mode("age32") || mode("expired") || mode("future-kv") ||
          mode("input-alias") ||
          mode("work-alias") || mode("read-alias") || mode("retained") || mode("reversed"),
          "unknown test");
    stride[LG_WORK] = align_to(sizeof(struct held), 64);
    stride[LG_READ] = align_to(RO(logits), 64);
    stride[LG_INPUT] = align_to(IO(all), 64);
    slots = GPU_LIMIT;
    uint64_t base = arena(1, slots);
    uint64_t added = arena(width, slots) - base;
    while (arena(width, slots) > base) --slots;
    for (unsigned j = LG_WORK; j <= LG_LAST; ++j) {
        owners[j] = calloc((bytes[j] + 3) / 4, sizeof(unsigned));
        CHECK(owners[j], "owner allocation");
    }
    init_cache(mode("age32") || mode("expired") || grouped_age());
    if (grouped_age()) reserve_rows(width);
    schemas();
    lane = calloc(width, sizeof(*lane));
    idx = calloc(10, sizeof(*idx));
    CHECK(lane && idx, "graph allocation");
    /* Zero-filled, synthetic predecessor state for interior windows only. */
    for (unsigned j = 0; j < 30; ++j) conv[j] = delta[j] = first;
    for (unsigned j = 0; j < 10; ++j) key[j] = value[j] = idx[j].count = first;
    ple = first;
    CHECK(!bne_session_init(&session, loyal_bundles[0].sha256, LOYAL_INDEX_CONTEXT,
                            sizeof(struct loyal_graph_state), NULL), "session init");
    session.committed = first;
    while (session.committed < end) {
        unsigned pos = session.committed;
        bool known = pos < first + count;
        stats = known ? &prompt : &decode;
        io = &stats->transfer;
        unsigned n = known ? first + count - pos : 1;
        if (n > width) n = width;
        if (mode("age-ramp") && pos == first && n > 8) n = 8;
        if (pos < LOYAL_INDEX_MAX_IDS && pos + n > LOYAL_INDEX_MAX_IDS)
            n = LOYAL_INDEX_MAX_IDS - pos;
        tile(pos, n, !known || pos + n == first + count);
        if (grouped_age() && session.committed == first + count) release_rows();
        audit_cache();
    }
    CHECK(getchar() == EOF && !ferror(stdin), "trailing routes");
    for (unsigned j = 0; j < 30; ++j)
        CHECK(conv[j] == end && delta[j] == end, "recurrent frontier");
    for (unsigned j = 0; j < 10; ++j)
        CHECK(key[j] == end && value[j] == end && idx[j].count == end, "KV frontier");
    CHECK(ple == end && session.committed == end && !session.in_flight, "tile frontier");
    const struct loyal_transfers *a = loyal_cache_transfers(cache);
    if (a) {
        const struct traffic *p = &prompt.transfer, *d = &decode.transfer;
        CHECK(a->routes == (end - first) * 40 && a->file == p->file + d->file &&
              a->gpu_reads == p->read + d->read &&
              a->gpu_writes == p->write + d->write + p->avoided + d->avoided,
              "native traffic mismatch");
    }
    printf("{\"gpu_slots\":%u,\"host_slots\":%u,\"fixed_growth_bytes\":%" PRIu64
           ",\"gtt_bytes\":%" PRIu64 ",", slots, HOST, added, arena(width, slots));
    print_counts("prompt", &prompt);
    printf(",");
    print_counts("decode", &decode);
    puts("}");
    loyal_cache_destroy(cache);
    free(gpu); free(host); free(idx); free(lane);
    for (unsigned j = LG_WORK; j <= LG_LAST; ++j) free(owners[j]);
    return 0;
}
