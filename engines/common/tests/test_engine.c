/* SPDX-License-Identifier: GPL-3.0-only */
#include "bonaire_mock.h"
#include "engine.h"
#include "stream.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define CHECK(c)                                                                                   \
    do {                                                                                           \
        if (!(c)) {                                                                                \
            fprintf(stderr, "%s:%d: %s\n", __FILE__, __LINE__, #c);                                \
            return 1;                                                                              \
        }                                                                                          \
    } while (0)
typedef struct {
    unsigned calls, level, cap, gap;
    bool stop_after_gap;
    bne_buffer *remap;
} policy_context;
static int policy(void *userdata, bne_submission_policy *p, bnr_error *e) {
    (void)e;
    policy_context *c = userdata;
    if (c->remap)
        c->remap->offset += 16;
    ++c->calls;
    *p = (bne_submission_policy){
        .level = c->level, .max_prefill_tokens = c->cap, .idle_gap_ms = c->gap};
    if (c->stop_after_gap && c->calls > 1)
        p->level = 3;
    return 0;
}
static int lease(void *unused) {
    (void)unused;
    return 0;
}
static int fake_address(void *unused, bne_ref r, uint64_t *address, bnr_error *e) {
    (void)unused;
    (void)e;
    *address = ((uint64_t)r.buffer << 36) + r.offset;
    return 0;
}
static int synthetic_cost(void *userdata, const bne_call *call, uint64_t *cost, bnr_error *e) {
    (void)call;
    (void)e;
    *cost = *(const uint64_t *)userdata;
    return 0;
}
static unsigned packed_checks;
static int packed_cost(void *userdata, const bne_executor *x, const bne_call *call,
                       const unsigned char *args, size_t bytes, uint64_t *cost, bnr_error *e) {
    unsigned char expected[BNE_MAX_KERNARG_BYTES];
    size_t n;
    bne_buffer_table table = x->table;
    CHECK(!bne_call_pack(call, bne_resolve_buffer, &table, expected, sizeof(expected), &n, e));
    CHECK(n == bytes && !memcmp(args, expected, n));
    ++packed_checks;
    return synthetic_cost(userdata, call, cost, e);
}
static int typed_args(void) {
    bne_kernel k = {.symbol = "example", .argument_spec = "puqf"};
    bne_call c = {.kernel = &k,
                  .groups = {1, 1, 1},
                  .local = {256, 1, 1},
                  .dependency = BNE_GARLIC_FLUSH_ACQUIRE,
                  .argument_count = 4};
    c.arguments[0] = bne_ptr((bne_ref){7, 128});
    c.arguments[1] = bne_u32(0xabcdef01);
    c.arguments[2] = bne_u64(66 * 1024 * 1024);
    c.arguments[3] = bne_f32(-0.25f);
    bnr_error e = {0};
    unsigned char packed[64];
    size_t used;
    CHECK(!bne_call_pack(&c, fake_address, NULL, packed, sizeof(packed), &used, &e));
    CHECK(used == 28);
    uint64_t address, scalar;
    memcpy(&address, packed, 8);
    memcpy(&scalar, packed + 16, 8);
    CHECK(address == ((UINT64_C(7) << 36) + 128));
    CHECK(scalar == 66 * 1024 * 1024);
    CHECK(!packed[12] && !packed[13] && !packed[14] && !packed[15]);
    c.arguments[2] = bne_ptr((bne_ref){66, 0});
    CHECK(bne_call_pack(&c, fake_address, NULL, packed, sizeof(packed), &used, &e) == 10);
    c.arguments[2] = bne_u64(1);
    c.arguments[0] = bne_ptr((bne_ref){0, 0});
    CHECK(bne_call_pack(&c, fake_address, NULL, packed, sizeof(packed), &used, &e) == 10);
    c.arguments[0] = bne_nullable_ptr((bne_ref){0, 0});
    CHECK(!bne_call_pack(&c, fake_address, NULL, packed, sizeof(packed), &used, &e));
    return 0;
}
static int executor(void) {
    bnr_gate gate = {.expected_gtt_bytes = UINT64_C(1900544) * 4096,
                     .memtotal_bytes = UINT64_C(7789) << 20,
                     .os_reserve_bytes = UINT64_C(400) << 20,
                     .package_bytes = UINT64_C(8) << 20,
                     .lease_check = lease};
    bnr_device *d = NULL;
    bnr_error e = {0};
    CHECK(!bnr_mock_open(NULL, &gate, &d, &e));
    bnr_bo *resources[5] = {0};
    const enum bnr_usage uses[] = {BNR_CODE, BNR_KERNARGS, BNR_READBACK, BNR_WORKSPACE,
                                   BNR_WORKSPACE};
    for (unsigned i = 0; i < 5; ++i)
        CHECK(!bnr_bo_alloc(d, 4096, 4096, i == 2 ? BNR_GTT_CACHED : BNR_GTT_USWC, uses[i],
                            &resources[i], &e));
    bne_buffer buffers[] = {{.id = 1, .bo = resources[3], .bytes = 4096},
                            {.id = 2, .bo = resources[4], .offset = 128, .bytes = 2048}};
    bne_buffer_table table = {buffers, 2};
    uint64_t address;
    CHECK(!bne_resolve_buffer(&table, (bne_ref){2, 32}, &address, &e));
    CHECK(address == resources[4]->gpu_va + 160);
    CHECK(bne_resolve_buffer(&table, (bne_ref){2, 2048}, &address, &e) == 10);
    CHECK(bne_resolve_buffer(&table, (bne_ref){3, 0}, &address, &e) == 10);
    policy_context p = {.level = 0, .cap = 16};
    bne_executor x;
    uint32_t ib[8192];
    CHECK(!bne_executor_init(&x, d, table, resources[1], resources[2], resources, 5, ib, 8192,
                             policy, &p, &e));
    bne_kernel k = {.symbol = "add",
                    .argument_spec = "ppu",
                    .device = {.gpu_entry = resources[0]->gpu_va,
                               .rsrc1 = 11272256,
                               .rsrc2 = 140,
                               .user_sgprs = 6,
                               .kernarg_sgpr = 4,
                               .kernarg_size = 20,
                               .local = {256, 1, 1}}};
    bne_arg a[] = {bne_ptr((bne_ref){1, 0}), bne_ptr((bne_ref){2, 0}), bne_u32(256)};
    bne_sink sink = {bne_executor_emit, &x};
    CHECK(!bne_executor_begin(&x, &e));
    CHECK(!bne_call_emit(sink, &k, 0, 0, 1, 256, a, 3, &e));
    CHECK(!bne_executor_submit(&x, 1, 0, 1000000, &e));
    CHECK(bne_executor_begin(&x, &e) == 20);
    CHECK(!bne_executor_wait(&x, 1000000, &e));
    bnr_mock_stats stats;
    CHECK(!bnr_mock_get_stats(d, &stats));
    CHECK(stats.submissions == 1);
    p.level = 1;
    p.cap = 2;
    CHECK(!bne_executor_begin(&x, &e));
    CHECK(!bne_call_emit(sink, &k, 0, 1, 1, 256, a, 3, &e));
    CHECK(bne_executor_submit(&x, 1, 3, 1000000, &e) == 40);
    CHECK(!bne_executor_discard(&x, &e));
    p.level = 2;
    p.cap = 16;
    p.gap = 1;
    p.calls = 0;
    p.stop_after_gap = true;
    CHECK(!bne_executor_begin(&x, &e));
    CHECK(!bne_call_emit(sink, &k, 0, 1, 1, 256, a, 3, &e));
    CHECK(bne_executor_submit(&x, 1, 0, 1000000, &e) == 40);
    CHECK(p.calls == 2);
    CHECK(!bne_executor_discard(&x, &e));
    p.level = 0;
    p.stop_after_gap = false;
    p.gap = 0;
    uint64_t cost = 200000000;
    const char *profile_hash = "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef";
    bne_cost_profile profile = {profile_hash, synthetic_cost, &cost, 100000000};
    bne_stream_options options = {500000000, 1000000, 8, 1};
    bne_stream planned, streamed;
    CHECK(!bne_stream_init(&planned, &x, &profile, &options, true, &e));
    bne_sink plan_sink = {bne_stream_emit, &planned};
    for (unsigned i = 0; i < 5; ++i)
        CHECK(!bne_call_emit(plan_sink, &k, 0, i, 1, 256, a, 3, &e));
    CHECK(!bne_stream_finish(&planned, &e));
    CHECK(planned.stats.calls == 5 && planned.stats.submissions == 3 &&
          planned.stats.max_submission_ns == 500000000 && !x.active);
    CHECK(!bne_stream_init(&streamed, &x, &profile, &options, false, &e));
    bne_sink stream_sink = {bne_stream_emit, &streamed};
    for (unsigned i = 0; i < 5; ++i)
        CHECK(!bne_call_emit(stream_sink, &k, 0, i, 1, 256, a, 3, &e));
    CHECK(!bne_stream_finish(&streamed, &e));
    CHECK(!memcmp(&planned.stats, &streamed.stats, sizeof(planned.stats)));
    CHECK(!bnr_mock_get_stats(d, &stats) && stats.submissions == 4);
    const struct bne_packed_estimator fast = {synthetic_cost, packed_cost};
    x.packed_estimator = &fast;
    CHECK(!bne_stream_init(&planned, &x, &profile, &options, true, &e));
    CHECK(!bne_stream_init(&streamed, &x, &profile, &options, false, &e));
    a[1] = bne_ptr((bne_ref){2, 2048});
    CHECK(bne_call_emit(plan_sink, &k, 0, 0, 1, 256, a, 3, &e) == 10);
    CHECK(!packed_checks);
    for (unsigned i = 0; i < 5; ++i) {
        a[1] = bne_ptr((bne_ref){2, i * 4});
        CHECK(!bne_call_emit(plan_sink, &k, 0, i, 1, 256, a, 3, &e));
    }
    CHECK(!bne_stream_finish(&planned, &e));
    for (unsigned i = 0; i < 5; ++i) {
        a[1] = bne_ptr((bne_ref){2, i * 4});
        CHECK(!bne_call_emit(stream_sink, &k, 0, i, 1, 256, a, 3, &e));
        memcpy(&address, (unsigned char *)x.kernargs->cpu + (i % 2) * 64 + 8, 8);
        CHECK(address == resources[4]->gpu_va + 128 + i * 4);
    }
    CHECK(!bne_stream_finish(&streamed, &e) && packed_checks == 10);
    CHECK(!memcmp(&planned.stats, &streamed.stats, sizeof(planned.stats)));
    /* A callback during a drain redirects a valid binding. Neither the old
     * address nor an unmeasured replacement may reach the next submission. */
    CHECK(!bne_stream_init(&streamed, &x, &profile, &options, false, &e));
    for (unsigned i = 0; i < 2; ++i)
        CHECK(!bne_call_emit(stream_sink, &k, 0, i, 1, 256, a, 3, &e));
    p.remap = &buffers[1];
    CHECK(bne_call_emit(stream_sink, &k, 0, 2, 1, 256, a, 3, &e) == 10);
    CHECK(!x.active && streamed.stats.submissions == 1);
    CHECK(!bne_executor_discard(&x, &e));
    p.remap = NULL;
    buffers[1].offset = 128;
    a[1] = bne_ptr((bne_ref){2, 0});
    cost = 500000001;
    CHECK(!bne_stream_init(&planned, &x, &profile, &options, true, &e));
    CHECK(bne_call_emit(plan_sink, &k, 0, 0, 1, 256, a, 3, &e) == 30);
    cost = 0;
    CHECK(bne_call_emit(plan_sink, &k, 0, 0, 1, 256, a, 3, &e) == 30);
    profile.sha256 = "missing";
    CHECK(bne_stream_init(&planned, &x, &profile, &options, true, &e) == 30);
    profile.sha256 = profile_hash;
    cost = 1;
    /* IB capacity can require drains independently of the GPU cost. */
    x.ib.capacity_dw = 256;
    CHECK(!bne_stream_init(&planned, &x, &profile, &options, true, &e));
    for (unsigned i = 0; i < 5; ++i)
        CHECK(!bne_call_emit(plan_sink, &k, 0, i, 1, 256, a, 3, &e));
    CHECK(!bne_stream_finish(&planned, &e));
    CHECK(planned.stats.submissions == 3);
    x.ib.capacity_dw = 8192;
    /* Sixty-five aligned argument records exceed the actual 4KiB arena. */
    CHECK(!bne_stream_init(&planned, &x, &profile, &options, true, &e));
    for (unsigned i = 0; i < 65; ++i)
        CHECK(!bne_call_emit(plan_sink, &k, 0, i, 1, 256, a, 3, &e));
    CHECK(!bne_stream_finish(&planned, &e));
    CHECK(planned.stats.submissions == 2);
    CHECK(!bne_stream_init(&streamed, &x, &profile, &options, false, &e));
    for (unsigned i = 0; i < 65; ++i)
        CHECK(!bne_call_emit(stream_sink, &k, 0, i, 1, 256, a, 3, &e));
    CHECK(!bne_stream_finish(&streamed, &e));
    CHECK(!memcmp(&planned.stats, &streamed.stats, sizeof(planned.stats)));
    /* A policy stop after one drain retains the partial-transition evidence. */
    cost = 200000000;
    p.calls = 0;
    p.stop_after_gap = true;
    CHECK(!bne_stream_init(&streamed, &x, &profile, &options, false, &e));
    for (unsigned i = 0; i < 4; ++i)
        CHECK(!bne_call_emit(stream_sink, &k, 0, i, 1, 256, a, 3, &e));
    CHECK(bne_call_emit(stream_sink, &k, 0, 4, 1, 256, a, 3, &e) == 40);
    CHECK(streamed.stats.submissions == 1 && x.active && !x.fence.private_data);
    CHECK(!bne_executor_discard(&x, &e));
    p.stop_after_gap = false;
    CHECK(!bne_executor_begin(&x, &e));
    k.device.kernarg_size = 24;
    CHECK(bne_call_emit(sink, &k, 0, 1, 1, 256, a, 3, &e) == 10);
    CHECK(!bne_executor_discard(&x, &e));
    for (unsigned i = 0; i < 5; ++i)
        CHECK(!bnr_bo_free(resources[i], &e));
    CHECK(!bnr_device_close(d, &e));
    return 0;
}
static int states(void) {
    bne_session s;
    bnr_error e = {0};
    const char *hash = "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef";
    CHECK(!bne_session_init(&s, hash, 16384, 1024, &e));
    CHECK(!bne_session_begin(&s, 0, 64, &e));
    bne_snapshot shot;
    CHECK(bne_session_snapshot(&s, &shot, &e) == 10);
    CHECK(bne_session_begin(&s, 0, 1, &e) == 10);
    CHECK(!bne_session_commit(&s, 0, &e));
    CHECK(s.committed == 64);
    CHECK(!bne_session_snapshot(&s, &shot, &e));
    CHECK(!bne_session_begin(&s, 64, 1, &e));
    CHECK(bne_session_commit(&s, 20, &e) == 20);
    CHECK(s.poisoned);
    CHECK(bne_session_restore(&s, &shot, &e) == 10);
    CHECK(!bne_session_reset(&s, &e));
    CHECK(!bne_session_restore(&s, &shot, &e));
    CHECK(s.committed == 64);
    shot.package_sha256[0] = 'f';
    CHECK(bne_session_restore(&s, &shot, &e) == 10);
    CHECK(bne_session_init(&s, hash, 32768, 1024, &e) == 10);
    return 0;
}
int main(void) {
    if (typed_args() || executor() || states())
        return 1;
    puts("typed buffer bindings, static kernel ABI, policy shedding, fencing and session ownership "
         "pass");
    return 0;
}
