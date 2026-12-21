/* Compile ONLY for Strix integration tests with --wrap. No live controls. */
#include "governor/governor.h"
#include <stdlib.h>
#include <string.h>
#include <stdatomic.h>
static _Atomic int hot;
void pups_test_hot(void) { atomic_store(&hot,1); }
int __wrap_bnr_lease_read(const char *path, bnr_lease *l) {
    if (strcmp(path,"mock")) return -1;
    if (bnr_boot_id("/proc",l->boot_id,sizeof(l->boot_id))) return -1;
    l->level=0;
    l->idle_gap_ms=0;
    l->prefill_chunk_limit=64;
    l->monotonic_ns=bnr_monotonic_ns();
    return 0;
}
int __wrap_bnr_telemetry_read(const char *sys, const char *proc, bnr_telemetry *t) {
    (void)sys; (void)proc;
    *t = (bnr_telemetry){.ps4_valid=true,.k10_valid=true,.fan_setpoint_valid=true,
                        .ps4_c=(atomic_load(&hot) || getenv("TEST_HOT")) ? 82 : 65, .k10_c=65,.fan_setpoint_c=80,
                        .mem_available=UINT64_C(5905580032)};
    return 0;
}
