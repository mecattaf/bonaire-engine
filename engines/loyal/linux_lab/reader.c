/* SPDX-License-Identifier: GPL-3.0-only */
#define _POSIX_C_SOURCE 200809L
#define _FILE_OFFSET_BITS 64
#include "reader.h"

#include "bank.h"
#include "readers.h"

#include <errno.h>
#include <fcntl.h>
#include <stdatomic.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

#define EXPERTS (40u * 256u)
#define PAGE_BYTES 4096u

struct loyal_stage {
    struct loyal_bank *bank;
    struct loyal_readers *pool;
    int fd;
    size_t cut;
    int (*stop)(void *);
    void *ctx;
    _Atomic int failure;
    uint64_t bytes;
};

static int fail(struct loyal_stage *s, int error) {
    int empty = 0;
    atomic_compare_exchange_strong(&s->failure, &empty, error);
    return -1;
}

static int stopped(struct loyal_stage *s) {
    if (atomic_load(&s->failure))
        return -1;
    return s->stop(s->ctx) ? fail(s, ECANCELED) : 0;
}

/* This callback has sole access to its destination. Other workers can
 * continue draining outstanding reads after a sibling has failed, but
 * skip queued work as soon as the failure becomes visible. */
static int slot(void *ctx, uint32_t id, void *entry) {
    struct loyal_stage *s = ctx;
    uint8_t *dst = *(uint8_t *const *)entry;
    uint64_t offset = (uint64_t)id * LOYAL_SLOT_BYTES;
    size_t done = 0;
    while (done < LOYAL_SLOT_BYTES) {
        size_t n = LOYAL_SLOT_BYTES - done;
        if (s->cut && n > s->cut)
            n = s->cut - (offset + done) % PAGE_BYTES;
        if (stopped(s))
            return -1;
        ssize_t got = pread(s->fd, (unsigned char *)dst + done, n, (off_t)(offset + done));
        if (got != (ssize_t)n)
            return fail(s, got < 0 && errno ? errno : EIO);
        done += n;
    }
    if (stopped(s))
        return -1;
    if (loyal_bank_verify(s->bank, id, dst))
        return fail(s, EBADMSG);
    return stopped(s);
}

int loyal_stage_close_checked(struct loyal_stage *s) {
    if (!s)
        return 0;
    loyal_readers_destroy(s->pool);
    loyal_bank_close(s->bank);
    int rc = s->fd < 0 ? 0 : close(s->fd);
    free(s);
    return rc;
}

void loyal_stage_close(struct loyal_stage *s) {
    (void)loyal_stage_close_checked(s);
}

struct loyal_stage *loyal_stage_open(const char *directory, unsigned depth, unsigned cut_kib,
                                     int (*stop)(void *), void *ctx) {
    if (!directory || !stop || (depth != 1 && depth != 2 && depth != 4) ||
        (cut_kib && cut_kib != 64 && cut_kib != 128 && cut_kib != 256)) {
        errno = EINVAL;
        return NULL;
    }
    if (stop(ctx)) {
        errno = ECANCELED;
        return NULL;
    }
    struct loyal_stage *s = calloc(1, sizeof(*s));
    if (!s)
        return NULL;
    s->fd = -1;
    s->stop = stop;
    s->ctx = ctx;
    s->cut = (size_t)cut_kib * 1024;
    atomic_init(&s->failure, 0);
    int dir = open(directory, O_RDONLY | O_CLOEXEC | O_DIRECTORY | O_NOFOLLOW);
    if (dir < 0)
        goto bad;
    s->fd = openat(dir, "experts.bin", O_RDONLY | O_CLOEXEC | O_NOFOLLOW | O_NONBLOCK);
    if (s->fd < 0)
        goto bad;
    struct stat st;
    if (fstat(s->fd, &st))
        goto bad;
    if (!S_ISREG(st.st_mode) || st.st_size != (off_t)EXPERTS * LOYAL_SLOT_BYTES) {
        errno = EINVAL;
        goto bad;
    }
    int advice = posix_fadvise(s->fd, 0, 0, POSIX_FADV_RANDOM);
    if (advice) {
        errno = advice;
        goto bad;
    }
    if (stopped(s))
        goto bad;
    /* Use the canonical pinned table, verifier and worker pool unchanged.
     * The bank keeps a second read-only descriptor, as in storage.c. */
    s->bank = loyal_bank_open(directory);
    if (!s->bank) {
        errno = EBADMSG;
        goto bad;
    }
    if (stopped(s))
        goto bad;
    s->pool = loyal_readers_create(depth, slot, s);
    if (!s->pool) {
        errno = EAGAIN;
        goto bad;
    }
    if (stopped(s))
        goto bad;
    close(dir);
    return s;
bad: {
    int error = atomic_load(&s->failure);
    if (!error)
        error = errno;
    if (dir >= 0)
        close(dir);
    loyal_stage_close(s);
    errno = error;
    return NULL;
}
}

static int separate(const void *p, size_t n, const void *q, size_t m) {
    uintptr_t a = (uintptr_t)p, b = (uintptr_t)q;
    return a && b && a <= UINTPTR_MAX - n && b <= UINTPTR_MAX - m &&
           (a + n <= b || b + m <= a);
}

int loyal_stage_readv(void *stage, const uint32_t *ids, size_t count, uint8_t *const *dst) {
    struct loyal_stage *s = stage;
    if (!s || count == 0 || count > 8 ||
        !separate(ids, count * sizeof(*ids), dst, count * sizeof(*dst))) {
        errno = EINVAL;
        return -1;
    }
    int error = atomic_load(&s->failure);
    if (error) {
        errno = error;
        return -1;
    }
    uint8_t *parts[8];
    for (size_t i = 0; i < count; ++i) {
        parts[i] = dst[i];
        if (ids[i] >= EXPERTS ||
            !separate(parts[i], LOYAL_SLOT_BYTES, ids, count * sizeof(*ids)) ||
            !separate(parts[i], LOYAL_SLOT_BYTES, dst, count * sizeof(*dst))) {
            errno = EINVAL;
            return -1;
        }
        for (size_t j = 0; j < i; ++j) {
            if (ids[i] == ids[j] ||
                !separate(parts[i], LOYAL_SLOT_BYTES, parts[j], LOYAL_SLOT_BYTES)) {
                errno = EINVAL;
                return -1;
            }
        }
    }
    /* Each callback receives one private pointer entry, never a published
     * slot. The pool joins all callbacks before we clear any destination. */
    if (stopped(s) ||
        loyal_read_many_strided(s->pool, ids, count, parts, sizeof(*parts), EXPERTS) ||
        stopped(s)) {
        fail(s, EIO);
        for (size_t i = 0; i < count; ++i)
            memset(parts[i], 0, LOYAL_SLOT_BYTES);
        errno = atomic_load(&s->failure);
        return -1;
    }
    s->bytes += count * LOYAL_SLOT_BYTES;
    return 0;
}

int loyal_stage_read_many(void *stage, const uint32_t *ids, size_t count, void *dst) {
    if (!stage || !ids || !dst || !count || count > 8 ||
        (uintptr_t)dst > UINTPTR_MAX - count * LOYAL_SLOT_BYTES) {
        errno = EINVAL;
        return -1;
    }
    uint8_t *parts[8];
    for (size_t i = 0; i < count; ++i)
        parts[i] = (uint8_t *)dst + i * LOYAL_SLOT_BYTES;
    return loyal_stage_readv(stage, ids, count, parts);
}

uint64_t loyal_stage_bytes(const struct loyal_stage *s) {
    return s ? s->bytes : 0;
}
