/* SPDX-License-Identifier: GPL-3.0-only */
/* Deterministic syscall boundary tests. No kernel changes or live I/O. */
#define _GNU_SOURCE
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>

#if defined(__linux__) && defined(__x86_64__) && !defined(__ILP32__)
long fake_syscall(long nr, ...);
#define LOYAL_AIO_CALL fake_syscall
#endif
#include "native_aio.h"

#define CHECK(x)                                                                                   \
    do {                                                                                           \
        if (!(x)) {                                                                                \
            fprintf(stderr, "failed: %s\n", #x);                                                   \
            exit(1);                                                                               \
        }                                                                                          \
    } while (0)

#ifdef LOYAL_NATIVE_AIO
enum fault {
    OK,
    NO_SETUP,
    SHORT_SUBMIT,
    BAD_SUBMIT,
    BAD_GET,
    IO_ERROR,
    SHORT_RESULT,
    INVALID_ID,
    STALE_TOKEN,
    WRONG_OBJECT,
    BAD_RES2,
    DUPLICATE,
    POLL,
    STOP,
    DIGEST_FAIL,
    DESTROY_DENIED
};
static enum fault fault;
static unsigned destroys, submits, gets, pending, total;
static struct iocb *requests[4];
static _Alignas(4096) unsigned char memory[4][4096];

long fake_syscall(long nr, ...) {
    va_list ap;
    va_start(ap, nr);
    long result = 0;
    if (nr == SYS_io_setup) {
        CHECK(va_arg(ap, long) == 4);
        aio_context_t *p = va_arg(ap, aio_context_t *);
        CHECK(*p == 0);
        if (fault == NO_SETUP) {
            errno = ENOSYS;
            result = -1;
        } else {
            *p = 79;
        }
    } else {
        CHECK(va_arg(ap, aio_context_t) == 79);
        if (nr == SYS_io_destroy) {
            ++destroys;
            if (fault == DESTROY_DENIED) {
                errno = EPERM;
                result = -1;
            } else {
                pending = 0;
            }
        } else if (nr == SYS_io_submit) {
            ++submits;
            CHECK(!pending);
            long count = va_arg(ap, long);
            CHECK(count > 0 && count <= 4);
            struct iocb **list = va_arg(ap, struct iocb **);
            for (long i = 0; i < count; ++i) {
                struct iocb *cb = list[i];
                CHECK(cb->aio_lio_opcode == IOCB_CMD_PREAD && cb->aio_fildes == 11);
                CHECK(cb->aio_nbytes == 4096 && cb->aio_buf == (uintptr_t)memory[i]);
                CHECK(cb->aio_offset == (INT64_C(1) << 32) + i * 4096);
                CHECK(!cb->aio_flags && !cb->aio_reserved2 && !cb->aio_rw_flags);
                CHECK((cb->aio_data & 7) == (uint64_t)i);
                requests[i] = cb;
            }
            if (fault == BAD_SUBMIT) {
                result = -1;
                errno = EAGAIN;
            } else {
                total = pending = fault == SHORT_SUBMIT ? 2 : (unsigned)count;
                result = pending;
            }
        } else {
            CHECK(nr == SYS_io_getevents && pending);
            ++gets;
            CHECK(va_arg(ap, long) == 1);
            CHECK(va_arg(ap, long) == (long)pending);
            struct io_event *events = va_arg(ap, struct io_event *);
            struct timespec *timeout = va_arg(ap, struct timespec *);
            CHECK(!timeout->tv_sec && timeout->tv_nsec == 100000000);
            if (fault == BAD_GET || fault == DESTROY_DENIED) {
                result = -1;
                errno = EFAULT;
            } else if (fault == POLL && gets == 1) {
                result = -1;
                errno = EINTR;
            } else if ((fault == POLL && gets == 2) || fault == STOP) {
                result = 0;
            } else {
                /* Return a short prefix of the completion list in reverse
                 * request order, with up to two completions per syscall. */
                result = pending > 1 ? 2 : 1;
                for (long j = 0; j < result; ++j) {
                    --pending;
                    struct iocb *cb = requests[fault == DUPLICATE ? total - 1 : pending];
                    events[j] =
                        (struct io_event){.data = cb->aio_data, .obj = (uintptr_t)cb, .res = 4096};
                }
                if (fault == IO_ERROR)
                    events[0].res = -EIO;
                if (fault == SHORT_RESULT)
                    events[0].res = 4095;
                if (fault == INVALID_ID)
                    events[0].data |= 7;
                if (fault == STALE_TOKEN)
                    events[0].data -= 8;
                if (fault == WRONG_OBJECT)
                    events[0].obj++;
                if (fault == BAD_RES2)
                    events[0].res2 = 1;
            }
        }
    }
    va_end(ap);
    return result;
}

static int stop(void *arg) {
    return fault == STOP && *(unsigned *)arg > 0;
}

static int complete(void *ctx, unsigned ready) {
    unsigned *seen = ctx;
    CHECK(!(ready & *seen));
    if (fault == DIGEST_FAIL) {
        CHECK(ready == 12 && pending == 2);
        errno = EBADMSG;
        return -1;
    }
    *seen |= ready;
    return 0;
}

static void trial(enum fault error) {
    struct loyal_native_aio a = {0};
    struct loyal_aio_read reads[4];
    for (unsigned i = 0; i < 4; i++)
        reads[i] = (struct loyal_aio_read){memory[i], (UINT64_C(1) << 32) + 4096 * i, 4096};
    destroys = submits = gets = pending = 0;
    fault = error;
    CHECK(loyal_aio_setup(&a, 8) < 0);
    if (error == NO_SETUP) {
        CHECK(loyal_aio_setup(&a, 4) < 0 && errno == ENOSYS && !a.context);
        return;
    }
    CHECK(!loyal_aio_setup(&a, 4));
    CHECK(loyal_aio_setup(&a, 4) < 0);
    CHECK(loyal_aio_fetch(&a, 11, reads, 5, stop, &gets, NULL, NULL) < 0);
    ++reads[1].offset;
    CHECK(loyal_aio_fetch(&a, 11, reads, 4, stop, &gets, NULL, NULL) < 0);
    --reads[1].offset;
    CHECK(!submits);
    unsigned completed = 0;
    int rc = loyal_aio_fetch(&a, 11, reads, 4, stop, &gets, complete, &completed);
    CHECK(submits == 1);
    if (error == OK || error == POLL) {
        CHECK(!rc && !pending && a.context && !destroys && completed == 15);
        CHECK(!loyal_aio_fetch(&a, 11, reads, 1, stop, &gets, NULL, NULL));
    } else if (error == DESTROY_DENIED) {
        CHECK(rc < 0 && errno == EPERM && pending == 4 && a.context && destroys == 1);
        fault = OK;
    } else {
        CHECK(rc < 0 && !pending && !a.context && destroys == 1);
        if (error == STOP)
            CHECK(errno == ECANCELED && gets == 1);
        if (error == DIGEST_FAIL)
            CHECK(errno == EBADMSG && !completed);
        if (error == SHORT_SUBMIT || error == BAD_SUBMIT)
            CHECK(!gets);
    }
    CHECK(!loyal_aio_destroy(&a));
    CHECK(!a.context && !pending && destroys == (error == DESTROY_DENIED ? 2u : 1u));
}
#endif

int main(void) {
#ifdef LOYAL_NATIVE_AIO
    for (int i = OK; i <= DESTROY_DENIED; ++i)
        trial((enum fault)i);
    puts("native AIO syscall and drain contract passed");
#else
    struct loyal_native_aio a = {0};
    CHECK(loyal_aio_setup(&a, 1) < 0 && errno == ENOTSUP);
    CHECK(loyal_aio_fetch(&a, 0, NULL, 1, NULL, NULL, NULL, NULL) < 0 && errno == ENOTSUP);
    CHECK(!loyal_aio_destroy(&a));
#endif
    return 0;
}
