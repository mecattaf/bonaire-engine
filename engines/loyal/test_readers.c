#define _POSIX_C_SOURCE 200809L
#include "readers.h"

#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#define CHECK(x) do { if (!(x)) { fprintf(stderr, "failed: %s\n", #x); exit(1); } } while (0)

struct source {
    pthread_mutex_t lock;
    pthread_cond_t ready;
    unsigned required, active, peak, finished;
    uint32_t fail;
};

/* Hold the first reads until all requested workers enter the callback.
 * A timeout converts a serial implementation or lost wakeup to test failure. */
static int read_slot(void *ctx, uint32_t id, void *dst) {
    struct source *s = ctx;
    pthread_mutex_lock(&s->lock);
    if (++s->active > s->peak)
        s->peak = s->active;
    struct timespec deadline;
    CHECK(!clock_gettime(CLOCK_REALTIME, &deadline));
    deadline.tv_sec += 5;
    if (s->active == s->required)
        pthread_cond_broadcast(&s->ready);
    while (s->peak < s->required)
        CHECK(!pthread_cond_timedwait(&s->ready, &s->lock, &deadline));
    pthread_mutex_unlock(&s->lock);

    memcpy(dst, &id, sizeof(id));
    int failed = id == s->fail;
    if (!failed)
        memcpy((unsigned char *)dst + LOYAL_SLOT_BYTES - sizeof(id), &id, sizeof(id));
    pthread_mutex_lock(&s->lock);
    --s->active;
    ++s->finished;
    pthread_mutex_unlock(&s->lock);
    return failed ? -1 : 0;
}

static int read_digest(void *ctx, uint32_t id, void *dst) {
    (void)ctx;
    for (unsigned j=0; j<32; ++j)
        ((unsigned char *)dst)[j] = (unsigned char)(id+j);
    return 0;
}

static void test_stride(void) {
    unsigned char dst[3*32+2];
    memset(dst,0xab,sizeof(dst));
    uint32_t ids[] = {1081215,0,800000};
    struct loyal_readers *pool = loyal_readers_create(4,read_digest,NULL);
    CHECK(pool);
    CHECK(loyal_read_many_strided(pool,ids,3,dst+1,0,1081216));
    CHECK(loyal_read_many_strided(pool,ids,3,dst+1,SIZE_MAX,1081216));
    CHECK(loyal_read_many_strided(pool,ids,3,dst+1,32,1081215));
    CHECK(!loyal_read_many_strided(pool,ids,3,dst+1,32,1081216));
    CHECK(dst[0]==0xab && dst[sizeof(dst)-1]==0xab);
    for (unsigned i=0;i<3;i++)
        for (unsigned j=0;j<32;j++)
            CHECK(dst[1+32*i+j]==(unsigned char)(ids[i]+j));
    loyal_readers_destroy(pool);
}

int main(void) {
    test_stride();
    struct source s = {.lock = PTHREAD_MUTEX_INITIALIZER, .ready = PTHREAD_COND_INITIALIZER};
    uint32_t ids[8] = {10239, 9984, 10175, 10176, 10001, 9986, 9988, 9999};
    unsigned char *dst = malloc(8 * LOYAL_SLOT_BYTES);
    CHECK(dst);
    loyal_readers_destroy(NULL);
    CHECK(!loyal_readers_create(0, read_slot, &s));
    CHECK(!loyal_readers_create(3, read_slot, &s));
    CHECK(!loyal_readers_create(8, read_slot, &s));
    CHECK(!loyal_readers_create(4, NULL, &s));
    for (unsigned threads = 1; threads <= 4; threads *= 2) {
        struct loyal_readers *p = loyal_readers_create(threads, read_slot, &s);
        CHECK(p);
        s.finished = 0;
        CHECK(loyal_read_many(NULL, ids, 1, dst));
        CHECK(loyal_read_many(p, NULL, 1, dst));
        CHECK(loyal_read_many(p, ids, 1, NULL));
        CHECK(loyal_read_many(p, ids, 0, dst));
        CHECK(loyal_read_many(p, ids, 9, dst));
        CHECK(loyal_read_many(p, (uint32_t[]){3, 3}, 2, dst));
        CHECK(loyal_read_many(p, (uint32_t[]){1, 10240}, 2, dst));
        CHECK(!s.finished);

        for (unsigned round = 0; round < 128; ++round) {
            unsigned n = 8 - (round / 2) % 8;
            s.required = n < threads ? n : threads;
            s.peak = s.finished = 0;
            s.fail = round % 2 ? UINT32_MAX : ids[(round / 16) % n];
            for (unsigned j = 0; j < 8; ++j)
                memset(dst + j * LOYAL_SLOT_BYTES, 0xff, 4);
            CHECK(loyal_read_many(p, ids, n, dst) == (round % 2 ? 0 : -1));
            CHECK(!s.active && s.finished == n && s.peak == s.required);
            for (unsigned j = 0; j < 8; ++j) {
                unsigned char *slot = dst + j * LOYAL_SLOT_BYTES;
                uint32_t head, tail;
                memcpy(&head, slot, 4);
                CHECK(head == (j < n ? ids[j] : UINT32_MAX));
                if (j < n && ids[j] != s.fail) {
                    memcpy(&tail, slot + LOYAL_SLOT_BYTES - 4, 4);
                    CHECK(tail == ids[j]);
                }
            }
        }
        loyal_readers_destroy(p);
    }
    pthread_cond_destroy(&s.ready);
    pthread_mutex_destroy(&s.lock);
    free(dst);
    return 0;
}
