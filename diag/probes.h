/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef BNR_PROBES_H
#define BNR_PROBES_H
#include "bonaire_device.h"
#include <stdio.h>
#define BNR_DIAG_BUNDLE_SHA256 "fcabd3b377c3dcdda3be23233270d5dc0b63cac4267a0181468c971459c877a5"
typedef struct {
    const char *bundle_path, *proc_root, *sys_root;
    uint64_t target_bytes;
    unsigned rounds;
    enum bnr_domain domain;
} bnr_probe_options;
/* Actual hardware operations; caller owns device identity/ledger/lease gates. */
int bnr_probe_capacity(bnr_device *device, const bnr_probe_options *options, FILE *output,
                       bnr_error *error);
int bnr_probe_coherence(bnr_device *device, const bnr_probe_options *options, FILE *output,
                        bnr_error *error);
int bnr_probe_clocks(bnr_device *device, const bnr_probe_options *options, FILE *output,
                     bnr_error *error);
int bnr_probe_timestamp_calibration(bnr_device *device, FILE *output, bnr_error *error);
#endif
