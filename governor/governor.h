/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef BONAIRE_GOVERNOR_H
#define BONAIRE_GOVERNOR_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#define BNR_GOV_BOOT_MAX 64
typedef struct {
    double setpoint_c;
    double ps4_offset_c, k10_offset_c;
    double started_at, last_at, last_hot, last_warm;
    double missing_since[2];
    double history_at[601], history_c[601];
    unsigned history_next, history_count;
    unsigned level;
    bool initialized, reset_latched;
} bnr_governor;
typedef struct {
    double now;
    double ps4_c, k10_c;
    /* ps4_fan temp1_crit is a fan target, not a shutdown temperature. */
    double fan_setpoint_c;
    bool ps4_valid, k10_valid, fan_setpoint_valid, gpu_reset;
    uint64_t mem_available, gtt_used, vram_used, dying_cgroups;
} bnr_telemetry;
typedef struct {
    unsigned level;
    unsigned prefill_chunk_limit;
    unsigned idle_gap_ms;
    bool submissions_allowed;
} bnr_governor_action;
typedef struct {
    char boot_id[BNR_GOV_BOOT_MAX];
    uint64_t monotonic_ns;
    unsigned level, prefill_chunk_limit, idle_gap_ms;
} bnr_lease;

void bnr_governor_init(bnr_governor *g, double setpoint_c);
bnr_governor_action bnr_governor_step(bnr_governor *g, const bnr_telemetry *t);
int bnr_telemetry_read(const char *sys_root, const char *proc_root, bnr_telemetry *t);
uint64_t bnr_monotonic_ns(void);
int bnr_boot_id(const char *proc_root, char *out, size_t capacity);
int bnr_lease_write(const char *path, const bnr_lease *lease);
int bnr_lease_read(const char *path, bnr_lease *lease);
/* Accept only this boot, a non-future sample, a fresh lease, and level < 3. */
int bnr_lease_validate(const bnr_lease *lease, const char *boot_id, uint64_t now_ns,
                       uint64_t max_age_ns);
#endif
