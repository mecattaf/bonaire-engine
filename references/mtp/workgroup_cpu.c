/* SPDX-License-Identifier: GPL-3.0-only
 * CPU workgroup harness for pinned Garlic source sampling functions. No GPU.
 * pthread barriers model workgroup barriers; libm is not GFX7 fast math.
 */
#define _POSIX_C_SOURCE 200809L
#include <math.h>
#include <pthread.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
typedef unsigned int uint;
typedef unsigned long ulong;
#define NO_TOKEN UINT32_MAX
#define LOG2E 1.44269504f
#define ST_STOP 0
#define ST_K 1
#define ST_D 2
#define ST_J 8
#define ST_NEXT 9
#define ST_COMMIT 10
#define ST_REJ 11
#define ST_STOPROWS 12
static _Thread_local uint lane;
static pthread_barrier_t barrier;
static pthread_mutex_t serial = PTHREAD_MUTEX_INITIALIZER;
#define LID lane
#define BARRIER() ((void)pthread_barrier_wait(&barrier))
#include "shader_cpu.inc"

typedef struct {
    const float *target, *draft;
    uint nv, nq, proposed, seed;
    float inverse_temperature, min_gap, theta;
    uint *state;
    bool draft_only, go, abort;
    pthread_mutex_t start;
    pthread_cond_t ready;
} request;
typedef struct { request *request; uint lane; } thread_input;

static void *worker(void *opaque) {
    thread_input *input = opaque;
    request *r = input->request;
    lane = input->lane;
    pthread_mutex_lock(&r->start);
    while (!r->go)
        pthread_cond_wait(&r->ready, &r->start);
    bool abort = r->abort;
    pthread_mutex_unlock(&r->start);
    if (abort)
        return NULL;
    if (r->draft_only)
        draft_sample(r->draft, r->nq, r->inverse_temperature, r->seed, r->proposed,
                     r->min_gap, r->theta, r->state);
    else
        spec_accept(r->target, r->nv, r->nv, r->draft, r->nq, r->nq,
                    r->inverse_temperature, r->seed, r->min_gap, r->state);
    return NULL;
}

/* Test inputs are small bounded synthetic logits, never actual model weights.
 * Reject malformed rows before running donor code which trusts its caller. */
int bnr_mtp_cpu_dispatch(int draft_only, const float *target, const float *draft,
                         uint nv, uint nq, uint proposed, uint seed, float inverse_temperature,
                         float min_gap, float theta, uint *state) {
    if (!draft || !state || !nv || !nq || nq > nv || nv > 4096 || proposed > 3 ||
        !isfinite(inverse_temperature) || inverse_temperature < 0 || !isfinite(min_gap) ||
        min_gap < 0 || !isfinite(theta) || theta < 0 || theta > 2 ||
        (draft_only && proposed >= 3) || (!draft_only && (!target || state[ST_K] != proposed)))
        return 10;
    size_t nd = draft_only ? nq : (size_t)proposed * nq;
    for (size_t i = 0; i < nd; ++i)
        if (!isfinite(draft[i]))
            return 10;
    if (!draft_only) {
        for (size_t i = 0; i < (size_t)(proposed + 1) * nv; ++i)
            if (!isfinite(target[i]))
                return 10;
        for (uint i = 0; i < proposed; ++i)
            if (state[ST_D + i] >= nq)
                return 10;
    }
    if (pthread_mutex_trylock(&serial))
        return 20;
    request r = {.target = target, .draft = draft, .nv = nv, .nq = nq,
                 .proposed = proposed, .seed = seed, .inverse_temperature = inverse_temperature,
                 .min_gap = min_gap, .theta = theta, .state = state, .draft_only = draft_only != 0};
    if (pthread_mutex_init(&r.start, NULL) || pthread_cond_init(&r.ready, NULL) ||
        pthread_barrier_init(&barrier, NULL, 256)) {
        pthread_mutex_unlock(&serial);
        return 20;
    }
    pthread_t threads[256];
    thread_input inputs[256];
    uint created = 0;
    for (; created < 256; ++created) {
        inputs[created] = (thread_input){&r, created};
        if (pthread_create(&threads[created], NULL, worker, &inputs[created]))
            break;
    }
    pthread_mutex_lock(&r.start);
    r.abort = created != 256;
    r.go = true;
    pthread_cond_broadcast(&r.ready);
    pthread_mutex_unlock(&r.start);
    for (uint i = 0; i < created; ++i)
        pthread_join(threads[i], NULL);
    pthread_barrier_destroy(&barrier);
    pthread_cond_destroy(&r.ready);
    pthread_mutex_destroy(&r.start);
    pthread_mutex_unlock(&serial);
    return created == 256 ? 0 : 20;
}
