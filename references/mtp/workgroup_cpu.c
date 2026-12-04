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
#define DK 128
#define DV 128
static _Thread_local uint group;
#define GID group
static float rsq(float x) {
    return 1.0f / sqrtf(x);
}
#define LID lane
#define BARRIER() ((void)pthread_barrier_wait(&barrier))
#include "shader_cpu.inc"

typedef struct {
    const float *target, *draft;
    uint nv, nq, proposed, seed;
    float inverse_temperature, min_gap, theta;
    uint *state;
    bool draft_only, go, abort;
    unsigned operation;
    const float *x, *A, *dt, *gw;
    float *S, *out;
    uint ldx, rows, count, store;
    pthread_mutex_t start;
    pthread_cond_t ready;
} request;
typedef struct {
    request *request;
    uint lane;
} thread_input;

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
    group = 0;
    if (r->operation == 2)
        delta_rows_v(r->x, r->A, r->dt, r->S, r->gw, r->out, 1, 1, 1e-5f, r->ldx, r->rows,
                     r->count == UINT32_MAX ? NULL : &r->count, r->store);
    else if (r->operation == 3)
        delta_rows(r->x, r->A, r->dt, r->S, r->gw, r->out, 1, 1, 1e-5f, r->ldx, r->rows);
    else if (r->draft_only)
        draft_sample(r->draft, r->nq, r->inverse_temperature, r->seed, r->proposed, r->min_gap,
                     r->theta, r->state);
    else
        spec_accept(r->target, r->nv, r->nv, r->draft, r->nq, r->nq, r->inverse_temperature,
                    r->seed, r->min_gap, r->state);
    return NULL;
}

static int run_group(request *r) {
    if (pthread_mutex_trylock(&serial))
        return 20;
    if (pthread_mutex_init(&r->start, NULL) || pthread_cond_init(&r->ready, NULL) ||
        pthread_barrier_init(&barrier, NULL, 256)) {
        pthread_mutex_unlock(&serial);
        return 20;
    }
    pthread_t threads[256];
    thread_input inputs[256];
    uint created = 0;
    for (; created < 256; ++created) {
        inputs[created] = (thread_input){r, created};
        if (pthread_create(&threads[created], NULL, worker, &inputs[created]))
            break;
    }
    pthread_mutex_lock(&r->start);
    r->abort = created != 256;
    r->go = true;
    pthread_cond_broadcast(&r->ready);
    pthread_mutex_unlock(&r->start);
    for (uint i = 0; i < created; ++i)
        pthread_join(threads[i], NULL);
    pthread_barrier_destroy(&barrier);
    pthread_cond_destroy(&r->ready);
    pthread_mutex_destroy(&r->start);
    pthread_mutex_unlock(&serial);
    return created == 256 ? 0 : 20;
}

/* Test inputs are small bounded synthetic logits, never actual model weights.
 * Reject malformed rows before running donor code which trusts its caller. */
int bnr_mtp_cpu_dispatch(int draft_only, const float *target, const float *draft, uint nv, uint nq,
                         uint proposed, uint seed, float inverse_temperature, float min_gap,
                         float theta, uint *state) {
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
    request r = {.target = target,
                 .draft = draft,
                 .nv = nv,
                 .nq = nq,
                 .proposed = proposed,
                 .seed = seed,
                 .inverse_temperature = inverse_temperature,
                 .min_gap = min_gap,
                 .theta = theta,
                 .state = state,
                 .draft_only = draft_only != 0};
    return run_group(&r);
}

static bool finite_floats(const float *p, size_t n) {
    if (!p)
        return false;
    for (size_t i = 0; i < n; ++i)
        if (!isfinite(p[i]))
            return false;
    return true;
}
/* One-head DK=DV=128 source-functional DeltaNet reference. count UINT32_MAX
 * models a NULL count pointer. Addresses remain caller-owned bounded arrays. */
int bnr_mtp_cpu_delta(int verify, const float *x, const float *A, const float *dt, float *S,
                      const float *gw, float *out, uint ldx, uint rows, uint count, uint store) {
    if ((verify != 0 && verify != 1) || ldx < 514 || ldx > 1024 || rows > 4 || store > 1 ||
        (count != UINT32_MAX && count > rows) || (!verify && (!out || !store)) ||
        !finite_floats(x, (size_t)rows * ldx) || !finite_floats(A, 1) || !finite_floats(dt, 1) ||
        !finite_floats(gw, 128) || !finite_floats(S, 128 * 128))
        return 10;
    request r = {.operation = verify ? 2 : 3,
                 .x = x,
                 .A = A,
                 .dt = dt,
                 .S = S,
                 .gw = gw,
                 .out = out,
                 .ldx = ldx,
                 .rows = rows,
                 .count = count,
                 .store = store};
    return run_group(&r);
}

/* Convolution has no workgroup barrier; channel work-items may be executed
 * serially. Both source functions retain the exact F32 arithmetic bodies. */
int bnr_mtp_cpu_conv(int verify, float *x, const float *w, float *state, uint n, uint ldx,
                     uint rows, float *raw) {
    if ((verify != 0 && verify != 1) || !n || n > 1024 || ldx < n || ldx > 1024 || rows > 4 ||
        (verify && !raw) || !finite_floats(x, (size_t)rows * ldx) ||
        !finite_floats(w, (size_t)n * 4) || !finite_floats(state, (size_t)n * 3))
        return 10;
    if (pthread_mutex_trylock(&serial))
        return 20;
    for (group = 0; group < (n + 255) / 256; ++group)
        for (lane = 0; lane < 256; ++lane)
            if (verify)
                conv_silu_rows_v(x, w, state, n, ldx, rows, raw);
            else
                conv_silu_rows(x, w, state, n, ldx, rows);
    pthread_mutex_unlock(&serial);
    return 0;
}
int bnr_mtp_cpu_conv_commit(float *state, const float *raw, uint n, uint rows, uint count) {
    if (!n || n > 1024 || rows > 4 || count > rows || !finite_floats(state, (size_t)n * 3) ||
        !finite_floats(raw, (size_t)rows * n))
        return 10;
    if (pthread_mutex_trylock(&serial))
        return 20;
    for (group = 0; group < (n + 255) / 256; ++group)
        for (lane = 0; lane < 256; ++lane)
            conv_commit(state, raw, n, &count);
    pthread_mutex_unlock(&serial);
    return 0;
}
