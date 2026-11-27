/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef BNR_SELFTEST_H
#define BNR_SELFTEST_H
#include "bonaire_device.h"
#include "pkrn.h"
typedef struct {
    uint64_t checked_elements, mismatches;
    bool addresses_differ, chained_add_pass, rewrite_pass, copy_pass, rmsnorm_pass, q4s_pass;
} bnr_selftest_result;
int bnr_selftest_run(bnr_device *device, const bnr_bundle *bundle, bnr_selftest_result *result,
                     bnr_error *error);
#endif
