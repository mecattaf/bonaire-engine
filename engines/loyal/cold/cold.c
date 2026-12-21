/* SPDX-License-Identifier: GPL-3.0-only */
#define _POSIX_C_SOURCE 200809L
#define _FILE_OFFSET_BITS 64
#include "cold.h"
#include "hash.h"
#include "readers.h"

#include <fcntl.h>
#include <stdint.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

#define CHUNK (1u << 20)
#define BATCH 8u

/* pins.py checks the full-file digests first and derives these roots from
 * SHA256 of the concatenated raw digests of consecutive 1 MiB chunks. */
static const struct {
    size_t bytes;
    const char *root;
} files[] = {
    [LOYAL_COLD_SHARED] = {1806824480, "f1801ff45ea8eeb7a1ba9ab01f931cc53e0eb64aec2b8c6c1afe14e7ea30d470"},
    [LOYAL_COLD_SMALL] = {58710536, "f6d23548f5385df62a70a28f41be52e58c5b6057560585f8c3f90e7620b510bc"},
    [LOYAL_COLD_HEAD] = {516505600, "7cc2ae360f62e8e8a0a92310892afc8df5856c232c3f4cea9af440ad15051038"},
};

struct source {
    int fd;
    size_t bytes;
    const struct loyal_cold_span *spans;
    int (*cancelled)(void *);
    void *ctx;
};

static int stopped(const struct source *s) {
    return s->cancelled && s->cancelled(s->ctx);
}

static int read_chunk(void *ctx, uint32_t chunk, void *digest) {
    const struct source *s = ctx;
    size_t pos = (size_t)chunk * CHUNK, skip = pos, left = s->bytes - pos;
    if (left > CHUNK)
        left = CHUNK;
    /* The caller validates that the spans cover the file exactly. */
    const struct loyal_cold_span *sp = s->spans;
    while (skip >= sp->bytes)
        skip -= (sp++)->bytes;
    bnr_sha256 hash;
    bnr_sha256_init(&hash);
    while (left) {
        size_t n = sp->bytes - skip;
        if (n > left)
            n = left;
        unsigned char *dst = (unsigned char *)sp->data + skip;
        if (stopped(s) || pread(s->fd, dst, n, (off_t)pos) != (ssize_t)n || stopped(s))
            return -1;
        bnr_sha256_update(&hash, dst, n);
        pos += n;
        left -= n;
        skip = 0;
        ++sp;
    }
    bnr_sha256_final(&hash, digest);
    return 0;
}

static int valid(const struct loyal_cold_span *spans, size_t count, size_t left) {
    if (!spans || !count || count > 4096)
        return 0;
    for (size_t i = 0; i < count; ++i) {
        uintptr_t p = (uintptr_t)spans[i].data;
        size_t n = spans[i].bytes;
        if (!p || !n || n > left || p > UINTPTR_MAX - n)
            return 0;
        for (size_t j = 0; j < i; ++j) {
            uintptr_t q = (uintptr_t)spans[j].data;
            if (p < q + spans[j].bytes && q < p + n)
                return 0;
        }
        left -= n;
    }
    return left == 0;
}

int loyal_cold_read(int fd, enum loyal_cold_id id, const struct loyal_cold_span *spans,
                    size_t count, unsigned threads, int (*cancelled)(void *), void *ctx) {
    struct stat st;
    if ((unsigned)id >= sizeof(files) / sizeof(*files))
        return -1;
    struct source s = {fd, files[id].bytes, spans, cancelled, ctx};
    if (stopped(&s) || !valid(spans, count, s.bytes) || fstat(fd, &st) ||
        !S_ISREG(st.st_mode) || st.st_size != (off_t)s.bytes || stopped(&s))
        return -1;
    struct loyal_readers *pool = loyal_readers_create(threads, read_chunk, &s);
    if (!pool)
        return -1;

    bnr_sha256 h;
    bnr_sha256_init(&h);
    uint32_t chunks = (uint32_t)((s.bytes + CHUNK - 1) / CHUNK);
    for (uint32_t i = 0; i < chunks; i += BATCH) {
        uint32_t ids[BATCH], n = chunks - i;
        unsigned char sums[BATCH][32];
        if (n > BATCH)
            n = BATCH;
        for (uint32_t j = 0; j < n; ++j)
            ids[j] = i + j;
        if (stopped(&s) ||
            loyal_read_many_strided(pool, ids, n, sums, sizeof(sums[0]), chunks)) {
            loyal_readers_destroy(pool);
            return -1;
        }
        bnr_sha256_update(&h, sums, n * sizeof(sums[0]));
    }
    loyal_readers_destroy(pool);
    unsigned char sum[32];
    char hex[65];
    bnr_sha256_final(&h, sum);
    bnr_sha256_hex(sum, hex);
    return stopped(&s) || strcmp(hex, files[id].root) ? -1 : 0;
}

int loyal_cold_load(const char *path, enum loyal_cold_id id, void *dst, size_t bytes,
                    unsigned threads, int (*cancelled)(void *), void *ctx) {
    if (!path || (cancelled && cancelled(ctx)))
        return -1;
    int fd = open(path, O_RDONLY | O_CLOEXEC | O_NOFOLLOW | O_NONBLOCK);
    if (fd < 0)
        return -1;
    struct loyal_cold_span span = {dst, bytes};
    int rc = loyal_cold_read(fd, id, &span, 1, threads, cancelled, ctx);
    return close(fd) ? -1 : rc;
}
