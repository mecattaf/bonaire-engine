/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef BONAIRE_QWEN35_SPEC_H
#define BONAIRE_QWEN35_SPEC_H
#include "control.h"
#define BQ_SPEC_TENSOR_COUNT 12
#define BQ_SPEC_KERNEL_COUNT 8
#define BQ_SPEC_KMAX 3
/* Exact PMTP record order from Garlic engine_spec.inc at 0dbdb78. */
enum bq_spec_tensor {
    BQS_PRE_E,
    BQS_PRE_H,
    BQS_FC,
    BQS_ATTN_NORM,
    BQS_MLP_NORM,
    BQS_Q_NORM,
    BQS_K_NORM,
    BQS_QKV,
    BQS_O_WEIGHT,
    BQS_GU_WEIGHT,
    BQS_DOWN_WEIGHT,
    BQS_NORM
};
typedef struct {
    uint32_t draft_rows;
    uint64_t weight_bytes, table_bytes;
    bq_tensor tensors[BQ_SPEC_TENSOR_COUNT];
} bq_spec_descriptor;
enum bq_spec_workspace {
    BQS_E,
    BQS_HC,
    BQS_X_CAT,
    BQS_X,
    BQS_XN,
    BQS_OUTPUT,
    BQS_ATTN,
    BQS_DRAFT_LOGITS,
    BQS_VERIFY_LOGITS,
    BQS_RAW,
    BQS_XS,
    BQS_STATE,
    BQS_WORKSPACE_COUNT
};
/* CPU state words are read/written only while the package owns a retired fence. */
enum bq_spec_state_word {
    BQS_ST_STOP = 0,
    BQS_ST_K = 1,
    BQS_ST_D = 2,
    BQS_ST_J = 8,
    BQS_ST_NEXT = 9,
    BQS_ST_COMMIT = 10,
    BQS_ST_REJ = 11,
    BQS_ST_STOPROWS = 12
};
typedef struct {
    bq_control *control;
    const bq_spec_descriptor *descriptor;
    bne_ref tensors[BQ_SPEC_TENSOR_COUNT], workspace[BQS_WORKSPACE_COUNT];
    bne_ref table, key_cache, value_cache;
    uint64_t tq_split;
    const bne_kernel *kernels[BQ_SPEC_KERNEL_COUNT];
    uint32_t pbase, kmax;
    float theta;
} bq_spec;
size_t bq_spec_kernel_templates(bne_kernel *kernels, size_t capacity);
int bq_spec_bind(bq_spec *spec, bq_control *control, const bq_spec_descriptor *descriptor,
                 const bne_kernel *kernels, size_t kernel_count, bnr_error *error);
int bq_spec_validate(const bq_spec *spec, bnr_error *error);
/* Append after a native batched main-model prefill; PF_X contains its final rows. */
int bq_spec_emit_prefill(bq_spec *spec, bne_ref stage, uint32_t count, uint32_t first_position,
                         bnr_error *error);
/* Caller zeros ST_STOP/ST_K before this submission; for kmax==0 it sets STOP=1.
 * rows are vocabulary-head row IDs; a staged final row is at BQ_STAGING. */
int bq_spec_emit_draft(bq_spec *spec, const uint32_t *rows, uint32_t count,
                       uint32_t first_pair_position, bool stage_last, float inverse_temperature,
                       uint32_t seed, bnr_error *error);
/* Caller sets ST_K and optionally stages row0. Writes acceptance and commits
 * only ST_COMMIT recurrent positions. CPU frontier advances by ST_J+1 after
 * successful completion, never blindly by proposed+1. */
int bq_spec_emit_verify(bq_spec *spec, uint32_t row0, bool staged, uint32_t position,
                        uint32_t proposed, float inverse_temperature, uint32_t seed,
                        bnr_error *error);
/* Own submission before the next draft: non-overlapping temporary copy. */
int bq_spec_emit_shift_carry(bq_spec *spec, uint32_t accepted, bnr_error *error);
/* Stop token path still feeds accepted pairs and updates carry; no new draft. */
int bq_spec_emit_stop_carry(bq_spec *spec, const uint32_t *rows, uint32_t accepted,
                            uint32_t first_pair_position, bnr_error *error);
#endif
