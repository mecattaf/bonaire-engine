/* SPDX-License-Identifier: GPL-3.0-only */
/* Construct a private eight-page fixture after the open boundary. This test
 * uses the real pool, pread and digest path without a test hook in the library.
 * The separate real-data test covers open and authentication of both tables. */
#include "storage.c"
#include <pthread.h>
#include <stdio.h>

#define CHECK(x)                                                                                   \
    do {                                                                                           \
        if (!(x)) {                                                                                \
            fprintf(stderr, "failed: %s\n", #x);                                                   \
            exit(1);                                                                               \
        }                                                                                          \
    } while (0)

enum scenario { OK, CORRUPT, SHORT, STOP_FIRST, STOP_LAST };

struct gate {
    pthread_t owner;
    unsigned calls, stop_at;
};

static int stopped(void *ctx) {
    struct gate *g = ctx;
    CHECK(pthread_equal(g->owner, pthread_self()));
    return ++g->calls == g->stop_at;
}

static void run(unsigned depth, enum scenario scenario) {
    struct gate gate = {.owner = pthread_self()};
    struct loyal_storage *s = calloc(1, sizeof(*s));
    FILE *f = tmpfile();
    CHECK(s && f);
    s->fd = dup(fileno(f));
    CHECK(s->fd >= 0 && !fclose(f));
    s->stop = stopped;
    s->ctx = &gate;
    s->backend = LOYAL_IO_POSIX;
    s->limit = 8;
    s->depth = depth;
    s->record = s->stride = LOYAL_PAGE_BYTES;
    s->scratch = malloc(depth * s->stride);
    s->pages = calloc(s->limit, sizeof(*s->pages));
    s->workers = loyal_readers_create(depth, work, s);
    CHECK(s->scratch && s->pages && s->workers);
    unsigned char page[LOYAL_PAGE_BYTES], dst[8 * LOYAL_PAGE_BYTES + 2];
    for (unsigned id = 0; id < 8; ++id) {
        memset(page, id + 1, sizeof(page));
        bnr_sha256 hash;
        bnr_sha256_init(&hash);
        bnr_sha256_update(&hash, page, sizeof(page));
        bnr_sha256_final(&hash, s->pages[id]);
        if (scenario == CORRUPT && id == 7)
            page[sizeof(page) - 1] ^= 1;
        size_t bytes = sizeof(page) - (scenario == SHORT && id == 7);
        CHECK(write(s->fd, page, bytes) == (ssize_t)bytes);
    }

    CHECK(!loyal_storage_enable_fused(s));
    CHECK(!loyal_storage_enable_fused(s));
    CHECK(!s->scratch);
    gate.calls = 0;
    gate.stop_at = scenario == STOP_FIRST ? 1 : scenario == STOP_LAST ? 2 * (8 / depth) : 0;
    const uint32_t ids[] = {4, 2, 0, 5, 6, 3, 1, 7};
    memset(dst, 0xa5, sizeof(dst));
    CHECK(loyal_storage_read_many(s, (uint32_t[]){0, 1, 2, 3, 0}, 5, dst + 1));
    CHECK(!gate.calls && !s->stats.batches);
    int rc = loyal_storage_read_many(s, ids, 8, dst + 1);
    CHECK(dst[0] == 0xa5 && dst[sizeof(dst) - 1] == 0xa5);
    if (scenario == OK) {
        CHECK(!rc && s->stats.reads == 8 && s->stats.batches == 8 / depth);
        CHECK(s->stats.fused_ns && !s->stats.fetch_ns && !s->stats.verify_copy_ns);
        for (size_t i = 0; i < 8 * sizeof(page); ++i)
            CHECK(dst[i + 1] == ids[i / sizeof(page)] + 1);
        /* Explicit reads still see and reject a changed backing file. */
        CHECK(pwrite(s->fd, "x", 1, 0) == 1);
        CHECK(loyal_storage_read_many(s, ids, 8, dst + 1) && s->failed && errno == EIO);
        CHECK(dst[0] == 0xa5 && dst[sizeof(dst) - 1] == 0xa5);
        for (size_t i = 1; i < sizeof(dst) - 1; ++i)
            CHECK(!dst[i]);
    } else {
        CHECK(rc && errno == (gate.stop_at ? ECANCELED : EIO));
        CHECK(s->stats.reads == (scenario == STOP_FIRST ? 0 : 8 - depth));
        for (size_t i = 1; i < sizeof(dst) - 1; ++i)
            CHECK(!dst[i]);
        unsigned calls = gate.calls;
        gate.stop_at = 0;
        CHECK(loyal_storage_read(s, 0, dst) && loyal_storage_enable_fused(s));
        CHECK(gate.calls == calls);
    }
    CHECK(!loyal_storage_close_checked(s));
}

/* Optional: test_fused BANK_DIR QUARTERS_SHA256. Authenticate real records,
 * then substitute an anonymous private copy for fault injection. Only the
 * application data fd changes, never the trusted tables or original files. */
static void bank_failure(const char *bank, const char *quarters, int truncate_last) {
    struct loyal_storage *s = loyal_storage_open(bank, LOYAL_IO_POSIX, LOYAL_IO_RANDOM, 4);
    CHECK(s && !loyal_storage_enable_fused(s));
    if (quarters) CHECK(!loyal_storage_enable_quarters(s, quarters));
    /* A full first group and a failing final group of whole or split jobs. */
    const uint32_t ids[] = {0, 1, 2, 3, 4, 5, 6, 7};
    size_t n = quarters ? 6 : 8, bytes = n * LOYAL_SLOT_BYTES;
    unsigned char *dst = malloc(bytes + 2);
    CHECK(dst);
    dst[0] = dst[bytes + 1] = 0xa5;
    CHECK(!loyal_storage_read_many(s, ids, n, dst + 1));
    CHECK(s->stats.batches == 2 && s->stats.quarter_jobs == (quarters ? 8u : 0u));
    FILE *copy = tmpfile();
    CHECK(copy);
    if (!truncate_last) dst[bytes] ^= 1;
    size_t len = bytes - truncate_last;
    CHECK(write(fileno(copy), dst + 1, len) == (ssize_t)len);
    CHECK(!close(s->fd));
    s->fd = dup(fileno(copy));
    CHECK(s->fd >= 0 && !fclose(copy));
    memset(dst + 1, 0x7f, bytes);
    CHECK(loyal_storage_read_many(s, ids, n, dst + 1) && errno == EIO && s->failed);
    CHECK(s->stats.batches == 3 && dst[0] == 0xa5 && dst[bytes + 1] == 0xa5);
    for (size_t j = 1; j <= bytes; ++j) CHECK(!dst[j]);
    CHECK(loyal_storage_read(s, 0, dst + 1));
    CHECK(!loyal_storage_close_checked(s));
    free(dst);
}

int main(int argc, char **argv) {
    CHECK(argc == 1 || argc == 3);
    for (unsigned depth = 1; depth <= 4; depth *= 2)
        for (int scenario = OK; scenario <= STOP_LAST; ++scenario)
            run(depth, scenario);
    if (argc == 3) {
        for (int truncate_last = 0; truncate_last <= 1; ++truncate_last) {
            bank_failure(argv[1], NULL, truncate_last);
            bank_failure(argv[1], argv[2], truncate_last);
        }
        puts("real bank and quarter rereads rejected corruption and short final records");
    }
    puts("fused POSIX ordering, digest, short read, admission and poisoning passed");
    return 0;
}
