/* SPDX-License-Identifier: GPL-3.0-only
 * External test: loyal_upload_test KERNELS DIAG_LINUX_BUNDLE PREPARED
 * Run only on a host with a complete v2 model and sufficient memory.
 * A mock checksum MUST reject the upload despite exact CPU byte matches.
 */
#include "upload.h"
#include "upload_pins.h"
#include "bonaire_mock.h"
#include <stdio.h>
#include <stdatomic.h>
#include <stdlib.h>
#include <string.h>

#define CHECK(test) do { if (!(test)) { fprintf(stderr, "%s:%d: %s (%s)\n", \
    __FILE__, __LINE__, #test, e.message); return 1; } } while (0)
#define MIB (UINT64_C(1) << 20)

static int after_reads(void *ctx) {
    return atomic_fetch_add((atomic_int *)ctx, 1) >= 24;
}
static int stop(void *ctx) { return *(int *)ctx; }

static int policy(void *ctx, bne_submission_policy *p, bnr_error *error) {
    (void)error;
    *p = (bne_submission_policy){0, 64, 0};
    return stop(ctx) ? BNR_GOVERNOR_STOP : BNR_OK;
}

static int cost(void *ctx, const bne_call *call, uint64_t *ns, bnr_error *error) {
    (void)error;
    if (!bnr_device_caps(ctx)->mock || strcmp(call->kernel->symbol, "checksum_u32"))
        return BNR_UNSUPPORTED;
    *ns = 1000000;
    return BNR_OK;
}

int main(int argc, char **argv) {
    bnr_error e = {0};
    CHECK(argc == 4);
    int cancel = 0;
    bnr_caps caps = {.pci_id = 0x9920, .gfx_major = 7, .active_cu = 17,
                     .gtt_total = 3623415808, .vram_total = 1055588352,
                     .visible_vram = 1055588352, .timestamp_khz = 27000,
                     .ib_start_alignment = 256, .ib_size_alignment = 32};
    bnr_gate gate = {.expected_gtt_bytes = caps.gtt_total, .memtotal_bytes = 7260979200,
                     .os_reserve_bytes = 432 * MIB, .lease_check = stop, .lease_userdata = &cancel,
                     .placement_aware = true, .gtt_package_bytes = caps.gtt_total,
                     .vram_package_bytes = 896 * MIB, .vram_reserve_bytes = 64 * MIB,
                     .host_package_bytes = 128 * MIB};
    gate.package_bytes = gate.gtt_package_bytes + gate.vram_package_bytes + gate.host_package_bytes;
    bnr_device *d = NULL;
    loyal_bindings *b = NULL;
    struct loyal_arena a = {0};
    CHECK(!bnr_mock_open(&caps, &gate, &d, &e));
    CHECK(!loyal_bindings_create(d, argv[1], &b, &e));
    CHECK(!loyal_arena_open(&a, d, b, 320, policy, &cancel, &e));
    bne_visibility *v = NULL;
    bne_cost_profile profile = {"0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef",
                                cost, d, 1000};
    CHECK(!bne_visibility_create_linux_vm(d, argv[2], policy, &cancel, &profile, &v, &e));
    uint8_t *small = NULL;
    cancel = 1;
    CHECK(loyal_upload(&a, argv[3], stop, &cancel, &small, v, &e) == BNR_GOVERNOR_STOP);
    CHECK(!small);
    cancel = 0;
    ++a.first[LG_SHARED-1];
    CHECK(loyal_upload(&a, argv[3], stop, &cancel, &small, v, &e) == BNR_GATE_FAILED);
    CHECK(!small);
    --a.first[LG_SHARED-1];
    atomic_int events = 0;
    CHECK(loyal_upload(&a, argv[3], after_reads, &events, &small, v, &e) == BNR_GOVERNOR_STOP);
    CHECK(!small && atomic_load(&events) >= 25);
    printf("stopped with %d callbacks\n", atomic_load(&events));
    bnr_mock_stats stats;
    CHECK(!bnr_mock_get_stats(d, &stats) && stats.submissions == 0);
    for (unsigned k = 0; k < LG_HEAD; ++k) {
        bnr_bo *last = a.resources[a.first[k] + a.parts[k] - 1];
        memset((uint8_t *)last->cpu + last->size - 4096, 0x5a, 4096);
    }
    CHECK(loyal_upload(&a, argv[3], stop, &cancel, &small, v, &e) == BNR_UNSUPPORTED);
    CHECK(!small && !bnr_mock_get_stats(d, &stats) && stats.submissions == 1);
    const bne_visibility_receipt *r = bne_visibility_last_receipt(v);
    CHECK(r && r->mock && !r->gpu_verified && !r->fence_retained && !r->pieces_verified);
    const char *names[] = {"source/shared.safetensors", "source/small.safetensors", "emb/head.bin"};
    uint8_t buf[65536];
    unsigned parts = 0;
    for (unsigned k = 0; k < LG_HEAD; ++k) {
        char file[4096];
        int n = snprintf(file, sizeof(file), "%s/%s", argv[3], names[k]);
        CHECK(n > 0 && (size_t)n < sizeof(file));
        FILE *f = fopen(file, "rb");
        CHECK(f);
        size_t left = a.buffers[k].bytes;
        for (size_t j = 0; j < a.parts[k]; ++j) {
            bnr_bo *bo = a.resources[a.first[k] + j];
            CHECK(parts < sizeof(upload_pins) / sizeof(upload_pins[0]));
            CHECK(upload_pins[parts].bytes == bo->size && upload_pins[parts].id == k + 1);
            uint32_t sum = 0, xor_value = 0;
            for (size_t off = 0; off < bo->size;) {
                size_t len = bo->size - off;
                if (len > sizeof(buf)) len = sizeof(buf);
                size_t bytes = len < left ? len : left;
                CHECK(fread(buf, 1, bytes, f) == bytes);
                memset(buf + bytes, 0, len - bytes);
                CHECK(!memcmp((uint8_t *)bo->cpu + off, buf, len));
                for (size_t q = 0; q < len; q += 4) {
                    uint32_t value, word = (uint32_t)((off + q) / 4);
                    memcpy(&value, buf + q, 4);
                    uint32_t mixed = bne_checksum_mix(value, word);
                    sum += mixed;
                    xor_value ^= bne_checksum_rotate(mixed, word);
                }
                left -= bytes;
                off += len;
            }
            CHECK(sum == upload_pins[parts].mixed_sum);
            CHECK(xor_value == upload_pins[parts].mixed_xor);
            ++parts;
        }
        CHECK(!left && fgetc(f) == EOF && !ferror(f));
        CHECK(!fclose(f));
    }
    CHECK(!bne_visibility_destroy(v, &e));
    CHECK(!loyal_arena_close(&a, &e));
    CHECK(!loyal_bindings_destroy(b, &e));
    CHECK(!bnr_mock_get_stats(d, &stats) && !stats.live_bos && !stats.live_vas);
    CHECK(!bnr_device_close(d, &e));
    printf("CPU verified %u padded BOs. Mock visibility correctly rejected. No GPU execution.\n",
           parts);
    return 0;
}
