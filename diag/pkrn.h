/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef BNR_PKRN_H
#define BNR_PKRN_H
#include "bonaire_device.h"
#include "linux_vm_bundles.h"
#define BNR_CONTROL_BUNDLE_SHA256 "5e06cd28a07f37ed858bf77c9e1feee079a5d5cf8f953f93c053a62cee8e20fa"
#define BNR_CONTROL_TEXT_SHA256 "1bfafc89262aecd93ea02e2465ba562cf4c650c12f59c604e36abb28bd10873d"
typedef struct {
    unsigned char *data;
    size_t bytes;
    uint32_t count, text_bytes;
    const unsigned char *text;
    char sha256[65], text_sha256[65];
} bnr_bundle;
int bnr_bundle_load(const char *path, const char *expected_sha256, bnr_bundle *bundle,
                    bnr_error *error);
int bnr_bundle_kernel(const bnr_bundle *bundle, const char *symbol, uint64_t code_va,
                      uint32_t kernarg_size, const uint32_t local[3], bnr_kernel *kernel,
                      bnr_error *error);
void bnr_bundle_free(bnr_bundle *bundle);
#endif
