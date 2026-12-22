/* SPDX-License-Identifier: GPL-3.0-only */
/* Private sensor link only. Hold a completed expert batch until the
 * monitor has observed revocation. Never link to the guarded artifact. */
#include "engines/loyal/storage/storage.h"
#include <stdio.h>
#include <time.h>

extern void pups_test_hot(void);
extern struct loyal_storage *__real_loyal_storage_open_checked(
    const char *, int, enum loyal_io_backend, enum loyal_io_mode, unsigned,
    int (*)(void *), void *);
extern int __real_loyal_storage_read_many(void *, const uint32_t *, size_t, void *);
static void *expert;
static void *gate;
static int (*stopped)(void *);
static unsigned batches;

struct loyal_storage *__wrap_loyal_storage_open_checked(
    const char *path, int pages, enum loyal_io_backend backend, enum loyal_io_mode mode,
    unsigned depth, int (*stop)(void *), void *ctx) {
    struct loyal_storage *s=__real_loyal_storage_open_checked(path,pages,backend,mode,depth,stop,ctx);
    if (!pages) {
        expert=s;
        stopped=stop;
        gate=ctx;
    }
    return s;
}

int __wrap_loyal_storage_read_many(void *s, const uint32_t *ids, size_t n, void *dst) {
    if (s!=expert) return __real_loyal_storage_read_many(s,ids,n,dst);
    if (++batches>3) {
        fputs("unexpected extra expert batch\n",stderr);
        return -1;
    }
    int result=__real_loyal_storage_read_many(s,ids,n,dst);
    if (result || batches!=3) return result;
    if (!stopped || stopped(gate) || n!=8) return -1;
    pups_test_hot();
    const struct timespec delay={0,10000000};
    for (unsigned tick=0;tick<500;tick++) {
        if (stopped(gate)) {
            fputs("third verified expert batch held through withdrawal\n",stderr);
            return 0;
        }
        nanosleep(&delay,NULL);
    }
    fputs("monitor failed to observe withdrawal\n",stderr);
    return -1;
}
