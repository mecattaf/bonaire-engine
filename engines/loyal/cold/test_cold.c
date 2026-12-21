/* SPDX-License-Identifier: GPL-3.0-only */
#define _POSIX_C_SOURCE 200809L
#define _FILE_OFFSET_BITS 64
#include "cold.h"
#include "hash.h"
#include <fcntl.h>
#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/resource.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>

#define CHECK(x) do { if (!(x)) { fprintf(stderr, "failed: %s\n", #x); return 1; } } while (0)
#define MIB (1u << 20)
static const size_t sizes[] = {1806824480, 58710536, 516505600};
static const char *sha[] = {
    "69d4546ba406286dbcca258f68e636bf66c9f2c49dcf92916546cf36e50eb2b1",
    "32a811fded0e6cd4a4cd35b77e38e6804b5ba7acce40f4f1f039e4331a2aa98f",
    "a6db948ba7cb1d5dccaba63ca3efbef44b07e0ecb86dad3c565a6e5acc0ebd92",
};

static int cancel(void *ctx) {
    return atomic_fetch_sub((atomic_int *)ctx, 1) <= 0;
}

static int contract(void) {
    enum loyal_cold_id id = LOYAL_COLD_SMALL;
    size_t n = sizes[id];
    unsigned char *dst = malloc(n + 2);
    char path[] = "/tmp/cold-test-XXXXXX";
    int fd = mkstemp(path);
    CHECK(fd >= 0 && dst);
    memset(dst, 0x5a, n + 2);
    struct loyal_cold_span sp[] = {{dst + 1, n - 1}, {dst + n, 1}};
    CHECK(loyal_cold_load(NULL, id, dst, n, 1, NULL, NULL));
    CHECK(loyal_cold_load(path, id, dst, n, 1, NULL, NULL)); /* short */
    CHECK(!ftruncate(fd, n + 1));
    CHECK(loyal_cold_load(path, id, dst, n, 1, NULL, NULL)); /* extra */
    CHECK(!ftruncate(fd, n));
    CHECK(loyal_cold_load(path, id, dst, n, 3, NULL, NULL));
    CHECK(loyal_cold_load(path, id, dst, n + 1, 1, NULL, NULL));
    CHECK(loyal_cold_load(path, id, NULL, n, 1, NULL, NULL));
    CHECK(loyal_cold_load(path, (enum loyal_cold_id)-1, dst, n, 1, NULL, NULL));
    CHECK(!unlink(path));
    CHECK(loyal_cold_read(fd, id, NULL, 1, 1, NULL, NULL));
    CHECK(loyal_cold_read(fd, id, sp, 1, 1, NULL, NULL));
    CHECK(loyal_cold_read(fd, id, sp, 4097, 1, NULL, NULL));
    sp[1].data = dst + n - 1;
    CHECK(loyal_cold_read(fd, id, sp, 2, 1, NULL, NULL)); /* overlap */
    sp[1].data = dst + n;
    atomic_int budget = 0;
    CHECK(loyal_cold_read(fd, id, sp, 2, 4, cancel, &budget));
    CHECK(dst[1] == 0x5a);
    budget = 7; /* cancel inside first batch, drain in-flight calls */
    CHECK(loyal_cold_read(fd, id, sp, 2, 4, cancel, &budget));
    CHECK(budget < 0 && dst[8 * MIB + 1] == 0x5a);
    CHECK(loyal_cold_read(fd, id, sp, 2, 4, NULL, NULL)); /* wrong root */
    CHECK(dst[0] == 0x5a && dst[1] == 0 && dst[n] == 0 && dst[n + 1] == 0x5a);
    CHECK(!close(fd));
    free(dst);
    return 0;
}

static int matches(bnr_sha256 *h, int id) {
    unsigned char digest[32];
    char hex[65];
    bnr_sha256_final(h, digest);
    bnr_sha256_hex(digest, hex);
    return !strcmp(hex, sha[id]);
}

/* Single-stream reference, full-file pinned digest. */
static int whole(int fd, int id, unsigned char *dst) {
    struct stat st;
    CHECK(!fstat(fd, &st) && S_ISREG(st.st_mode) && st.st_size == (off_t)sizes[id]);
    bnr_sha256 h;
    bnr_sha256_init(&h);
    for (size_t pos = 0; pos < sizes[id]; pos += MIB) {
        size_t n = sizes[id] - pos;
        if (n > MIB)
            n = MIB;
        CHECK(pread(fd, dst + pos, n, (off_t)pos) == (ssize_t)n);
        bnr_sha256_update(&h, dst + pos, n);
    }
    CHECK(matches(&h, id));
    return 0;
}

static double now(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec + t.tv_nsec / 1e9;
}

/* Three file arguments in enum order. Each invocation gets fresh destinations.
 * 0 selects full-file SHA. 1/2/4 select ordered digests. s uses noncontiguous
 * output including unaligned span breaks, with a second untimed SHA pass. */
int main(int argc, char **argv) {
    if (argc == 1)
        return contract();
    CHECK(argc == 5 && strlen(argv[1]) == 1 && strchr("0124s", argv[1][0]));
    int scatter = argv[1][0] == 's';
    int threads = scatter ? 4 : argv[1][0] - '0';
    unsigned char *dst[3];
    double times[3];
    struct loyal_cold_span sp[3][4];
    for (int i = 0; i < 3; ++i) {
        size_t n = sizes[i];
        dst[i] = malloc(n);
        CHECK(dst[i]);
        /* Reverse logical order across four physical spans. */
        sp[i][0] = (struct loyal_cold_span){dst[i] + n - 17, 17};
        sp[i][1] = (struct loyal_cold_span){dst[i] + n / 2, n - n / 2 - 17};
        sp[i][2] = (struct loyal_cold_span){dst[i] + 1, n / 2 - 1};
        sp[i][3] = (struct loyal_cold_span){dst[i], 1};
        double start = now();
        if (scatter || !threads) {
            int fd = open(argv[i + 2], O_RDONLY | O_CLOEXEC | O_NOFOLLOW | O_NONBLOCK);
            CHECK(fd >= 0 && lseek(fd, 37, SEEK_SET) == 37);
            if (scatter)
                CHECK(!loyal_cold_read(fd, i, sp[i], 4, threads, NULL, NULL));
            else
                CHECK(!whole(fd, i, dst[i]));
            CHECK(lseek(fd, 0, SEEK_CUR) == 37 && !close(fd));
        } else {
            CHECK(!loyal_cold_load(argv[i + 2], i, dst[i], n, threads, NULL, NULL));
        }
        times[i] = now() - start;
    }
    struct rusage usage;
    CHECK(!getrusage(RUSAGE_SELF, &usage));
    for (int i = 0; i < 3; ++i) {
        if (scatter) {
            bnr_sha256 h;
            bnr_sha256_init(&h);
            for (int j = 0; j < 4; ++j)
                bnr_sha256_update(&h, sp[i][j].data, sp[i][j].bytes);
            CHECK(matches(&h, i));
        }
        free(dst[i]);
    }
    printf("{\"mode\":\"%s\",\"shared_s\":%.6f,\"small_s\":%.6f,\"head_s\":%.6f,"
           "\"total_s\":%.6f,\"peak_kib\":%ld,\"lab_only\":true}\n",
           argv[1], times[0], times[1], times[2], times[0] + times[1] + times[2], usage.ru_maxrss);
    return 0;
}
