/* SPDX-License-Identifier: GPL-3.0-only
 * External test: loyal_group_prefetch_test PREPARED
 * Real authenticated inputs and bank, synthetic routes, CPU buffers only. */
#include "host.c"

#define CHECK(x) do { if (!(x)) { fprintf(stderr, "%d: %s\n", __LINE__, #x); return 1; } } while (0)
static int running(void *ctx) { (void)ctx; return 0; }

static struct loyal_output out[2];
static struct loyal_input in[2], expected[6];
static const uint32_t ids[] = {727, 409, 17, 1, 727, 2224};

static int finish(struct loyal_host *h, unsigned pos, bool pair) {
    for (int l = 0; l <= 40; ++l) {
        enum loyal_phase phase = l < 40 ? LG_ROUTE : LG_FINISH;
        if (pair) CHECK(!loyal_duo_wait(h, phase, l, pos, out, in));
        else CHECK(!loyal_host_after_wait(h, phase, l, pos, out, in));
    }
    return 0;
}

static int parity(struct loyal_host *h) {
    /* Snapshot the full input before each routing stage. Descriptor planes
     * are populated at LG_ROUTE, so start each reference row from init. */
    for (unsigned i = 0; i < 6; ++i) {
        *in = h->init;
        CHECK(!loyal_host_begin(h, i, ids[i], in));
        expected[i] = *in;
        CHECK(!finish(h, i, false));
    }
    CHECK(!loyal_host_reset_sequence(h));
    for (unsigned pos = 0; pos <= 2; pos += 2) {
        *in = h->init;
        uint32_t next = ids[pos+2];
        CHECK(!loyal_host_group_prefetch(h, pos, ids+pos, &next));
        next = 999;
        CHECK(!loyal_duo_begin(h, pos, ids+pos, in));
        CHECK(!memcmp(in, expected+pos, sizeof(in)));
        CHECK(h->active == 2 && h->ahead.pending && !h->ahead.group);
        CHECK(h->ahead.job.position == pos+2 && h->ahead.job.token == ids[pos+2]);
        CHECK(h->history.prev == ids[pos+1] && h->history.older == ids[pos]);
        CHECK(!finish(h, pos, true));
    }
    /* Two scalar positions are needed when prompt length is even and the
     * last input alone produces a prediction. */
    for (unsigned pos = 4; pos < 6; ++pos) {
        *in = h->init;
        CHECK(!loyal_host_prefetch(h, pos, ids[pos], pos == 4 ? ids+5 : NULL));
        CHECK(!loyal_host_begin(h, pos, ids[pos], in));
        CHECK(!memcmp(in, expected+pos, sizeof(*in)));
        CHECK(!finish(h, pos, false));
    }
    CHECK(!h->ahead.pending && loyal_host_prefetch_ns(h));
    struct loyal_host_checkpoint mark;
    CHECK(!loyal_host_mark(h, &mark, 6));
    CHECK(!loyal_host_resolve(h, &mark, 6, true));
    CHECK(!loyal_host_reset_sequence(h));

    /* A last known pair with no successor must leave a clean boundary. */
    CHECK(!loyal_host_group_prefetch(h, 0, ids, NULL));
    CHECK(!loyal_duo_begin(h, 0, ids, in) && !h->ahead.pending);
    CHECK(!finish(h, 0, true));
    CHECK(!loyal_host_mark(h, &mark, 2));
    CHECK(!loyal_host_resolve(h, &mark, 2, false));
#ifdef LOYAL_TENTATIVE
    /* Drafts keep their original two-input path. Reject row one and prove
     * row zero's history and subsequent scalar input survived rollback. */
    CHECK(!loyal_host_prefetch(h, 2, ids[2], ids+3));
    CHECK(!loyal_host_tentative_arm(h, 2));
    CHECK(!loyal_duo_begin(h, 2, ids+2, in));
    CHECK(!finish(h, 2, true));
    CHECK(!loyal_host_tentative_resolve(h, 2, false));
    CHECK(h->position == 3 && h->history.prev == ids[2] && h->history.older == ids[1]);
    *in = h->init;
    CHECK(!loyal_host_begin(h, 3, ids[3], in));
    CHECK(!memcmp(in, expected+3, sizeof(*in)) && !finish(h, 3, false));
#endif
    CHECK(!loyal_host_reset_sequence(h));
    return 0;
}

static int test_case(struct loyal_host *h, unsigned mode) {
    struct loyal_host_checkpoint mark;
    if (mode == 0) return parity(h);
    if (mode == 1) {
        CHECK(!loyal_host_mark(h, &mark, 0));
        CHECK(loyal_host_group_prefetch(h, 0, ids, ids+2));
    } else if (mode == 2) {
        uint32_t bad = 248320;
        CHECK(loyal_host_group_prefetch(h, 0, ids, &bad));
    } else if (mode == 3) {
        h->position = LOYAL_INDEX_CONTEXT-2;
        CHECK(loyal_host_group_prefetch(h, h->position, ids, ids+2));
    } else if (mode == 4) {
        h->position = LOYAL_INDEX_MAX_IDS-1;
        CHECK(loyal_host_group_prefetch(h, h->position, ids, ids+2));
    } else {
        if (mode == 5) h->hashes[ids[2]*32] ^= 1;
        CHECK(!loyal_host_group_prefetch(h, 0, ids, ids+2));
        if (mode == 6) {
            uint32_t bad[] = {ids[0], ids[1]+1};
            CHECK(loyal_duo_begin(h, 0, bad, in) && !loyal_host_input_reads(h));
        } else if (mode == 7) {
#ifdef LOYAL_TENTATIVE
            CHECK(loyal_host_tentative_arm(h, 0));
#else
            CHECK(loyal_host_begin(h, 0, ids[0], in));
#endif
        } else {
            CHECK(!loyal_duo_begin(h, 0, ids, in));
            CHECK(h->ahead.pending && loyal_host_input_reads(h) == 2);
            uint64_t pages = loyal_host_page_bytes(h), service = loyal_host_prefetch_ns(h);
            CHECK(!finish(h, 0, true) && h->ahead.pending);
            if (mode == 5) CHECK(loyal_host_begin(h, 2, ids[2], in));
            if (mode == 8) CHECK(loyal_host_mark(h, &mark, 2));
            if (mode == 9) CHECK(loyal_host_prefetch(h, 2, ids[2]+1, NULL));
            if (mode == 10) CHECK(!loyal_host_reset_sequence(h));
            CHECK(loyal_host_page_bytes(h) == pages && loyal_host_input_reads(h) == 2);
            CHECK(loyal_host_prefetch_ns(h) == service);
            if (mode == 10) return h->poison || h->ahead.pending;
        }
    }
    CHECK(h->poison && !h->ahead.pending && !h->ahead.group && !h->ahead.has_after);
    return 0;
}

int main(int argc, char **argv) {
    CHECK(argc == 2);
    size_t bytes = loyal_graph_bytes(LG_SMALL, 0);
    uint8_t *small = malloc(bytes);
    struct loyal_host *loader = calloc(1,sizeof(*loader));
    CHECK(loader && small);
    loader->stop = running;
    CHECK(!asset(loader, argv[1], "source/small.safetensors",
        "32a811fded0e6cd4a4cd35b77e38e6804b5ba7acce40f4f1f039e4331a2aa98f", small, bytes));
    free(loader);
    struct loyal_mapping slots = {malloc(336*LOYAL_SLOT_BYTES), 336};
    size_t host_bytes = 16*LOYAL_SLOT_BYTES;
    void *host = malloc(host_bytes);
    CHECK(host && slots.base);
    for (unsigned r = 0; r < 2; ++r) {
        out[r].valid = 1;
        for (unsigned i = 0; i < 8; ++i) out[r].ids[i] = i;
    }
    for (unsigned mode = 0; mode <= 10; ++mode) {
        struct loyal_host *h = loyal_host_open(argv[1], small, bytes, &slots, 1,
                                             host, host_bytes, LOYAL_IO_NORMAL, running, NULL);
        CHECK(h && !loyal_host_write_only(h, 128));
        CHECK(!test_case(h, mode));
        loyal_host_close(h);
    }
    free(host);
    free(slots.base);
    free(small);
    puts("Group input parity, scalar tail, checkpoint boundaries and drain controls passed.");
    return 0;
}
