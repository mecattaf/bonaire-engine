/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef BONAIRE_QWEN35_PROMPT_H
#define BONAIRE_QWEN35_PROMPT_H
#include "control.h"
typedef struct {
    uint32_t offset, count, staging_row;
    bool batched, sample;
} bq_prompt_chunk;
/* Native control policy: n<4 uses scalar steps; larger prompts use first8,
 * then prefill_rows, alternating the two staging halves. */
int bq_prompt_next(uint32_t total, uint32_t offset, uint32_t prefill_rows, bq_prompt_chunk *chunk,
                   bnr_error *error);
int bq_emit_prompt_chunk(bq_control *control, const bq_prompt_chunk *chunk, const uint32_t *tokens,
                         uint32_t first_position, float inverse_temperature, uint32_t seed,
                         bnr_error *error);
#endif
