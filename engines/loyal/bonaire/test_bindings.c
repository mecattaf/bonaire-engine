/* SPDX-License-Identifier: GPL-3.0-only */
#define _POSIX_C_SOURCE 200809L
#include "bindings.h"
#include "bonaire_mock.h"
#include "manifest.h"
#include "pkrn.h"
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

#define CHECK(c)                                                                                   \
    do {                                                                                           \
        if (!(c)) {                                                                                \
            fprintf(stderr, "%s:%d: %s (%s)\n", __FILE__, __LINE__, #c, e.message);                \
            return 1;                                                                              \
        }                                                                                          \
    } while (0)
#define COUNT(a) (sizeof(a) / sizeof((a)[0]))
static int lease(void *unused) {
    (void)unused;
    return 0;
}

static int check_call(const loyal_bindings *b, size_t index, size_t bundle) {
    bnr_error e = {0};
    const struct loyal_kernel_pin *p = &loyal_pins[index];
    const bne_kernel *k = loyal_bindings_find(b, p->symbol);
    CHECK(k && !strcmp(k->interface_name, p->interface_name) && !strcmp(k->argument_spec, p->spec));
    CHECK(!strcmp(k->bundle_sha256, loyal_bundles[bundle].sha256));
    CHECK(!strcmp(k->source_sha256, loyal_bundles[bundle].source_sha256));
    CHECK(k->entry_offset == p->entry && k->device.kernarg_size == p->bytes);
    CHECK(k->device.gpu_entry == loyal_bindings_code(b)->gpu_va + loyal_bundles[bundle].offset +
                                  p->entry);
    bne_call call = {.kernel = k,
                     .groups = {p->groups, 1, 1},
                     .local = {p->threads, 1, 1},
                     .layer = 1,
                     .position = 16382,
                     .position_count = 1,
                     .dependency = BNE_GARLIC_FLUSH_ACQUIRE,
                     .argument_count = (unsigned)strlen(p->spec)};
    for (unsigned j = 0; j < call.argument_count; ++j)
        call.arguments[j] = bne_ptr((bne_ref){j + 1, 0});
    unsigned last = call.argument_count - 1;
    if (p->spec[last] == 'u') {
        static const struct {
            const char *name;
            uint32_t groups, scalar;
        } examples[] = {{"loyal_fwht", 4, 4},              {"loyal_bf16_mv", 256, 2048},
                        {"loyal_u8_mv", 248320, 2048},      {"loyal_conv", 32, 6},
                        {"loyal_prepare_qkv", 18, 16382},   {"loyal_attention_score", 1024, 64},
                        {"loyal_attention_mix", 16, 64},    {"loyal_index_score", 32816, 2051},
                        {"loyal_attn_part", 528, 2051},     {"loyal_attn_merge", 16, 2051}};
        for (size_t j = 0; j < COUNT(examples); ++j) {
            if (strcmp(examples[j].name, p->symbol))
                continue;
            call.groups[0] = examples[j].groups;
            call.arguments[last] = bne_u32(examples[j].scalar);
            if (examples[j].scalar == 64)
                call.position = 63;
        }
        bne_call bad = call;
        bad.arguments[last] = bne_u32(UINT32_MAX);
        CHECK(loyal_bindings_validate(b, &bad, &e) == BNR_GATE_FAILED);
    }
    CHECK(!loyal_bindings_validate(b, &call, &e));
    bne_kernel copy = *k;
    bne_call bad = call;
    bad.kernel = &copy;
    CHECK(loyal_bindings_validate(b, &bad, &e) == BNR_GATE_FAILED);
    bad = call;
    bad.groups[0]++;
    CHECK(loyal_bindings_validate(b, &bad, &e) == BNR_GATE_FAILED);
    bad = call;
    bad.groups[1] = 2;
    CHECK(loyal_bindings_validate(b, &bad, &e) == BNR_GATE_FAILED);
    bad = call;
    bad.local[0] /= 2;
    CHECK(loyal_bindings_validate(b, &bad, &e) == BNR_GATE_FAILED);
    bad = call;
    bad.position = 16384;
    CHECK(loyal_bindings_validate(b, &bad, &e) == BNR_GATE_FAILED);
    bad = call;
    bad.arguments[0] = bne_nullable_ptr((bne_ref){0, 0});
    CHECK(loyal_bindings_validate(b, &bad, &e) == BNR_GATE_FAILED);
    bad.arguments[0] = bne_u32(0);
    CHECK(loyal_bindings_validate(b, &bad, &e) == BNR_GATE_FAILED);
    return 0;
}

static int reject_corrupt(bnr_device *d, const char *root) {
    bnr_error e = {0};
    loyal_bindings *b = NULL;
    char dir[] = "/tmp/pups-binding.XXXXXXXX", sub[128], path[128], src[4096];
    CHECK(mkdtemp(dir));
    snprintf(sub, sizeof(sub), "%s/loyal-linux-vm", dir);
    snprintf(path, sizeof(path), "%s/loyal-linux-vm/kernels.bin", dir);
    snprintf(src, sizeof(src), "%s/%s", root, loyal_bundles[0].path);
    CHECK(!mkdir(sub, 0700));
    bnr_bundle pkg;
    CHECK(!bnr_bundle_load(src, loyal_bundles[0].sha256, &pkg, &e));
    pkg.data[pkg.bytes - 1] ^= 1;
    FILE *f = fopen(path, "wb");
    CHECK(f && fwrite(pkg.data, 1, pkg.bytes, f) == pkg.bytes && !fclose(f));
    bnr_bundle_free(&pkg);
    int rc = loyal_bindings_create(d, dir, &b, &e);
    CHECK(!unlink(path) && !rmdir(sub) && !rmdir(dir));
    CHECK(rc == BNR_GATE_FAILED && !b && strstr(e.message, "SHA256"));
    return 0;
}

int main(int argc, char **argv) {
    bnr_gate gate = {.expected_gtt_bytes = UINT64_C(1900544) * 4096,
                     .memtotal_bytes = UINT64_C(7789) << 20,
                     .os_reserve_bytes = UINT64_C(400) << 20,
                     .package_bytes = UINT64_C(8) << 20,
                     .lease_check = lease};
    bnr_device *d = NULL;
    bnr_error e = {0};
    bnr_mock_stats stats;
    loyal_bindings *b = NULL;
    CHECK(argc == 2 && !bnr_mock_open(NULL, &gate, &d, &e));
    CHECK(loyal_bindings_create(d, "/dev/null", &b, &e) == BNR_INFRA && !b);
    CHECK(!reject_corrupt(d, argv[1]));
    CHECK(!bnr_mock_get_stats(d, &stats) && !stats.live_bos);
    CHECK(!bnr_mock_fail_after(d, 1, ENOMEM));
    CHECK(loyal_bindings_create(d, argv[1], &b, &e) == BNR_INFRA && !b);
    CHECK(!loyal_bindings_create(d, argv[1], &b, &e));
    CHECK(!loyal_bindings_find(b, "loyal") && !loyal_bindings_find(b, NULL));
    bnr_bo *code = loyal_bindings_code(b);
    CHECK(code && code->usage == BNR_CODE && code->size == loyal_bindings_code_bytes());
    CHECK(code->domain == BNR_GTT_USWC && code->size == 40960);
    size_t index = 0, bytes = 0;
    for (size_t i = 0; i < COUNT(loyal_bundles); ++i) {
        char file[4096];
        snprintf(file, sizeof(file), "%s/%s", argv[1], loyal_bundles[i].path);
        bnr_bundle pkg;
        CHECK(!bnr_bundle_load(file, loyal_bundles[i].sha256, &pkg, &e));
        CHECK(!memcmp((unsigned char *)code->cpu + loyal_bundles[i].offset, pkg.text, pkg.text_bytes));
        bytes += pkg.text_bytes;
        for (size_t j = 0; j < pkg.count; ++j)
            CHECK(!check_call(b, index++, i));
        bnr_bundle_free(&pkg);
    }
    CHECK(bytes == LOYAL_TEXT_BYTES && index == 29);
    CHECK(!bnr_mock_fail_after(d, 1, EIO));
    CHECK(loyal_bindings_destroy(b, &e) == BNR_INFRA);
    CHECK(!loyal_bindings_code(b) && !loyal_bindings_find(b, "loyal_embed"));
    CHECK(!loyal_bindings_destroy(b, &e));
    CHECK(!bnr_mock_get_stats(d, &stats) && !stats.live_bos && !stats.live_vas &&
          !stats.live_cpu_maps && !stats.live_gpu_maps && !stats.submissions);
    CHECK(!bnr_device_close(d, &e));
    printf("Pups mock: %zu Linux VM symbols, %zu bytes, zero dispatches\n", index, bytes);
    return 0;
}
