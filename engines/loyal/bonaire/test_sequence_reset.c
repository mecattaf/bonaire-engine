/* SPDX-License-Identifier: GPL-3.0-only
 * External test: loyal_sequence_reset_test KERNELS PREPARED
 * Uses real verified model records, synthetic routes and mock buffers.
 * No PM4 or GPU execution. Inspect private sequence state only in this test.
 */
#include "profile.c"
#include "host.c"
#include "bonaire_mock.h"

#define CHECK(x) do { if (!(x)) { fprintf(stderr, "%s:%d: %s (%s)\n", \
    __FILE__, __LINE__, #x, e.message); return 1; } } while (0)
#define MIB (UINT64_C(1) << 20)
static int running(void *ctx) { (void)ctx; return 0; }
static int policy(void *ctx, bne_submission_policy *p, bnr_error *e) {
    (void)e;
    *p = (bne_submission_policy){ctx ? 3u : 0u, 64, 0};
    return 0;
}
int main(int argc, char **argv) {
    bnr_error e = {0};
    CHECK(argc == 3);
    bnr_caps caps = {.pci_id=0x9920, .gfx_major=7, .active_cu=17,
        .gtt_total=3623415808ull, .vram_total=1055588352, .visible_vram=1055588352,
        .timestamp_khz=27000, .ib_start_alignment=256, .ib_size_alignment=32};
    bnr_gate gate = {.expected_gtt_bytes=caps.gtt_total, .memtotal_bytes=7260979200ull,
        .os_reserve_bytes=432*MIB, .lease_check=running, .placement_aware=true,
        .gtt_package_bytes=caps.gtt_total, .vram_package_bytes=896*MIB, .vram_reserve_bytes=64*MIB,
        .host_package_bytes=256*MIB};
    gate.package_bytes=gate.gtt_package_bytes+gate.vram_package_bytes+gate.host_package_bytes;
    bnr_device *d = NULL;
    loyal_bindings *b = NULL;
    struct loyal_arena a = {0};
    CHECK(!bnr_mock_open(&caps, &gate, &d, &e));
    CHECK(!loyal_bindings_create(d, argv[1], &b, &e));
    CHECK(!loyal_arena_open(&a, d, b, 320, policy, NULL, &e));
    size_t bytes = loyal_graph_bytes(LG_SMALL, 0);
    uint8_t *small = malloc(bytes);
    struct loyal_host *loader = calloc(1,sizeof(*loader));
    CHECK(loader);
    loader->stop = running;
    CHECK(small && !asset(loader, argv[2], "source/small.safetensors",
        "32a811fded0e6cd4a4cd35b77e38e6804b5ba7acce40f4f1f039e4331a2aa98f",small,bytes));
    struct loyal_host *h = loyal_host_open(argv[2], small, bytes, a.experts, a.parts[LG_EXPERTS-1],
                                          NULL, 0, LOYAL_IO_NORMAL, running, NULL);
    free(loader);
    CHECK(h);
    /* A sentinel with no admissible dispatch estimates. */
    struct sample sentinel = {0};
    struct loyal_profile p = {.arena=&a, .device=d, .bindings=b, .samples=&sentinel, .measured=1};
    p.cost.userdata = &p;
    p.cost.estimate = estimate;
    struct loyal_input *in = a.buffers[LG_INPUT-1].bo->cpu;
    struct loyal_output *out = a.buffers[LG_READ-1].bo->cpu;
    CHECK(!loyal_host_begin(h, 0, 727, in));
    struct loyal_input saved = *in;
    out->valid = 1;
    for (unsigned j = 0; j < 8; ++j) out->ids[j] = j;
    out->qk[512] = 123.f;
    for (int l = 0; l < 40; ++l) CHECK(!loyal_host_after_wait(h, LG_ROUTE, l, 0, out, in));
    CHECK(!loyal_host_after_wait(h, LG_FINISH, 40, 0, out, in));
    CHECK(h->index[9].count == 1 && h->index[9].tail[0][0] == 123.f);
    CHECK(loyal_host_bank_stats(h)->fused_ns && loyal_storage_stats(h->pages)->fused_ns);
    uint64_t bank = loyal_host_expert_bytes(h), pages = loyal_host_page_bytes(h);
    CHECK(bank == 320ull * LOYAL_SLOT_BYTES && pages && loyal_host_input_reads(h) == 1);
    for (size_t j = a.first[LG_STATE-1]; j < a.count-2; ++j)
        memset(a.resources[j]->cpu, 0xa5, a.resources[j]->size);
    a.executor.active = true;
    CHECK(loyal_profile_reset_sequence(&p, &e) == BNR_GATE_FAILED);
    a.executor.active = false;
    a.executor.poisoned = true;
    CHECK(loyal_profile_reset_sequence(&p, &e) == BNR_GATE_FAILED);
    a.executor.poisoned = false;
    a.executor.fence.private_data = &sentinel;
    CHECK(loyal_profile_reset_sequence(&p, &e) == BNR_GATE_FAILED);
    a.executor.fence.private_data = NULL;
    a.executor.policy_userdata = &p;
    CHECK(loyal_profile_reset_sequence(&p, &e) == BNR_GOVERNOR_STOP);
    a.executor.policy_userdata = NULL;
    ++a.parts[LG_EXPERTS-1];
    CHECK(loyal_profile_reset_sequence(&p, &e) == BNR_GATE_FAILED);
    --a.parts[LG_EXPERTS-1];
    CHECK(in->codes[0] == 0xa5);
    CHECK(!loyal_profile_reset_sequence(&p, &e));
    for (size_t j = a.first[LG_STATE-1]; j < a.first[LG_INPUT-1]; ++j) {
        bnr_bo *bo = a.resources[j];
        const uint8_t *buffer = bo->cpu;
        CHECK(!buffer[0] && !memcmp(buffer, buffer + 1, bo->size - 1));
    }
    loyal_host_trace_first(h);
    CHECK(!loyal_host_reset_sequence(h));
    CHECK(!h->trace && !h->position && !h->layer && !h->index[9].count && !h->index[9].tail[0][0]);
    uint32_t next = 409;
    CHECK(!loyal_host_prefetch(h, 0, 727, &next));
    next = 17; /* The host copied the token, never the caller's pointer. */
    CHECK(!loyal_host_prefetch_ns(h) && !loyal_host_prefetch_wait_ns(h));
    CHECK(!loyal_host_begin(h, 0, 727, in));
    CHECK(!memcmp(&saved, in, sizeof(saved)));
    CHECK(h->ahead.pending && h->history.prev == 727 && h->history.older == 248044);
    CHECK(loyal_host_prefetch_ns(h) && loyal_host_prefetch_wait_ns(h));
    out->valid = 1;
    for (unsigned j = 0; j < 8; ++j) out->ids[j] = j;
    for (int l = 0; l < 40; ++l) CHECK(!loyal_host_after_wait(h, LG_ROUTE, l, 0, out, in));
    CHECK(!loyal_host_after_wait(h, LG_FINISH, 40, 0, out, in));
    CHECK(loyal_host_expert_bytes(h) == bank && loyal_host_page_bytes(h) == pages);
    CHECK(loyal_host_input_reads(h) == 1);
    CHECK(!loyal_host_prefetch(h, 1, 409, &next));
    CHECK(!loyal_host_begin(h, 1, 409, in));
    struct loyal_input second = *in;
    CHECK(h->history.prev == 409 && h->history.older == 727);
    CHECK(loyal_host_input_reads(h) == 2 && loyal_host_page_bytes(h) > pages);
    uint64_t consumed = loyal_host_page_bytes(h), service = loyal_host_prefetch_ns(h);
    for (int l = 0; l < 40; ++l) CHECK(!loyal_host_after_wait(h, LG_ROUTE, l, 1, out, in));
    CHECK(!loyal_host_after_wait(h, LG_FINISH, 40, 1, out, in));
    /* Discard an unconsumed next token. Neither its history nor its I/O
     * may appear on the next sequence. Cached verified rows may persist. */
    CHECK(h->ahead.pending && !loyal_host_reset_sequence(h));
    CHECK(!h->ahead.pending && h->history.prev == 248044 && h->history.older == 248044);
    CHECK(loyal_host_page_bytes(h) == consumed && loyal_host_input_reads(h) == 2);
    CHECK(loyal_host_prefetch_ns(h) == service);
    CHECK(!loyal_host_begin(h, 0, 727, in) && !memcmp(&saved, in, sizeof(saved)));
    for (int l = 0; l < 40; ++l) CHECK(!loyal_host_after_wait(h, LG_ROUTE, l, 0, out, in));
    CHECK(!loyal_host_after_wait(h, LG_FINISH, 40, 0, out, in));
    CHECK(!loyal_host_begin(h, 1, 409, in) && !memcmp(&second, in, sizeof(second)));
    for (int l = 0; l < 40; ++l) CHECK(!loyal_host_after_wait(h, LG_ROUTE, l, 1, out, in));
    CHECK(!loyal_host_after_wait(h, LG_FINISH, 40, 1, out, in));
    CHECK(!loyal_host_reset_sequence(h));
    CHECK(!loyal_host_prefetch(h, 0, 727, &next));
    CHECK(!loyal_host_begin(h, 0, 727, in));
    CHECK(loyal_host_reset_sequence(h) && h->poison && !h->ahead.pending);
    CHECK(loyal_host_reset_sequence(h));
    loyal_host_close(h);
    /* Wrong token, wrong position, corrupt embedding digest and immediate
     * close with a pending read all leave the mapped input untouched. */
    for (int fault = 0; fault < 4; ++fault) {
        h = loyal_host_open(argv[2], small, bytes, a.experts, a.parts[LG_EXPERTS-1],
                            NULL, 0, LOYAL_IO_NORMAL, running, NULL);
        CHECK(h);
        if (fault == 2) h->hashes[727 * 32] ^= 1;
        CHECK(!loyal_host_prefetch(h, 0, 727, NULL));
        if (fault < 3) {
            CHECK(loyal_host_begin(h, fault == 1, fault == 0 ? 17 : 727, in));
            CHECK(h->poison && !h->ahead.pending && h->history.prev == 248044);
            CHECK(!loyal_host_page_bytes(h) && !loyal_host_input_reads(h));
        }
        loyal_host_close(h);
        CHECK(!memcmp(&saved, in, sizeof(saved)));
    }
    free(small);
    CHECK(!loyal_arena_close(&a, &e));
    CHECK(!loyal_bindings_destroy(b, &e));
    bnr_mock_stats stats;
    CHECK(!bnr_mock_get_stats(d, &stats) && !stats.live_bos && !stats.submissions);
    CHECK(!bnr_device_close(d, &e));
    puts("Serial and prefetched inputs match. Reset, drain and rejection passed without submissions.");
    return 0;
}
