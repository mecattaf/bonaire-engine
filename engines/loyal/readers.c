#define _POSIX_C_SOURCE 200809L
#include "readers.h"

#include <pthread.h>
#include <stdlib.h>
#include <string.h>

struct loyal_readers {
    loyal_read_fn read_slot;
    void *ctx;
    pthread_mutex_t lock;
    pthread_cond_t work, drained;
    pthread_t workers[3];
    unsigned started;
    int stop, failed;
    uint32_t ids[8];
    size_t next, count, pending, stride;
    unsigned char *dst;
};

/* Called with lock held. Reserve each destination before releasing the lock
 * for I/O. Only the submitting thread may publish slots after the drain. */
static void serve(struct loyal_readers *p) {
    while (p->next < p->count) {
        size_t i = p->next++;
        uint32_t id = p->ids[i];
        unsigned char *dst = p->dst + i * p->stride;
        pthread_mutex_unlock(&p->lock);
        int rc = p->read_slot(p->ctx, id, dst);
        pthread_mutex_lock(&p->lock);
        if (rc)
            p->failed = 1;
        if (--p->pending == 0)
            pthread_cond_signal(&p->drained);
    }
}

static void *worker(void *ctx) {
    struct loyal_readers *p = ctx;
    pthread_mutex_lock(&p->lock);
    while (!p->stop) {
        if (p->next < p->count)
            serve(p);
        else
            pthread_cond_wait(&p->work, &p->lock);
    }
    pthread_mutex_unlock(&p->lock);
    return NULL;
}

void loyal_readers_destroy(struct loyal_readers *p) {
    if (!p)
        return;
    pthread_mutex_lock(&p->lock);
    p->stop = 1;
    pthread_cond_broadcast(&p->work);
    pthread_mutex_unlock(&p->lock);
    for (unsigned i = 0; i < p->started; ++i)
        pthread_join(p->workers[i], NULL);
    pthread_cond_destroy(&p->drained);
    pthread_cond_destroy(&p->work);
    pthread_mutex_destroy(&p->lock);
    free(p);
}

struct loyal_readers *loyal_readers_create(unsigned threads, loyal_read_fn read_slot, void *ctx) {
    if (!read_slot || (threads != 1 && threads != 2 && threads != 4))
        return NULL;
    struct loyal_readers *p = calloc(1, sizeof(*p));
    if (!p)
        return NULL;
    p->read_slot = read_slot;
    p->ctx = ctx;
    if (pthread_mutex_init(&p->lock, NULL))
        goto fail;
    if (pthread_cond_init(&p->work, NULL))
        goto fail_lock;
    if (pthread_cond_init(&p->drained, NULL))
        goto fail_work;
    while (p->started < threads - 1) {
        if (pthread_create(&p->workers[p->started], NULL, worker, p)) {
            loyal_readers_destroy(p);
            return NULL;
        }
        ++p->started;
    }
    return p;
fail_work:
    pthread_cond_destroy(&p->work);
fail_lock:
    pthread_mutex_destroy(&p->lock);
fail:
    free(p);
    return NULL;
}

int loyal_read_many(void *ctx, const uint32_t *ids, size_t count, void *dst) {
    return loyal_read_many_strided(ctx, ids, count, dst, LOYAL_SLOT_BYTES, 40 * 256);
}

int loyal_read_many_strided(void *ctx, const uint32_t *ids, size_t count, void *dst,
                            size_t stride, uint32_t limit) {
    struct loyal_readers *p = ctx;
    if (!p || !ids || !dst || count == 0 || count > 8 || !stride || stride > SIZE_MAX / count)
        return -1;
    for (size_t i = 0; i < count; ++i) {
        if (ids[i] >= limit)
            return -1;
        for (size_t j = 0; j < i; ++j)
            if (ids[i] == ids[j])
                return -1;
    }

    pthread_mutex_lock(&p->lock);
    memcpy(p->ids, ids, count * sizeof(*ids));
    p->dst = dst;
    p->stride = stride;
    p->failed = 0;
    p->next = 0;
    p->pending = p->count = count;
    if (count > 1 && p->started)
        pthread_cond_broadcast(&p->work);
    serve(p);
    while (p->pending)
        pthread_cond_wait(&p->drained, &p->lock);
    p->dst = NULL;
    int rc = p->failed ? -1 : 0;
    pthread_mutex_unlock(&p->lock);
    return rc;
}
