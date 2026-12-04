/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef BNR_PROBES_H
#define BNR_PROBES_H
#include "bonaire_device.h"
#include <stdio.h>
#define BNR_DIAG_BUNDLE_SHA256 "fcabd3b377c3dcdda3be23233270d5dc0b63cac4267a0181468c971459c877a5"
/* Existing diagnostic device-ledger policy, shared with the capacity preflight. */
#define BNR_DIAG_OS_RESERVE_BYTES (UINT64_C(400) << 20)
#define BNR_DIAG_CONTEXT_BUDGET_BYTES (UINT64_C(32) << 20)
typedef struct {
    uint64_t max_gpu_ticks, max_wall_ns;
} bnr_probe_timing;
typedef struct {
    const char *bundle_path, *proc_root, *sys_root;
    uint64_t target_bytes;
    unsigned rounds;
    enum bnr_domain domain;
    bool linux_vm;
    bnr_probe_timing *timing_out;
} bnr_probe_options;
/* Read-only check. Pending VRAM does not consume system-memory backing here;
 * its separate device ledger still checks carve-out capacity. */
int bnr_probe_capacity_headroom(const char *proc_root, enum bnr_domain domain,
                                uint64_t pending_bytes, uint64_t *available, bnr_error *error);
/* Actual hardware operations; caller owns device identity/ledger/lease gates. */
int bnr_probe_capacity(bnr_device *device, const bnr_probe_options *options, FILE *output,
                       bnr_error *error);
int bnr_probe_coherence(bnr_device *device, const bnr_probe_options *options, FILE *output,
                        bnr_error *error);
int bnr_probe_clocks(bnr_device *device, const bnr_probe_options *options, FILE *output,
                     bnr_error *error);
int bnr_probe_timestamp_calibration(bnr_device *device, FILE *output, bnr_error *error);
#endif
