/* SPDX-License-Identifier: GPL-3.0-only */
#include "bindings.h"
#include "bonaire_mock.h"
#include "pair_manifest.h"
#include <stdio.h>
#include <string.h>

#define CHECK(c) do { if (!(c)) { fprintf(stderr, "%d: %s (%s)\n", __LINE__, #c, e.message); return 1; } } while (0)
#define REJECT(stmt) do { bne_call bad = call; stmt; CHECK(loyal_bindings_validate(b, &bad, &e) == BNR_GATE_FAILED); } while (0)

static int lease(void *ctx) {
    (void)ctx;
    return 0;
}

int main(int argc, char **argv) {
    bnr_gate gate = {.expected_gtt_bytes = UINT64_C(1900544)*4096,
                     .memtotal_bytes = UINT64_C(7789)<<20, .os_reserve_bytes = UINT64_C(400)<<20,
                     .package_bytes = UINT64_C(8)<<20, .lease_check = lease};
    bnr_device *dev = NULL;
    bnr_error e = {0};
    loyal_bindings *b = NULL;
    CHECK(argc == 2 && !bnr_mock_open(NULL, &gate, &dev, &e));
    CHECK(!loyal_bindings_create(dev, argv[1], &b, &e));
    CHECK(loyal_bindings_code_bytes() == LOYAL_CODE_BYTES);
    CHECK(loyal_bindings_code(b)->size == LOYAL_CODE_BYTES);
    const bne_kernel *pair = loyal_bindings_find(b, "loyal_u8_pair");
    CHECK(pair && !strcmp(pair->argument_spec, "pppppp") && pair->device.kernarg_size == 48);
    CHECK(!strcmp(pair->bundle_sha256, loyal_bundles[7].sha256));
    bne_call call = {.kernel = pair, .local = {64,1,1}, .groups = {248320,1,1},
                     .position = 16382, .position_count = 2, .layer = 40,
                     .dependency = BNE_GARLIC_FLUSH_ACQUIRE, .argument_count = 6};
    for (unsigned j = 0; j < 6; ++j)
        call.arguments[j] = bne_ptr((bne_ref){j+1, 0});
    CHECK(!loyal_bindings_validate(b, &call, &e));
    REJECT(bad.position_count = 1);
    REJECT(bad.position_count = 3);
    REJECT(bad.position = 16383);
    REJECT(bad.position = UINT32_MAX);
    REJECT(bad.layer = 39);
    REJECT(bad.layer = -1);
    REJECT(bad.groups[0] = 8192);
    REJECT(bad.groups[1] = 2);
    REJECT(bad.local[0] = 128);
    REJECT(bad.argument_count = 5);
    REJECT(bad.arguments[3] = bne_u32(2048));
    REJECT(bad.arguments[2].value.ref.offset = 4);
    REJECT(bad.arguments[4].value.ref.offset = UINT64_MAX - 3);
    REJECT(bad.arguments[5] = bad.arguments[4]);
    REJECT(bad.arguments[5] = bad.arguments[2]);
    REJECT(bad.arguments[5] = bne_ptr((bne_ref){5, 248320*4-4}));
    REJECT(bad.arguments[5] = bne_ptr((bne_ref){1, 248320*2048-4}));
    static const struct { unsigned groups, layer; } shapes[] = {
        {512,0}, {640,3}, {1024,33}, {2048,1}, {4096,38}, {8192,39}, {10240,1}, {248320,40},
    };
    for (unsigned i = 0; i < sizeof(shapes)/sizeof(*shapes); ++i) {
        call.layer = shapes[i].layer;
        call.groups[0] = shapes[i].groups;
        CHECK(!loyal_bindings_validate(b, &call, &e));
        REJECT(bad.groups[0]++);
    }
    call.layer = 0;
    REJECT(bad.groups[0] = 640);
    REJECT(bad.groups[0] = 2048);
    REJECT(bad.groups[0] = 10240);
    call.layer = 3;
    REJECT(bad.groups[0] = 4096);
    call.kernel = loyal_bindings_find(b,"loyal_u8_mv");
    call.layer = 40;
    call.argument_count = 5;
    call.arguments[4] = bne_u32(2048);
    call.position_count = 1;
    CHECK(!loyal_bindings_validate(b, &call, &e));
    REJECT(bad.position_count = 2);
    CHECK(!loyal_bindings_destroy(b, &e));
    bnr_mock_stats stats;
    CHECK(!bnr_mock_get_stats(dev, &stats) && !stats.live_bos && !stats.submissions);
    CHECK(!bnr_device_close(dev, &e));
    puts("Pups two-position projection and scalar fallback binding checks passed");
    return 0;
}
