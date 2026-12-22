/* SPDX-License-Identifier: GPL-3.0-only */
/* Private post-open fixture. No test hooks are linked into reader.o.
 * Bound the run with the Python test's timeout, including barrier failures. */
#define _POSIX_C_SOURCE 200809L
#define _FILE_OFFSET_BITS 64
#include <pthread.h>
#include <sched.h>
#include <stdio.h>
#include "bank.c"

#define CHECK(expr) do { if (!(expr)) { fprintf(stderr, "line %d: %s\n", __LINE__, #expr); exit(1); } } while (0)

static ssize_t injected(int fd, void *p, size_t bytes, off_t offset);
#define pread injected
#include "reader.c"
#undef pread

enum fault { OK, BAD_DIGEST, SHORT, SIGNAL, STOP_FIRST, STOP_PART, STOP_FINAL, DRAIN };
static enum fault mode;
static unsigned cut;
static _Atomic unsigned stopped_now, calls, checks, late;
static _Atomic uint64_t requested;
static pthread_barrier_t pair;
static struct loyal_stage *active;

static int stop(void *unused) {
    (void)unused;
    if (++checks == 5 && mode == STOP_FINAL)
        stopped_now = 1;
    return stopped_now;
}

static ssize_t injected(int fd, void *dst, size_t n, off_t offset) {
    unsigned i = ++calls;
    requested += n;
    CHECK(offset >= 0 && n > 0);
    CHECK((uint64_t)offset % LOYAL_SLOT_BYTES + n <= LOYAL_SLOT_BYTES);
    CHECK(!cut || (n <= cut && ((offset+n) % 4096 == 0 || (offset+n) % LOYAL_SLOT_BYTES == 0)));
    if (mode == DRAIN) {
        CHECK(i <= 2);
        int rc = pthread_barrier_wait(&pair);
        CHECK(!rc || rc == PTHREAD_BARRIER_SERIAL_THREAD);
        if (i == 1)
            return 0;
        /* This sibling writes AFTER the short read poisoned the handle.
         * Scrubbing too early would leave unverified bytes in the buffer. */
        while (!atomic_load(&active->failure))
            sched_yield();
        ++late;
    }
    if (i == 1 && mode == SIGNAL) {
        errno = EINTR;
        return -1;
    }
    ssize_t got = pread(fd, dst, n, offset);
    CHECK(got == (ssize_t)n);
    if (i == 1 && mode == STOP_PART)
        stopped_now = 1;
    if (i == 1 && mode == BAD_DIGEST)
        ((unsigned char *)dst)[n-1] ^= 1;
    if (i == 1 && mode == SHORT)
        --got;
    return got;
}

static uint64_t run(int fd, const unsigned char hashes[8][32], unsigned depth, unsigned kib,
                    enum fault fault, int scatter) {
    cut = kib * 1024;
    calls = checks = requested = late = 0;
    mode = fault;
    stopped_now = mode == STOP_FIRST;
    static const uint32_t ids[8] = {5, 0, 7, 4, 2, 1, 3, 6};
    size_t count = mode == STOP_FINAL ? 1 : 8;
    size_t size = count * LOYAL_SLOT_BYTES;
    uint8_t *parts[8];
    size_t stride = LOYAL_SLOT_BYTES + (scatter ? 37 : 0);
    unsigned char *mem = malloc(stride * count + 2);
    CHECK(mem);
    memset(mem, 0xa5, stride * count + 2);
    unsigned char *dst = mem + 1;
    for (size_t i = 0; i < count; ++i)
        parts[i] = dst + (scatter ? count - 1 - i : i) * stride;
    active = calloc(1, sizeof(*active));
    CHECK(active);
    atomic_init(&active->failure, 0);
    active->cut = cut;
    active->bank = calloc(1, sizeof(*active->bank));
    CHECK(active->bank);
    active->bank->fd = dup(fd);
    active->fd = dup(fd);
    CHECK(active->fd >= 0 && active->bank->fd >= 0);
    memcpy(active->bank->digests, hashes, 8 * 32);
    active->stop = stop;
    active->pool = loyal_readers_create(depth, slot, active);
    CHECK(active->pool);
    CHECK(loyal_stage_read_many(active, ids, 0, dst) && errno == EINVAL);
    CHECK(loyal_stage_read_many(active, ids, 9, dst) && errno == EINVAL);
    CHECK(loyal_stage_read_many(active, (uint32_t[]){0,0}, 2, dst) && errno == EINVAL);
    CHECK(loyal_stage_read_many(active, (uint32_t[]){10240}, 1, dst) && errno == EINVAL);
    uint8_t *bad[2] = {dst, dst + LOYAL_SLOT_BYTES - 1};
    CHECK(loyal_stage_readv(active, ids, 2, bad) && errno == EINVAL);
    bad[0] = (uint8_t *)ids;
    CHECK(loyal_stage_readv(active, ids, 1, bad) && errno == EINVAL);
    bad[0] = (uint8_t *)bad;
    CHECK(loyal_stage_readv(active, ids, 1, bad) && errno == EINVAL);
    bad[0] = (uint8_t *)(UINTPTR_MAX - 100);
    CHECK(loyal_stage_readv(active, ids, 1, bad) && errno == EINVAL);
    bad[0] = NULL;
    CHECK(loyal_stage_readv(active, ids, 1, bad) && errno == EINVAL);
    CHECK(dst[0] == 0xa5 && dst[LOYAL_SLOT_BYTES-1] == 0xa5);
    CHECK(!calls && !checks && !loyal_stage_bytes(active));
    int rc = scatter ? loyal_stage_readv(active, ids, count, parts) :
                       loyal_stage_read_many(active, ids, count, dst);
    if (mode == OK) {
        CHECK(!rc && requested == size && loyal_stage_bytes(active) == size);
        unsigned expected = 0;
        for (size_t i = 0; i < count; ++i) {
            unsigned shift = (ids[i] * LOYAL_SLOT_BYTES) % PAGE_BYTES;
            expected += kib ? (LOYAL_SLOT_BYTES + shift + cut - 1) / cut : 1;
        }
        CHECK(calls == expected);
        for (size_t i = 0; i < count; ++i)
            CHECK(!loyal_bank_verify(active->bank, ids[i], parts[i]));
    } else {
        int wanted = mode == BAD_DIGEST ? EBADMSG : mode == SIGNAL ? EINTR :
                     mode == SHORT || mode == DRAIN ? EIO : ECANCELED;
        CHECK(rc && errno == wanted && !loyal_stage_bytes(active));
        if (mode == STOP_FIRST) CHECK(!calls);
        if (mode == DRAIN) CHECK(late == 1 && calls == 2);
        if (mode == STOP_PART || mode == STOP_FINAL || mode == SIGNAL) CHECK(calls == 1);
        for (size_t i = 0; i < count; ++i)
            for (size_t j = 0; j < LOYAL_SLOT_BYTES; ++j)
                CHECK(!parts[i][j]);
        unsigned before = calls;
        CHECK(loyal_stage_read_many(active, ids, count, dst) && errno == wanted && calls == before);
        CHECK(loyal_stage_readv(active, ids, count, parts) && errno == wanted && calls == before);
    }
    CHECK(mem[0] == 0xa5 && mem[stride * count + 1] == 0xa5);
    for (size_t i = 0; i < count; ++i)
        for (size_t j = LOYAL_SLOT_BYTES; j < stride; ++j)
            CHECK(parts[i][j] == 0xa5);
    CHECK(!loyal_stage_close_checked(active));
    active = NULL;
    free(mem);
    return requested;
}

int main(void) {
    CHECK(!loyal_stage_open(".", 3, 0, stop, NULL) && errno == EINVAL);
    CHECK(!loyal_stage_open(".", 1, 8, stop, NULL) && errno == EINVAL);
    CHECK(!loyal_stage_open(".", 1, 0, NULL, NULL) && errno == EINVAL);
    stopped_now = 1;
    CHECK(!loyal_stage_open(".", 1, 0, stop, NULL) && errno == ECANCELED);
    FILE *f = tmpfile();
    unsigned char sums[8][32], *buf = malloc(LOYAL_SLOT_BYTES);
    CHECK(f && buf);
    for (unsigned i = 0; i < 8; ++i) {
        memset(buf, i+1, LOYAL_SLOT_BYTES);
        digest(buf, LOYAL_SLOT_BYTES, sums[i]);
        CHECK(fwrite(buf, 1, LOYAL_SLOT_BYTES, f) == LOYAL_SLOT_BYTES);
    }
    free(buf);
    CHECK(!fflush(f));
    int fd = fileno(f);
    uint64_t whole = 0, part = 0;
    CHECK(!pthread_barrier_init(&pair, NULL, 2));
    for (int scatter = 0; scatter < 2; ++scatter) {
        for (unsigned depth = 1; depth <= 4; depth *= 2) {
            for (unsigned kib = 0; kib <= 256; kib = kib ? kib*2 : 64)
                run(fd, sums, depth, kib, OK, scatter);
            run(fd, sums, depth, 128, BAD_DIGEST, scatter);
            run(fd, sums, depth, 0, SHORT, scatter);
            run(fd, sums, depth, 0, STOP_FIRST, scatter);
        }
        run(fd, sums, 1, 0, STOP_FINAL, scatter);
        run(fd, sums, 1, 0, SIGNAL, scatter);
        whole = run(fd, sums, 1, 0, STOP_PART, scatter);
        part = run(fd, sums, 1, 128, STOP_PART, scatter);
        CHECK(whole == LOYAL_SLOT_BYTES && part == 131072 - (5 * LOYAL_SLOT_BYTES) % 4096);
        run(fd, sums, 2, 0, DRAIN, scatter);
    }
    CHECK(!pthread_barrier_destroy(&pair) && !fclose(f));
    printf("{\"depths\":[1,2,4],\"cuts_kib\":[0,64,128,256],\"late_completion_drained\":true,"
           "\"reversed_scatter\":true,\"overlap_refused\":true,\"gap_canaries_intact\":true,"
           "\"stop_after_first_pread_bytes\":[%llu,%llu]}\n",
           (unsigned long long)whole, (unsigned long long)part);
    return 0;
}
