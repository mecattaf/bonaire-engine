/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef BONAIRE_QWEN35_TUNING_H
#define BONAIRE_QWEN35_TUNING_H
#include "control.h"
typedef struct {
    uint32_t rows, columns, format, rows_per_group[2];
    char kernels[2][32];
} bq_mm_tuning_record;
typedef struct {
    int32_t swar_fixed;
    uint32_t prefill_rows, swar_count, mm_count;
    uint64_t partial_rows;
    bq_swar_tuning swar[24];
    bq_mm_tuning_record mm[8];
    char source_sha256[65], binary_sha256[65];
} bq_tuning_fixture;
/* Both hashes are mandatory: the untouched Orbis JSON identity and the host
 * converter's binary artifact identity. Parsing is bounded to 1124 bytes. */
int bq_read_tuning_fixture(const char *path, const char *expected_binary_sha256,
                           const char *expected_source_sha256, bq_tuning_fixture *fixture,
                           bnr_error *error);
#endif
