/* SPDX-License-Identifier: GPL-3.0-only */
#define main pups_gpu_entry
#include "run.c"
#undef main

static void *release_hold(void *arg) {
    struct owner *o = arg;
    nanosleep(&(struct timespec){0, 50000000}, NULL);
    atomic_store(&o->paused, false);
    return NULL;
}
int main(void) {
    float logits[] = {-4, -2, -7, -2, -1, -3, -2, -1, -2};
    const uint32_t expected[] = {4, 7, 1, 3, 6};
    uint32_t best[5];
    if (top_five(logits, 9, best) || memcmp(best, expected, sizeof(expected)))
        return 13;
    logits[8] = -INFINITY;
    if (!top_five(logits, 9, best))
        return 14;
    logits[8] = NAN;
    if (!top_five(logits, 9, best))
        return 15;
    bnr_lease l = {.level = 1, .prefill_chunk_limit = 16};
    if (allowed(&l, true) || !allowed(&l, false))
        return 1;
    l.level = 2;
    if (allowed(&l, false))
        return 2;
    l.level = 0;
    if (allowed(&l, false))
        return 3;
    l.prefill_chunk_limit = 64;
    if (!allowed(&l, true))
        return 4;
    l.idle_gap_ms = 10;
    if (allowed(&l, false))
        return 5;
    struct owner o = {.hold_lock = PTHREAD_MUTEX_INITIALIZER, .issued = bnr_monotonic_ns(), .paused = true};
    pthread_t thread;
    if (pthread_create(&thread, NULL, release_hold, &o))
        return 6;
    int rc = stop(&o);
    if (rc || atomic_load(&o.paused) || pthread_join(thread, NULL))
        return 7;
    if (!held_ns(&o) || o.waiting)
        return 10;
    uint64_t prior = held_ns(&o);
    hold(&o, true);
    hold(&o, true);
    hold(&o, false);
    if (held_ns(&o) != prior || o.waiting != 1)
        return 11;
    hold(&o, false);
    if (held_ns(&o) <= prior || o.waiting)
        return 12;
    atomic_store(&o.issued, 0);
    atomic_store(&o.paused, true);
    if (stop(&o) != BNR_GOVERNOR_STOP)
        return 8;
    atomic_store(&o.issued, bnr_monotonic_ns());
    atomic_store(&o.paused, false);
    return stop(&o) == BNR_GOVERNOR_STOP ? 0 : 9;
}
