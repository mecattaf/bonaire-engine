/* SPDX-License-Identifier: GPL-3.0-only */
/* Private Linux native AIO backend for storage.c and its syscall contract test.
 * One context per handle, only aligned direct reads, one owning submitter.
 * This header keeps standalone Jaguar/console builds free of libaio. */
#ifndef BONAIRE_LOYAL_NATIVE_AIO_H
#define BONAIRE_LOYAL_NATIVE_AIO_H
#include <errno.h>
#include <stdint.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

#if defined(__linux__) && defined(__x86_64__) && !defined(__ILP32__)
#include <sys/syscall.h>
#if defined(SYS_io_setup) && defined(SYS_io_destroy) && defined(SYS_io_submit) &&                  \
    defined(SYS_io_getevents)
#if defined(__has_include)
#if __has_include(<linux/aio_abi.h>)
#define LOYAL_NATIVE_AIO 1
#endif
#endif
#endif
#endif

enum { LOYAL_AIO_MAX = 4 };
struct loyal_aio_read {
    unsigned char *dst;
    uint64_t offset;
    size_t bytes;
};

#ifdef LOYAL_NATIVE_AIO
#include <linux/aio_abi.h>
_Static_assert(sizeof(aio_context_t) == 8 && sizeof(struct iocb) == 64 &&
                   sizeof(struct io_event) == 32,
               "expected Linux x86-64 native AIO ABI");
#ifndef LOYAL_AIO_CALL
#define LOYAL_AIO_CALL syscall
#endif

struct loyal_native_aio {
    aio_context_t context;
    unsigned depth;
    uint64_t serial;
    struct iocb cbs[LOYAL_AIO_MAX];
};

static int loyal_aio_setup(struct loyal_native_aio *a, unsigned depth) {
    if (!depth || depth > LOYAL_AIO_MAX || a->context) {
        errno = EINVAL;
        return -1;
    }
    aio_context_t ctx = 0;
    if (LOYAL_AIO_CALL(SYS_io_setup, (long)depth, &ctx) < 0)
        return -1;
    if (!ctx) {
        errno = EIO;
        return -1;
    }
    a->context = ctx;
    a->depth = depth;
    return 0;
}

/* Linux io_destroy cancels where possible and waits for every remaining
 * request. Ordinary NFS direct reads cannot be assumed cancellable. Never
 * release the handle's control blocks or scratch if this barrier fails. */
static int loyal_aio_destroy(struct loyal_native_aio *a) {
    if (!a->context)
        return 0;
    if (LOYAL_AIO_CALL(SYS_io_destroy, a->context) != 0)
        return -1;
    a->context = 0;
    return 0;
}

static int loyal_aio_abort(struct loyal_native_aio *a, int reason) {
    if (!loyal_aio_destroy(a))
        errno = reason;
    return -1;
}

static int loyal_aio_fetch(struct loyal_native_aio *a, int fd, const struct loyal_aio_read *reads,
                           unsigned n, int (*stop)(void *), void *ctx,
                           int (*complete)(void *, unsigned), void *owner) {
    if (!a->context || fd < 0 || !reads || !n || n > a->depth || n > LOYAL_AIO_MAX) {
        errno = EINVAL;
        return -1;
    }
    struct iocb *list[LOYAL_AIO_MAX];
    uint64_t tag = ++a->serial << 3;
    memset(a->cbs, 0, n * sizeof(*a->cbs));
    for (unsigned i = 0; i < n; ++i) {
        const struct loyal_aio_read *r = reads + i;
        if (!r->dst || !r->bytes || r->bytes > INT64_MAX || r->offset > INT64_MAX - r->bytes ||
            ((r->offset | r->bytes | (uintptr_t)r->dst) & 4095)) {
            errno = EINVAL;
            return -1;
        }
        struct iocb *cb = list[i] = &a->cbs[i];
        cb->aio_data = tag | i;
        cb->aio_lio_opcode = IOCB_CMD_PREAD;
        cb->aio_fildes = (uint32_t)fd;
        cb->aio_buf = (uintptr_t)r->dst;
        cb->aio_nbytes = r->bytes;
        cb->aio_offset = (int64_t)r->offset;
    }
    if (stop && stop(ctx))
        return loyal_aio_abort(a, ECANCELED);
    long submitted = LOYAL_AIO_CALL(SYS_io_submit, a->context, (long)n, list);
    /* A positive prefix can be in flight on short submission. Never reissue. */
    if (submitted != (long)n)
        return loyal_aio_abort(a, submitted < 0 ? errno : EIO);
    unsigned seen = 0, left = n;
    while (left) {
        struct io_event events[LOYAL_AIO_MAX];
        struct timespec timeout = {.tv_nsec = 100000000};
        if (stop && stop(ctx))
            return loyal_aio_abort(a, ECANCELED);
        long got = LOYAL_AIO_CALL(SYS_io_getevents, a->context, 1L, (long)left, events, &timeout);
        if (!got || (got < 0 && errno == EINTR))
            continue;
        if (got < 0 || got > (long)left)
            return loyal_aio_abort(a, got < 0 ? errno : EIO);
        unsigned previous = seen;
        for (long j = 0; j < got; ++j) {
            const struct io_event *event = events + j;
            unsigned i = (unsigned)(event->data & 7);
            if (i >= n || event->data != (tag | i) || (seen & (1u << i)) ||
                event->obj != (uintptr_t)list[i] || event->res2 ||
                event->res != (int64_t)reads[i].bytes)
                return loyal_aio_abort(a, EIO);
            seen |= 1u << i;
        }
        left -= (unsigned)got;
        /* Only the newly completed and validated slots can be consumed.
         * All other direct-read scratch remains exclusively kernel-owned. */
        if (complete && complete(owner, seen ^ previous))
            return loyal_aio_abort(a, errno ? errno : EIO);
    }
    return 0;
}
#else
struct loyal_native_aio {
    unsigned context;
};
static int loyal_aio_setup(struct loyal_native_aio *a, unsigned depth) {
    (void)a;
    (void)depth;
    errno = ENOTSUP;
    return -1;
}
static int loyal_aio_destroy(struct loyal_native_aio *a) {
    (void)a;
    return 0;
}
static int loyal_aio_fetch(struct loyal_native_aio *a, int fd, const struct loyal_aio_read *reads,
                           unsigned n, int (*stop)(void *), void *ctx,
                           int (*complete)(void *, unsigned), void *owner) {
    (void)a;
    (void)fd;
    (void)reads;
    (void)n;
    (void)stop;
    (void)ctx;
    (void)complete;
    (void)owner;
    errno = ENOTSUP;
    return -1;
}
#endif
#endif
