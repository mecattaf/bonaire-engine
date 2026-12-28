/* SPDX-License-Identifier: GPL-3.0-only */
/* Comparison lab only. fd points at a read-only Qwen main.bq4 admitted
 * in this process, or an authentication-checked Pups page store. */
#define _GNU_SOURCE
#include "engines/loyal/storage/native_aio.h"
#include "engines/loyal/storage/row_cache.h"
#include "lookup.h"
#include <fcntl.h>
#include <stdlib.h>
#include <sys/stat.h>
#include <unistd.h>

struct trial {
    struct engram *e;
    struct loyal_storage *pups;
    int fd, depth;
    struct stat expected;
    struct loyal_native_aio aio;
    uint64_t tokens;
};
static int guard(void *handle) {
    struct trial *t = handle;
    struct stat s;
    if (t->pups) {
        struct loyal_row_cache *unused = NULL;
        return loyal_storage_rows(t->pups, &unused);
    }
    const struct stat *b = &t->expected;
    return fstat(t->fd, &s) || s.st_dev != b->st_dev || s.st_ino != b->st_ino ||
           s.st_size != b->st_size || s.st_ctim.tv_sec != b->st_ctim.tv_sec ||
           s.st_ctim.tv_nsec != b->st_ctim.tv_nsec;
}
static int read_pages(void *handle, const uint32_t *ids, size_t n, void *out) {
    struct trial *t = handle;
    if (t->pups)
        return loyal_storage_read_many(t->pups, ids, n, out);
    for (size_t i = 0; i < n; ++i) {
        if ((i && ids[i] <= ids[i - 1]) || (uint64_t)ids[i] * 4096 + 4096 > UINT64_C(36007915520))
            return -1;
    }
    if (t->depth != 4) {
        for (size_t i = 0; i < n; ++i)
            if (pread(t->fd, (unsigned char *)out + i * 4096, 4096, (off_t)ids[i] * 4096) != 4096)
                return -1;
        return 0;
    }
    for (size_t i = 0; i < n; i += 4) {
        struct loyal_aio_read jobs[4];
        unsigned count = (unsigned)(n - i < 4 ? n - i : 4);
        for (unsigned j = 0; j < count; ++j) {
            jobs[j].dst = (unsigned char *)out + (i + j) * 4096;
            jobs[j].bytes = 4096;
            jobs[j].offset = (uint64_t)ids[i + j] * 4096;
        }
        if (loyal_aio_fetch(&t->aio, t->fd, jobs, count, guard, t, NULL, NULL)) {
            if (loyal_aio_destroy(&t->aio))
                abort();
            return -1;
        }
    }
    return 0;
}
void trial_close(struct trial *t) {
    if (!t)
        return;
    if (loyal_aio_destroy(&t->aio))
        abort();
    if (t->pups && loyal_storage_close_checked(t->pups))
        abort();
    engram_destroy(t->e);
    free(t);
}
/* cache=-1 invokes the existing, authenticated Pups row cache. */
struct trial *trial_open(const char *dir, int fd, int depth, int cache) {
    if ((depth != 0 && depth != 1 && depth != 4) || cache < -1 || cache > 1)
        return NULL;
    struct trial *t = calloc(1, sizeof *t);
    if (!t)
        return NULL;
    t->depth = depth;
    t->fd = fd;
    if (dir) {
        t->pups =
            loyal_storage_open_pages(dir, depth == 4 ? LOYAL_IO_AIO : LOYAL_IO_POSIX,
                                     depth ? LOYAL_IO_DIRECT : LOYAL_IO_RANDOM, depth == 4 ? 4 : 1);
        if (!t->pups)
            goto fail;
        if (cache < 0) {
            if (loyal_storage_enable_row_cache(t->pups))
                goto fail;
            return t;
        }
    } else {
        int flags = fcntl(fd, F_GETFL);
        if (cache < 0 || flags < 0 || (flags & O_ACCMODE) != O_RDONLY ||
            !!(flags & O_DIRECT) != !!depth || fstat(fd, &t->expected) ||
            !S_ISREG(t->expected.st_mode) || t->expected.st_size != INT64_C(36007915520))
            goto fail;
        if (depth == 4 && loyal_aio_setup(&t->aio, 4))
            goto fail;
    }
    t->e = engram_create(dir ? ENGRAM_PUPS : ENGRAM_QWEN, t, guard, read_pages, cache);
    if (!t->e)
        goto fail;
    return t;
fail:
    trial_close(t);
    return NULL;
}
size_t trial_bytes(const struct trial *t) {
    return t->e ? engram_bytes(t->e) : sizeof(struct loyal_row_cache);
}
int trial_stats(struct trial *t, struct engram_stats *stats) {
    if (t->e)
        return engram_stats(t->e, stats);
    const struct loyal_io_stats *s = loyal_storage_stats(t->pups);
    *stats = (struct engram_stats){.pages = s->reads, .tokens = t->tokens};
    return 0;
}
int trial_fetch(struct trial *t, struct loyal_history *h, const uint32_t *ids, size_t n,
                unsigned char *dst, size_t bytes) {
    if (t->e)
        return engram_fetch(t->e, h, ids, n, dst, bytes);
    if (n > 64 || n * 512 > bytes || loyal_records(t->pups, h, ids, n, dst))
        return -1;
    t->tokens += n;
    return 0;
}
