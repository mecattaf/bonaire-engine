/* SPDX-License-Identifier: GPL-3.0-only */
#define _POSIX_C_SOURCE 200809L
#include "bank.h"
#include "cache.h"
#include "records.h"
#include "storage.h"
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#define CHECK(x)                                                                                   \
    do {                                                                                           \
        if (!(x)) {                                                                                \
            fprintf(stderr, "failed: %s\n", #x);                                                   \
            return 1;                                                                              \
        }                                                                                          \
    } while (0)
static int stop(void *arg) {
    return *(int *)arg;
}

/* With a fresh owner the callbacks at the start of a read are admission,
 * pre-submit, then post-submit. Abort while the kernel owns the group. */
struct interruption {
    int armed;
    unsigned calls;
};
static int stop_submitted(void *arg) {
    struct interruption *g = arg;
    return g->armed && ++g->calls == 3;
}

static int real(const char *path, int pages, int backend, int fused) {
    const uint32_t limit = pages ? LOYAL_PAGE_COUNT : 10240;
    const unsigned size = pages ? LOYAL_PAGE_BYTES : LOYAL_SLOT_BYTES;
    const uint32_t ids[] = {limit - 1, 0, 7, 2, 1, 15, 17, 256};
    unsigned char *expected = malloc(8 * size);
    unsigned char *dst = malloc(8 * size + 2);
    CHECK(dst && expected);
    int dir = open(path, O_RDONLY | O_DIRECTORY);
    CHECK(dir >= 0);
    int fd = openat(dir, pages ? "engram.bin" : "experts.bin", O_RDONLY);
    CHECK(fd >= 0);
    for (unsigned i = 0; i < 8; ++i)
        CHECK(pread(fd, expected + i * size, size, (off_t)ids[i] * size) == size);
    close(fd);
    close(dir);
    int stopped = 0;
    for (int mode = LOYAL_IO_NORMAL; mode <= LOYAL_IO_DIRECT; ++mode) {
        if (backend >= LOYAL_IO_AIO && mode != LOYAL_IO_DIRECT)
            continue;
        if (fused && mode == LOYAL_IO_DIRECT)
            continue;
        for (unsigned depth = 1; depth <= 4; depth *= 2) {
            struct loyal_storage *s =
                loyal_storage_open_checked(path, pages, backend, mode, depth, stop, &stopped);
            CHECK(s && loyal_storage_data_fd(s) >= 0);
            if (fused)
                CHECK(!loyal_storage_enable_fused(s));
            else if (backend != LOYAL_IO_POSIX || mode == LOYAL_IO_DIRECT)
                CHECK(loyal_storage_enable_fused(s) && errno == ENOTSUP);
            CHECK(loyal_storage_read_many(s, ids, 0, dst));
            CHECK(loyal_storage_read_many(s, ids, 9, dst));
            CHECK(loyal_storage_read_many(s, (uint32_t[]){0, 0}, 2, dst));
            CHECK(loyal_storage_read(s, limit, dst));
            CHECK(loyal_storage_stats(s)->reads == 0);
            memset(dst, 0xa5, 8 * size + 2);
            CHECK(!loyal_storage_read_many(s, ids, 8, dst + 1));
            CHECK(dst[0] == 0xa5 && dst[8 * size + 1] == 0xa5 &&
                  !memcmp(dst + 1, expected, 8 * size));
            CHECK(!loyal_storage_read_many(s, ids + 1, 3, dst));
            CHECK(!memcmp(dst, expected + size, 3 * size));
            CHECK(!loyal_storage_read(s, ids[0], dst));
            CHECK(!memcmp(dst, expected, size));
            const struct loyal_io_stats *stats = loyal_storage_stats(s);
            CHECK(stats && stats->reads == 12 && stats->logical_bytes == 12 * size);
            if (fused)
                CHECK(stats->fused_ns && !stats->fetch_ns && !stats->verify_copy_ns);
            else
                CHECK(!stats->fused_ns && stats->fetch_ns && stats->verify_copy_ns);
            if (backend == LOYAL_IO_POSIX && mode != LOYAL_IO_DIRECT)
                CHECK(loyal_storage_enable_fused(s) && errno == EBUSY);
            CHECK(stats->submitted_bytes >= stats->logical_bytes);
            if (mode == LOYAL_IO_DIRECT)
                CHECK(!(stats->submitted_bytes % 4096));
            else
                CHECK(stats->submitted_bytes == stats->logical_bytes);
            struct loyal_history init = LOYAL_HISTORY_INIT, history = init;
            uint32_t token = 248319;
            if (pages) {
                CHECK(!loyal_storage_enable_row_cache(s));
                CHECK(!loyal_records(s, &history, &token, 1, dst));
                history = init;
                CHECK(!loyal_storage_enable_row_cache(s));
                CHECK(!loyal_records(s, &history, &token, 1, dst + 512));
                CHECK(!memcmp(dst, dst + 512, 512));
                CHECK(stats->reads == 12 + 16);
            } else {
                CHECK(loyal_storage_enable_row_cache(s));
                CHECK(loyal_records(s, &history, &token, 1, dst));
            }
            history = init;
            stopped = 1;
            CHECK(loyal_records(s, &history, &token, 1, dst));
            CHECK(!memcmp(&history, &init, sizeof(history)));
            CHECK(loyal_storage_read(s, ids[0], dst));
            stopped = 0;
            CHECK(loyal_storage_read(s, ids[0], dst));
            CHECK(stats->reads == (pages ? 28u : 12u));
            CHECK(!loyal_storage_close_checked(s));
        }
    }
    if (backend >= LOYAL_IO_AIO) {
        struct interruption g = {0};
        struct loyal_storage *s = loyal_storage_open_checked(path, pages, backend, LOYAL_IO_DIRECT,
                                                             4, stop_submitted, &g);
        CHECK(s);
        g.armed = 1;
        memset(dst, 0xa5, 4 * size);
        CHECK(loyal_storage_read_many(s, ids, 4, dst));
        CHECK(g.calls == 3 && errno == ECANCELED && !loyal_storage_stats(s)->reads);
        for (size_t j = 0; j < 4 * size; ++j)
            CHECK(!dst[j]);
        g.armed = 0;
        CHECK(loyal_storage_read(s, ids[0], dst));
        CHECK(!loyal_storage_close_checked(s));
    }
    free(dst);
    free(expected);
    return 0;
}

int main(int argc, char **argv) {
    int stopped = 1;
    CHECK(!loyal_storage_open(".", LOYAL_IO_AIO, LOYAL_IO_NORMAL, 1));
    CHECK(errno == EINVAL);
    CHECK(!loyal_storage_open(NULL, LOYAL_IO_POSIX, LOYAL_IO_DIRECT, 1));
    CHECK(!loyal_storage_open(".", LOYAL_IO_POSIX, LOYAL_IO_RANDOM, 3));
    CHECK(!loyal_storage_open(".", LOYAL_IO_POSIX, 55, 1));
    CHECK(!loyal_storage_open_pages(".", 7, LOYAL_IO_NORMAL, 2));
    CHECK(!loyal_storage_open_checked(".", 2, LOYAL_IO_POSIX, LOYAL_IO_NORMAL, 2, NULL, NULL));
    CHECK(!loyal_storage_open_checked(".", 0, LOYAL_IO_POSIX, LOYAL_IO_NORMAL, 1, stop, &stopped));
    CHECK(errno == ECANCELED);
    CHECK(loyal_storage_read(NULL, 0, NULL));
    CHECK(loyal_storage_enable_fused(NULL) && errno == EINVAL);
    CHECK(!loyal_storage_stats(NULL));
    CHECK(loyal_storage_data_fd(NULL) < 0);
    loyal_storage_close(NULL);
    if (argc == 1) {
        puts("storage admission checks passed");
        return 0;
    }
    CHECK(argc == 4 && (!strcmp(argv[3], "posix") || !strcmp(argv[3], "uring") ||
                        !strcmp(argv[3], "aio") || !strcmp(argv[3], "aio-overlap")));
    int backend = !strcmp(argv[3], "aio-overlap") ? LOYAL_IO_AIO_OVERLAP
                  : !strcmp(argv[3], "aio")       ? LOYAL_IO_AIO
                  : !strcmp(argv[3], "posix")     ? LOYAL_IO_POSIX
                                                  : LOYAL_IO_URING;
    CHECK(!real(argv[1], 0, backend, 0));
    CHECK(!real(argv[2], 1, backend, 0));
    if (backend == LOYAL_IO_POSIX) {
        CHECK(!real(argv[1], 0, backend, 1));
        CHECK(!real(argv[2], 1, backend, 1));
        puts("12 additional fused POSIX configurations passed");
    }
    puts(backend >= LOYAL_IO_AIO ? "6 real AIO direct configurations passed"
                                 : "18 real storage configurations passed");
    return 0;
}
