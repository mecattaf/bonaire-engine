/* SPDX-License-Identifier: GPL-3.0-only
 * CPU device double only. The mock records commands but runs NO shaders.
 * Inspect the packed copy and emulate its two buffers explicitly below. */
#include "host.c"
#include "branch.c"
#include "bonaire_mock.h"
#include <errno.h>

#define CHECK(x) do { if (!(x)) { fprintf(stderr, "%s:%d: %s (%s)\n", \
    __FILE__, __LINE__, #x, e.message); return 1; } } while (0)
#define MIB (UINT64_C(1) << 20)
static bnr_error e;
struct fixture {
    bool denied, held, disqualified;
    unsigned admissions;
};
static int running(void *ctx) { (void)ctx; return 0; }
static int lease(void *ctx) { return ((struct fixture *)ctx)->denied; }
static int policy(void *ctx, bne_submission_policy *p, bnr_error *error) {
    (void)error;
    *p = (bne_submission_policy){((struct fixture *)ctx)->held, 64, 0};
    return 0;
}
static int qualify(void *ctx, const struct loyal_execution *run, unsigned pos, bool head,
                   bnr_error *error) {
    (void)error;
    struct fixture *f = ctx;
    ++f->admissions;
    return f->disqualified || pos > run->session->committed || !head ? BNR_GATE_FAILED : 0;
}
static int no_estimate(void *ctx, const bne_call *c, uint64_t *ns, bnr_error *error) {
    (void)ctx; (void)c; (void)ns; (void)error;
    return BNR_UNSUPPORTED;
}
static int emulate(struct loyal_branch *b, bool restore) {
    uint64_t va[2];
    uint32_t count;
    bnr_bo *from = b->bo[restore ? SAVED : LIVE], *to = b->bo[restore ? LIVE : SAVED];
    CHECK(b->copy.kernargs_used == 20 && !b->copy.fence.private_data);
    const unsigned char *args = b->bo[ARGS]->cpu;
    memcpy(va, args, 16);
    memcpy(&count, args + 16, 4);
    CHECK(va[0] == from->gpu_va && va[1] == to->gpu_va && count == PREFIX / 4);
    CHECK(from->size >= PREFIX && to->size >= PREFIX && from != to);
    CHECK(!bnr_bo_cpu_write_begin(to, &e));
    memcpy(to->cpu, from->cpu, PREFIX);
    bnr_cpu_write_complete();
    return 0;
}

static int advance(struct loyal_host *h, bne_session *s, unsigned count) {
    CHECK(!bne_session_begin(s, h->position, count, &e));
    while (count--) {
        float qk[640] = {0};
        qk[512] = (float)h->position + 1;
        uint16_t ids[LOYAL_INDEX_MAX_IDS];
        for (unsigned l = 0; l < 10; ++l)
            CHECK(loyal_index_append(&h->index[l], h->position, qk, h->q[l], h->k[l], ids) > 0);
        h->history.older = h->history.prev;
        h->history.prev = h->position + 100;
        h->position++;
        h->layer = 40;
    }
    CHECK(!bne_session_commit(s, 0, &e));
    return 0;
}

static int fresh(struct loyal_execution *r) {
    static const char digest[] = "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef";
    CHECK(!bne_session_init(r->session, digest, LOYAL_INDEX_CONTEXT,
                            sizeof(struct loyal_graph_state), &e));
    r->host = calloc(1, sizeof(*r->host));
    CHECK(r->host);
    r->host->inputs = -1;
    r->host->stop = running;
    r->host->history = (struct loyal_history)LOYAL_HISTORY_INIT;
    return 0;
}

/* Replay the 54-ID qualification/evidence/2026-12-21/loyal/coding.json
 * prompt followed by seven fixed IDs. Each suffix step retires independently.
 * The optional prepared-model test exercises real host input, Engram and
 * bank reads. In both tests the routes and KV bytes are synthetic. */
static int prefix_step(struct loyal_branch *b, unsigned pos, uint32_t token,
                       struct loyal_input *captured, bool replay) {
    struct loyal_host *h = b->run.host;
    bne_session *s = b->session;
    CHECK(h->position == pos && s->committed == pos);
    if (!h->bank) return advance(h, s, 1);
    struct loyal_input *in = b->run.arena->buffers[LG_INPUT-1].bo->cpu;
    struct loyal_output *out = b->run.arena->buffers[LG_READ-1].bo->cpu;
    CHECK(!loyal_host_prefetch(h, pos, token, NULL));
    CHECK(!bne_session_begin(s, pos, 1, &e));
    CHECK(!loyal_host_begin(h, pos, token, in));
    if (captured) {
        /* Input packet and position. Cache plane offsets may legitimately change. */
        size_t bytes = offsetof(struct loyal_input, gate);
        if (replay) CHECK(!memcmp(captured, in, bytes));
        else memcpy(captured, in, bytes);
    }
    out->valid = 1;
    for (unsigned j = 0; j < 8; ++j) out->ids[j] = j;
    for (int l = 0; l < 40; ++l) {
        out->qk[512] = (float)(pos + 1);
        out->qk[513] = (float)(l + 1);
        CHECK(!loyal_host_after_wait(h, LG_ROUTE, l, pos, out, in));
    }
    CHECK(!loyal_host_after_wait(h, LG_FINISH, 40, pos, out, in));
    CHECK(!bne_session_commit(s, 0, &e));
    return 0;
}

static int prefix_roundtrip(struct loyal_branch *b) {
    enum { MARK = 53, STEPS = 8 };
    static const uint32_t tokens[] = {
        727,884,7,64,11,292,1590,198,262,460,264,478,292,271,
        727,1146,7,64,11,292,1590,198,262,460,264,471,292,271,
        727,15144,7,64,11,292,1590,198,262,460,264,348,292,271,
        727,21078,7,64,11,292,1590,198,262,460,264,593,
        292,271,727,884,7,64,11
    };
    _Static_assert(sizeof(tokens)/sizeof(*tokens) == MARK + STEPS, "suffix length");
    struct loyal_host *h = b->run.host;
    bne_session *s = b->session;
    struct loyal_index *before = malloc(sizeof(h->index)), *after = malloc(sizeof(h->index));
    struct loyal_input *packets = calloc(STEPS, sizeof(*packets));
    CHECK(before && after && packets && !h->position && !s->committed);
    unsigned j = 0;
#ifdef LOYAL_PAIR
    if (h->bank) {
        /* Match PREFIX_REPLAY. Prefetch the next known ID through 52, then
         * peel one scalar. Token 53 must never be queued across the mark. */
        struct loyal_input *in = b->run.arena->buffers[LG_INPUT-1].bo->cpu;
        struct loyal_output *out = b->run.arena->buffers[LG_READ-1].bo->cpu;
        for (; j+1 < MARK; j+=2) {
            CHECK(!loyal_host_group_prefetch(h, j, tokens+j, tokens+j+2));
            CHECK(!bne_session_begin(s, j, 2, &e));
            CHECK(!loyal_duo_begin(h, j, tokens+j, in));
            CHECK(h->ahead.pending && !h->ahead.group && !h->ahead.has_after);
            for (int l = 0; l < 40; ++l) {
                for (unsigned row = 0; row < 2; ++row) {
                    out[row].qk[512] = (float)(j+row+1);
                    out[row].qk[513] = (float)(l+1);
                }
                CHECK(!loyal_duo_wait(h, LG_ROUTE, l, j, out, in));
            }
            CHECK(!loyal_duo_wait(h, LG_FINISH, 40, j, out, in));
            CHECK(!bne_session_commit(s, 0, &e));
        }
        CHECK(j == MARK-1);
    }
#endif
    for (; j < MARK; ++j) CHECK(!prefix_step(b, j, tokens[j], NULL, false));
    CHECK(!h->ahead.pending && !h->ahead.has_next && !h->active && h->position == MARK);
    memcpy(before, h->index, sizeof(h->index));
    const struct loyal_history history = h->history;
    CHECK(history.prev == (h->bank ? 264u : 152u));
    CHECK(history.older == (h->bank ? 460u : 151u));

    unsigned char *live = b->bo[LIVE]->cpu;
    size_t suffix = offsetof(struct loyal_graph_state, k[0][MARK]);
    CHECK(suffix + STEPS * 1024 <= b->bo[LIVE]->size);
    CHECK(!bnr_bo_cpu_write_begin(b->bo[LIVE], &e));
    memset(live, 0x3f, PREFIX);
    memset(live + PREFIX, 0x11, suffix - PREFIX);
    bnr_cpu_write_complete();
    CHECK(!loyal_branch_save(b, &e) && !emulate(b, false));
    CHECK(b->marked && b->snap.committed == MARK && h->checkpoint == &b->mark);
    for (unsigned j = 0; j < STEPS; ++j)
        CHECK(!prefix_step(b, MARK+j, tokens[MARK+j], packets+j, false));
    CHECK(h->position == MARK + STEPS && s->committed == MARK + STEPS);
    memcpy(after, h->index, sizeof(h->index));
    for (unsigned l = 0; l < 10; ++l) {
        CHECK(memcmp(before[l].keys+13, after[l].keys+13, sizeof(before[l].keys[0])));
        CHECK(memcmp(before[l].keys+14, after[l].keys+14, sizeof(before[l].keys[0])));
        CHECK(memcmp(before[l].tail, after[l].tail, sizeof(before[l].tail)));
    }
    CHECK(!bnr_bo_cpu_write_begin(b->bo[LIVE], &e));
    memset(live, 0x40, PREFIX);
    memset(live + suffix, 0x22, STEPS * 1024);
    bnr_cpu_write_complete();
    CHECK(!loyal_branch_restore(b, &e) && !emulate(b, true));
    CHECK(!b->marked && !b->failed && !h->checkpoint && !h->poison && !h->active);
    CHECK(!s->pending && !s->poisoned && !s->in_flight && !h->ahead.pending && !h->ahead.has_next);
    CHECK(s->committed == MARK && h->position == MARK && h->layer == 40);
    CHECK(h->history.prev == history.prev && h->history.older == history.older);
    CHECK(!memcmp(h->index, before, sizeof(h->index)));
    CHECK(live[0] == 0x3f && !memcmp(live, live+1, PREFIX-1));
    /* Only the recurrence is restored. The valid KV prefix survives and
     * rejected KV remains beyond the restored logical attention frontier. */
    CHECK(live[PREFIX] == 0x11 && live[suffix-1] == 0x11);
    CHECK(live[suffix] == 0x22 && live[suffix+STEPS*1024-1] == 0x22);
    CHECK(!loyal_branch_save(b, &e) && !emulate(b, false));
    for (unsigned j = 0; j < STEPS; ++j)
        CHECK(!prefix_step(b, MARK+j, tokens[MARK+j], packets+j, true));
    CHECK(!loyal_branch_accept(b, &e) && !h->checkpoint && !b->marked);
    CHECK(s->committed == MARK+STEPS && h->position == MARK+STEPS);
    CHECK(!memcmp(h->index, after, sizeof(h->index)));
    free(before);
    free(after);
    free(packets);
    printf("Pups prefix 53->61->53->61, exact indexes and history (%s)\n",
           h->bank ? "verified input packets, synthetic routes" : "mock inputs");
    return 0;
}

static int exercise(struct loyal_execution *r, const char *kernels) {
    struct loyal_branch *b = NULL;
    struct fixture *f = r->ctx;
    struct loyal_arena *a = r->arena;
    bnr_device *d = a->executor.device;
    CHECK(!fresh(r));
    CHECK(loyal_branch_gtt_bytes() == 66580480);
    CHECK(loyal_branch_open(r, "/nonexistent", &b, &e) && !b);
    CHECK(!bnr_mock_fail_after(d, 1, EIO));
    CHECK(loyal_branch_open(r, kernels, &b, &e) && !b);
    size_t index = a->first[LG_STATE-1];
    ++a->first[LG_STATE-1];
    CHECK(loyal_branch_open(r, kernels, &b, &e) && !b);
    a->first[LG_STATE-1] = index;
    a->executor.active = true;
    CHECK(loyal_branch_open(r, kernels, &b, &e) && !b);
    a->executor.active = false;
    f->held = true;
    CHECK(loyal_branch_open(r, kernels, &b, &e) == BNR_GOVERNOR_STOP && !b);
    f->held = false;
    CHECK(!loyal_branch_open(r, kernels, &b, &e));
    struct loyal_host *h = r->host;
    CHECK(!advance(h, r->session, 3));
    unsigned char *live = b->bo[LIVE]->cpu;
    live[0] = 0x7d;
    live[PREFIX - 1] = 0x86;
    live[PREFIX] = 0x12;
    CHECK(!loyal_branch_save(b, &e) && !emulate(b, false));
    CHECK(!advance(h, r->session, 2));
    CHECK(h->index[9].keys[0][0] != 0 && h->index[9].tail[0][0] == 5);
    live[0] = 0;
    live[PREFIX - 1] = 0;
    live[PREFIX] = 0x33;
    h->page_bytes += 8192;
    CHECK(!loyal_branch_restore(b, &e) && !emulate(b, true));
    CHECK(live[0] == 0x7d && live[PREFIX - 1] == 0x86 && live[PREFIX] == 0x33);
    CHECK(r->session->committed == 3 && h->position == 3 && h->page_bytes == 8192);
    CHECK(h->history.prev == 102 && h->history.older == 101 && !h->checkpoint);
    for (unsigned l = 0; l < 10; ++l) {
        CHECK(h->index[l].count == 3 && h->index[l].keys[0][0] == 0);
        for (unsigned j = 0; j < 3; ++j) CHECK(h->index[l].tail[j][0] == j + 1);
    }
    CHECK(!loyal_branch_save(b, &e) && !advance(h, r->session, 2));
    CHECK(!loyal_branch_accept(b, &e) && r->session->committed == 5 && !h->checkpoint);
    CHECK(h->history.prev == 104 && h->index[9].count == 5 && h->index[9].keys[0][0] != 0);
    bnr_mock_stats st;
    CHECK(!bnr_mock_get_stats(d, &st) && st.submissions == 3);
    CHECK(!loyal_branch_close(b, &e));
    CHECK(!loyal_host_reset_sequence(h) && !bne_session_reset(r->session, &e));
    CHECK(!loyal_branch_open(r, kernels, &b, &e));
    CHECK(!prefix_roundtrip(b) && !loyal_branch_close(b, &e));
    loyal_host_close(h);
    return 0;
}

static int negatives(struct loyal_execution *r, const char *kernels) {
    bnr_device *d = r->arena->executor.device;
    struct fixture *f = r->ctx;
    for (int j = 0; j < 9; ++j) {
        struct loyal_branch *b = NULL;
        CHECK(!fresh(r) && !loyal_branch_open(r, kernels, &b, &e));
        CHECK(!loyal_branch_save(b, &e));
        CHECK(!advance(r->host, r->session, 2));
        uint64_t va = b->bo[SAVED]->gpu_va;
        if (j == 0) r->host->index[2].count--;
        if (j == 1) r->session->package_sha256[0] = 'a';
        if (j == 2) f->denied = true;
        if (j == 3) b->bo[SAVED]->gpu_va = b->bo[LIVE]->gpu_va + PAGE;
        if (j == 4) r->session->in_flight = true;
        if (j == 5) f->disqualified = true;
        if (j == 6) f->held = true;
        if (j == 7) b->bo[SAVED]->size--;
        if (j == 8) CHECK(!bnr_mock_set_completion(d, false, 0, 0));
        CHECK(loyal_branch_restore(b, &e));
        CHECK(b->failed && r->session->poisoned && r->host->poison && !r->host->checkpoint);
        CHECK(r->session->committed == 2 && loyal_branch_accept(b, &e));
        f->denied = f->held = f->disqualified = false;
        b->bo[SAVED]->gpu_va = va;
        b->bo[SAVED]->size = PREFIX;
        if (j == 8) {
            CHECK(b->copy.fence.private_data && loyal_branch_close(b, &e));
            CHECK(bnr_bo_cpu_write_begin(b->bo[LIVE], &e));
            CHECK(loyal_branch_retire(b, 0, &e));
            CHECK(!bnr_mock_set_completion(d, true, 0, 0));
            CHECK(!loyal_branch_retire(b, BRANCH_WAIT_NS, &e));
            CHECK(!b->copy.fence.private_data && r->session->poisoned);
        }
        CHECK(!loyal_branch_close(b, &e));
        loyal_host_close(r->host);
    }
    return 0;
}

#ifdef LOYAL_TENTATIVE
static int tentative_errors(struct loyal_execution *r) {
    for (unsigned j = 0; j < 5; ++j) {
        CHECK(!fresh(r));
        struct loyal_host *h = r->host;
        if (j == 0) {
            h->position = LOYAL_INDEX_MAX_IDS - 1;
            h->layer = 40;
            for (unsigned l = 0; l < 10; ++l) h->index[l].count = h->position;
            CHECK(loyal_host_tentative_arm(h, h->position));
        } else {
            CHECK(!loyal_host_tentative_arm(h, 0));
            if (j == 1) CHECK(loyal_host_tentative_arm(h, 0));
            if (j == 2) CHECK(loyal_host_tentative_resolve(h, 0, true));
            if (j == 3) {
                struct loyal_input in = {0};
                CHECK(loyal_host_begin(h, 0, 0, &in));
            }
            if (j == 4) {
                h->position = 2;
                CHECK(loyal_host_prefetch(h, 2, 1, NULL));
            }
        }
        CHECK(h->poison && !h->checkpoint);
        loyal_host_close(h);
    }
    return 0;
}

/* Compare every index byte against independent serial appends. Include
 * both sides of group completion and the sparse selector at context end. */
static int tentative_rows(struct loyal_host *h, struct loyal_input in[2],
                          struct loyal_output out[2]) {
    const unsigned positions[] = {0, 1, 2, 3, 2052, 2053, 2054, 2055, 16382};
    const uint32_t ids[] = {727, 409};
    struct loyal_index *ref = malloc(sizeof(h->index));
    CHECK(ref);
    for (unsigned i = 0; i < sizeof(positions) / sizeof(*positions); ++i) {
        unsigned pos = positions[i];
        for (unsigned accept = 0; accept <= 1; ++accept) {
            h->position = pos;
            h->layer = pos ? 40 : 0;
            h->history = (struct loyal_history){271, 198};
            memset(h->index, 0, sizeof(h->index));
            for (unsigned l = 0; l < 10; ++l) {
                h->index[l].count = pos;
                for (unsigned j = 0; j < pos % LOYAL_INDEX_GROUP; ++j)
                    h->index[l].tail[j][0] = (float)(1 + j + l);
            }
            memcpy(ref, h->index, sizeof(h->index));
            out[0].qk[512] = 15;
            out[1].qk[512] = 17;
            for (unsigned l = 0; l < 10; ++l)
                for (unsigned j = 0; j <= accept; ++j) {
                    uint16_t selected[LOYAL_INDEX_MAX_IDS];
                    CHECK(loyal_index_append(&ref[l], pos+j, out[j].qk,
                                             h->q[l], h->k[l], selected) > 0);
                }
            if (!accept) CHECK(!loyal_host_prefetch(h, pos, ids[0], ids + 1));
            CHECK(!loyal_host_tentative_arm(h, pos));
            if (accept) CHECK(!loyal_host_prefetch(h, pos, ids[0], ids + 1));
            CHECK(!loyal_duo_begin(h, pos, ids, in));
            for (int l = 0; l < 40; ++l) {
                if (l % 4 == 3 && pos >= LOYAL_INDEX_MAX_IDS)
                    CHECK(!loyal_duo_wait(h, LG_SELECT, l, pos, out, in));
                CHECK(!loyal_duo_wait(h, LG_ROUTE, l, pos, out, in));
            }
            CHECK(!loyal_duo_wait(h, LG_FINISH, 40, pos, out, in));
            CHECK(!loyal_host_tentative_resolve(h, pos, accept));
            CHECK(!h->checkpoint && !h->ahead.pending && h->position == pos + 1 + accept);
            CHECK(h->history.prev == ids[accept] && h->history.older == (accept ? ids[0] : 271));
            CHECK(!memcmp(ref, h->index, sizeof(h->index)));
        }
    }
    CHECK(loyal_host_tentative_resolve(h, 16382, false) && h->poison);
    free(ref);
    puts("Pups tentative host: 18 decisions, exact serial indexes + history through 16384");
    return 0;
}
#endif

#ifdef LOYAL_PAIR
/* Optional external check with verified v2 rows and bank bytes. Synthetic
 * route IDs force duplicate reuse. No model or target logits are inferred. */
static int prepared_host(struct loyal_execution *r, const char *kernels, const char *dir) {
    CHECK(!fresh(r));
    size_t bytes = loyal_graph_bytes(LG_SMALL, 0), pool_bytes = 384 * LOYAL_SLOT_BYTES;
    void *small = malloc(bytes), *pool = malloc(pool_bytes);
    CHECK(pool && small && !asset(r->host, dir, "source/small.safetensors",
        "32a811fded0e6cd4a4cd35b77e38e6804b5ba7acce40f4f1f039e4331a2aa98f", small, bytes));
    loyal_host_close(r->host);
    struct loyal_arena *a = r->arena;
    r->host = loyal_host_open(dir, small, bytes, a->experts, a->parts[LG_EXPERTS - 1],
                              pool, pool_bytes, LOYAL_IO_RANDOM, running, NULL);
    free(small);
    struct loyal_host *h = r->host;
    CHECK(h && !loyal_host_write_only(h, 128));
    struct loyal_branch *b = NULL;
    CHECK(!loyal_branch_open(r, kernels, &b, &e));
    struct loyal_input *in = a->buffers[LG_INPUT - 1].bo->cpu;
    struct loyal_output *out = a->buffers[LG_READ - 1].bo->cpu;
    for (unsigned j = 0; j < 2; ++j) {
        out[j].valid = 1;
        for (unsigned i = 0; i < 8; ++i) out[j].ids[i] = i;
    }
    const uint32_t ids[2] = {727, 409};
    CHECK(!loyal_branch_save(b, &e) && !emulate(b, false));
    CHECK(!loyal_host_prefetch(h, 0, ids[0], ids + 1));
    CHECK(!bne_session_begin(r->session, 0, 2, &e));
    CHECK(!loyal_duo_begin(h, 0, ids, in));
    for (int l = 0; l < 40; ++l) CHECK(!loyal_duo_wait(h, LG_ROUTE, l, 0, out, in));
    CHECK(!loyal_duo_wait(h, LG_FINISH, 40, 0, out, in));
    CHECK(!bne_session_commit(r->session, 0, &e));
    CHECK(h->history.prev == 409 && h->history.older == 727 && !h->ahead.pending);
    struct loyal_input rows[2];
    memcpy(rows, in, sizeof(rows));
    uint64_t bank = loyal_host_expert_bytes(h), pages = loyal_host_page_bytes(h);
    CHECK(bank == 320ull * LOYAL_SLOT_BYTES && pages && loyal_host_input_reads(h) == 2);
    CHECK(!loyal_host_prefetch(h, 2, 1, NULL) && h->ahead.pending);
    CHECK(!loyal_branch_restore(b, &e) && !emulate(b, true));
    CHECK(!h->ahead.pending && h->history.prev == 248044 && h->history.older == 248044);
    CHECK(!h->index[0].count && !h->position && !r->session->committed);
    for (unsigned j = 0; j < 2; ++j) {
        CHECK(!bne_session_begin(r->session, j, 1, &e));
        CHECK(!loyal_host_begin(h, j, ids[j], in));
        CHECK(!memcmp(in, &rows[j], offsetof(struct loyal_input, gate)));
        for (int l = 0; l < 40; ++l) CHECK(!loyal_host_after_wait(h, LG_ROUTE, l, j, out, in));
        CHECK(!loyal_host_after_wait(h, LG_FINISH, 40, j, out, in));
        CHECK(!bne_session_commit(r->session, 0, &e));
    }
    CHECK(loyal_host_expert_bytes(h) == bank && loyal_host_page_bytes(h) == pages);
    CHECK(loyal_host_input_reads(h) == 2 && h->history.prev == 409 && h->history.older == 727);
    CHECK(!loyal_branch_close(b, &e));
    CHECK(!loyal_host_reset_sequence(h) && !bne_session_reset(r->session, &e));
    CHECK(!loyal_branch_open(r, kernels, &b, &e));
    CHECK(!prefix_roundtrip(b) && !loyal_branch_close(b, &e));
#ifdef LOYAL_TENTATIVE
    CHECK(!tentative_rows(h, in, out));
#endif
    loyal_host_close(h);
    free(pool);
    puts("Pups v2 host pair: input replay identical, authenticated cache retained, lookahead drained");
    return 0;
}
#endif

int main(int argc, char **argv) {
#ifdef LOYAL_PAIR
    CHECK(argc == 2 || argc == 3);
#else
    CHECK(argc == 2);
#endif
    struct fixture f = {0};
    bnr_caps caps = {.pci_id=0x9920, .gfx_major=7, .active_cu=17,
        .gtt_total=3623415808ull, .vram_total=1055588352, .visible_vram=1055588352,
        .timestamp_khz=27000, .ib_start_alignment=256, .ib_size_alignment=32};
    bnr_gate gate = {.expected_gtt_bytes=caps.gtt_total, .memtotal_bytes=7260979200ull,
        .os_reserve_bytes=432*MIB, .lease_check=lease, .lease_userdata=&f, .placement_aware=true,
        .gtt_package_bytes=caps.gtt_total, .vram_package_bytes=896*MIB, .vram_reserve_bytes=64*MIB,
        .host_package_bytes=256*MIB};
    gate.package_bytes=gate.gtt_package_bytes+gate.vram_package_bytes+gate.host_package_bytes;
    bnr_device *d = NULL;
    loyal_bindings *bindings = NULL;
    struct loyal_arena arena = {0};
    CHECK(!bnr_mock_open(&caps, &gate, &d, &e));
    CHECK(!bnr_device_reserve_ib(d, 4096, &e));
    CHECK(!loyal_bindings_create(d, argv[1], &bindings, &e));
    CHECK(!loyal_arena_open(&arena, d, bindings, 320, policy, &f, &e));
    bne_session session;
    bne_cost_profile cost = {.estimate=no_estimate};
    struct loyal_execution run = {.arena=&arena, .bindings=bindings, .session=&session, .cost=&cost,
        .max_submission_ns=BRANCH_CAP_NS, .wait_timeout_ns=BRANCH_WAIT_NS, .qualify=qualify, .ctx=&f};
    CHECK(!exercise(&run, argv[1]));
#ifdef LOYAL_PAIR
    if (argc == 3) CHECK(!prepared_host(&run, argv[1], argv[2]));
#endif
#ifdef LOYAL_TENTATIVE
    CHECK(!tentative_errors(&run));
#endif
    CHECK(!negatives(&run, argv[1]));
    CHECK(!loyal_arena_close(&arena, &e));
    CHECK(!loyal_bindings_destroy(bindings, &e));
    CHECK(!bnr_device_close(d, &e));
    puts("Pups branch mock: pinned ABI, copy ranges, rewind, accept, host state and failure gates OK");
    return 0;
}
