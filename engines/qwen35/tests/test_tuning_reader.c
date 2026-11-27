/* SPDX-License-Identifier: GPL-3.0-only */
#define _POSIX_C_SOURCE 200809L
#include "hash.h"
#include "tuning.h"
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
static void store32(unsigned char *p, uint32_t value) {
    for (unsigned i = 0; i < 4; ++i)
        p[i] = (unsigned char)(value >> (i * 8));
}
static int mutant(const unsigned char *data, size_t n, const char *source) {
    char path[] = "/tmp/bq-btun-test-XXXXXX";
    int fd = mkstemp(path);
    CHECK(fd >= 0);
    CHECK(write(fd, data, n) == (ssize_t)n);
    CHECK(!close(fd));
    char hex[65];
    CHECK(!bnr_sha256_file(path, hex));
    bq_tuning_fixture fixture;
    bnr_error e = {0};
    int rc = bq_read_tuning_fixture(path, hex, source, &fixture, &e);
    CHECK(!unlink(path));
    return rc;
}
int main(void) {
    bq_tuning_fixture fixture;
    bnr_error e = {0};
    CHECK(!bq_read_tuning_fixture(BQ_TEST_TUNING, BQ_TEST_TUNING_SHA, BQ_TEST_SOURCE_SHA, &fixture,
                                  &e));
    CHECK(fixture.swar_fixed == -1 && fixture.prefill_rows == 32 && fixture.partial_rows == 12416 &&
          fixture.swar_count == 2 && !fixture.mm_count);
    CHECK(fixture.swar[0].format == 6 && fixture.swar[0].variant[2] == 2 &&
          fixture.swar[1].format == 8 && fixture.swar[1].variant[2] == 3);
    CHECK(bq_read_tuning_fixture(BQ_TEST_TUNING,
                                 "0000000000000000000000000000000000000000000000000000000000000000",
                                 BQ_TEST_SOURCE_SHA, &fixture, &e) == 10);
    unsigned char bytes[1124];
    FILE *f = fopen(BQ_TEST_TUNING, "rb");
    CHECK(f);
    size_t n = fread(bytes, 1, sizeof(bytes), f);
    CHECK(!ferror(f) && !fclose(f));
    CHECK(n == 100);
    bytes[12] ^= 1;
    CHECK(mutant(bytes, n, BQ_TEST_SOURCE_SHA) == 10);
    bytes[12] ^= 1;
    store32(bytes + 4, 2);
    CHECK(mutant(bytes, n, BQ_TEST_SOURCE_SHA) == 30);
    store32(bytes + 4, 1);
    store32(bytes + 60, 25);
    CHECK(mutant(bytes, n, BQ_TEST_SOURCE_SHA) == 10);
    store32(bytes + 60, 2);
    store32(bytes + 44, 2);
    CHECK(mutant(bytes, n, BQ_TEST_SOURCE_SHA) == 30);
    store32(bytes + 44, UINT32_MAX);
    bytes[68 + 16 + 12] = 2;
    CHECK(mutant(bytes, n, BQ_TEST_SOURCE_SHA) == 30);
    bytes[68 + 16 + 12] = 0;
    CHECK(mutant(bytes, n - 1, BQ_TEST_SOURCE_SHA) == 10);
    puts("BTUN Cparser: exactsource/binary pins, shape/provider bounds and corruption controls "
         "pass (syntheticfixture)");
    return 0;
}
