/* SPDX-License-Identifier: GPL-3.0-only */
/* Compile ONLY into --wrap test links with synthetic telemetry. */
#define _POSIX_C_SOURCE 200809L
#include "governor/governor.h"
#include <stdatomic.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <time.h>

#ifndef PUPS_FIRST_TOUCH_TEST
#error isolated Strix build only
#endif
static _Atomic int slow, seen;
static _Atomic size_t opened;
void pups_test_hot(void) { atomic_store(&slow,1); }
int __wrap_bnr_lease_read(const char *path, bnr_lease *l) {
    if (strcmp(path,"mock") || bnr_boot_id("/proc",l->boot_id,sizeof(l->boot_id))) return -1;
    l->level=0;
    l->idle_gap_ms=0;
    l->prefill_chunk_limit=64;
    l->monotonic_ns=bnr_monotonic_ns();
    return 0;
}
int __wrap_bnr_telemetry_read(const char *sys, const char *proc, bnr_telemetry *t) {
    (void)sys;
    (void)proc;
    *t = (bnr_telemetry){.ps4_valid=true,.k10_valid=true,.fan_setpoint_valid=true,
                        .ps4_c=65,.k10_c=65,.fan_setpoint_c=80,.mem_available=UINT64_C(5905580032)};
    if (atomic_load(&slow)) {
        t->mem_available=432u*1048576u-1;
        atomic_store(&seen,1);
    }
    return 0;
}

ssize_t __real_pread(int, void *, size_t, off_t);
ssize_t __wrap_pread(int fd, void *data, size_t count, off_t off) {
    /* Four readers, 1 MiB chunks, eight per batch. With resident pressure
       freeze the first read of batch two until the monitor observes it.
       Do not create real system pressure or modify the source files. */
    if (count==1048576u && atomic_fetch_add(&opened,1)==8) {
        const char *kind=getenv("PUPS_FAULT");
        if (kind && !strcmp(kind,"pressure")) {
            atomic_store(&slow,1);
            const struct timespec delay={.tv_nsec=1000000};
            for (int i=0;i<2000 && !atomic_load(&seen);i++) nanosleep(&delay,NULL);
            if (!atomic_load(&seen)) return -1;
        } else if (kind && !strcmp(kind,"short")) {
            return __real_pread(fd,data,count-1,off);
        } else if (kind && !strcmp(kind,"corrupt")) {
            ssize_t n=__real_pread(fd,data,count,off);
            if (n>0) ((unsigned char*)data)[0]^=1;
            return n;
        }
    }
    return __real_pread(fd,data,count,off);
}
