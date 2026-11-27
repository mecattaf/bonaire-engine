/* SPDX-License-Identifier: GPL-3.0-only */
#define _POSIX_C_SOURCE 200809L
#include "bonaire_mock.h"
#include "hash.h"
#include "load.h"
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#define CHECK(c)                                                                                   \
    do {                                                                                           \
        if (!(c)) {                                                                                \
            fprintf(stderr, "%s:%d: %s\n", __FILE__, __LINE__, #c);                                \
            exit(1);                                                                               \
        }                                                                                          \
    } while (0)
static int lease(void *unused) {
    (void)unused;
    return 0;
}
static unsigned callbacks;
static int verify_cpu_double(void *unused, bnr_bo *bo, const bne_piece_receipt *r, bnr_error *e) {
    (void)unused;
    (void)e;
    ++callbacks;
    bnr_sha256 s;
    bnr_sha256_init(&s);
    bnr_sha256_update(&s, bo->cpu, (size_t)bo->size);
    unsigned char d[32];
    char hex[65];
    bnr_sha256_final(&s, d);
    bnr_sha256_hex(d, hex);
    CHECK(!strcmp(hex, r->sha256));
    uint32_t sum = 0, x = 0;
    const uint32_t *words = bo->cpu;
    for (uint32_t i = 0; i < bo->size / 4; ++i) {
        uint32_t mixed = bne_checksum_mix(words[i], i);
        sum += mixed;
        x ^= bne_checksum_rotate(mixed, i);
    }
    CHECK(sum == r->mixed_sum && x == r->mixed_xor);
    return 0;
}
int main(void) {
    bnr_gate gate = {.expected_gtt_bytes = UINT64_C(1900544) * 4096,
                     .memtotal_bytes = UINT64_C(7789) << 20,
                     .os_reserve_bytes = UINT64_C(400) << 20,
                     .package_bytes = UINT64_C(8) << 20,
                     .lease_check = lease};
    bnr_device *d = NULL;
    bnr_error e = {0};
    CHECK(!bnr_mock_open(NULL, &gate, &d, &e));
    bnr_bo *bo[2] = {0};
    for (unsigned i = 0; i < 2; ++i)
        CHECK(!bnr_bo_alloc(d, 4096, 4096, BNR_GTT_USWC, BNR_WEIGHTS, &bo[i], &e));
    unsigned char bytes[12288];
    for (unsigned i = 0; i < sizeof(bytes); ++i)
        bytes[i] = (unsigned char)(i * 7 + 13);
    char path[] = "/tmp/bne-load-test-XXXXXX";
    int fd = mkstemp(path);
    CHECK(fd >= 0);
    CHECK(write(fd, bytes, sizeof(bytes)) == (ssize_t)sizeof(bytes));
    char hex[65];
    CHECK(!bnr_sha256_file(path, hex));
    bne_load_piece pieces[] = {{bo[0], 0}, {bo[1], 8192}};
    bne_piece_receipt expected[2];
    bne_load_receipt receipt;
    CHECK(!bne_load_fd(fd, sizeof(bytes), hex, pieces, 2, expected, &receipt, NULL, NULL, &e));
    CHECK(receipt.file_hash_matched && receipt.pieces_written == 2 && !receipt.pieces_gpu_verified);
    CHECK(!memcmp(bo[0]->cpu, bytes, 4096) && !memcmp(bo[1]->cpu, bytes + 8192, 4096));
    CHECK(!expected[0].gpu_verified);
    CHECK(!bne_load_fd(fd, sizeof(bytes), hex, pieces, 2, expected, &receipt, verify_cpu_double,
                       NULL, &e));
    CHECK(callbacks == 2 && receipt.pieces_gpu_verified == 2);
    callbacks = 0;
    CHECK(bne_load_fd(fd, sizeof(bytes),
                      "0000000000000000000000000000000000000000000000000000000000000000", pieces, 2,
                      expected, &receipt, verify_cpu_double, NULL, &e) == 10);
    CHECK(!callbacks && !receipt.file_hash_matched);
    bne_load_piece invalid[] = {{bo[0], 0}, {bo[0], 4096}};
    CHECK(lseek(fd, 17, SEEK_SET) == 17);
    CHECK(bne_load_fd(fd, sizeof(bytes), hex, invalid, 2, expected, &receipt, NULL, NULL, &e) ==
          10);
    CHECK(lseek(fd, 0, SEEK_CUR) == 17);
    CHECK(bne_load_fd(fd, sizeof(bytes) - 1, hex, pieces, 2, expected, &receipt, NULL, NULL, &e) ==
          10);
    CHECK(!close(fd));
    CHECK(!unlink(path));
    for (unsigned i = 0; i < 2; ++i)
        CHECK(!bnr_bo_free(bo[i], &e));
    CHECK(!bnr_device_close(d, &e));
    puts("bounded staged load, sparse source pieces, SHA rejection before verification and "
         "checksum receipts pass (CPU mock only)");
    return 0;
}
