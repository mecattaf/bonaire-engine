/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef BONAIRE_QWEN35_CONTROL_H
#define BONAIRE_QWEN35_CONTROL_H
#include "engine.h"

#define BQ_MAX_LAYERS 64
#define BQ_MAX_TENSORS 640
#define BQ_KERNEL_COUNT 70
#define BQ_CONTROL_INDEX_SHA256 "a941bdaf4d031af36f8010aa5e56ab9f9991785401c64519f2f53f5d2d880295"
#define BQ_CONTROL_BUNDLE_SHA256 "5e06cd28a07f37ed858bf77c9e1feee079a5d5cf8f953f93c053a62cee8e20fa"
typedef struct {
    uint64_t offset, bytes, scales;
    uint32_t rows, columns, format;
} bq_tensor;
typedef struct {
    uint32_t layers, hidden, intermediate, query_heads, kv_heads, head_dim, vocab, context_cap;
    uint32_t key_heads, value_heads, key_dim, value_dim, rope_dim, head_index, tensor_count;
    uint64_t attention_mask, resident_weight_bytes, file_weight_bytes;
    float epsilon, rope_theta;
    bool cpu_embedding, vocab_map;
    uint32_t layer_base[BQ_MAX_LAYERS];
    bq_tensor tensors[BQ_MAX_TENSORS];
} bq_descriptor;
enum bq_workspace {
    BQ_X,
    BQ_XN,
    BQ_ATTN,
    BQ_HMLP,
    BQ_QKV,
    BQ_LIN,
    BQ_O,
    BQ_GU,
    BQ_DOWN,
    BQ_LOGITS,
    BQ_LAST,
    BQ_HISTORY,
    BQ_STAGING,
    BQ_ROPE,
    BQ_ATTN_PART,
    BQ_TQ_TABLE,
    BQ_BSUM,
    BQ_X8,
    BQ_DX8,
    BQ_INIT8,
    BQ_YP,
    BQ_PF_X,
    BQ_PF_XN,
    BQ_PF_A,
    BQ_PF_H,
    BQ_WORKSPACE_COUNT
};
typedef struct {
    uint32_t rows, columns, format;
    uint8_t variant[4];
} bq_swar_tuning;
typedef struct {
    const bq_descriptor *descriptor;
    bne_ref tensors[BQ_MAX_TENSORS], workspace[BQ_WORKSPACE_COUNT];
    bne_ref key_cache[BQ_MAX_LAYERS], value_cache[BQ_MAX_LAYERS];
    const bne_kernel *kernels[BQ_KERNEL_COUNT];
    const bq_swar_tuning *tuning;
    size_t tuning_count;
    int forced_swar_variant;
    uint32_t partial_rows, prefill_rows, staging_rows;
    uint64_t tq_split, kv_split;
    bool turboquant;
    bne_sink sink;
    int32_t emitting_layer;
    uint32_t emitting_position, emitting_count;
} bq_control;

/* Reads the exact pinned PMQ5 control index. The API is intentionally separate
 * from published GGUF descriptors: those may not inherit control numerics. */
int bq_read_control_index(const char *path, bq_descriptor *descriptor, bnr_error *error);
/* Templates carry static symbol/schema/interface selection. Package tooling
 * supplies the actual compiled bnr_kernel metadata and GPU entry once. */
size_t bq_kernel_templates(bne_kernel *kernels, size_t capacity);
const char *bq_control_manifest_sha256(void);
bool bq_control_has_kernel(const char *symbol);
int bq_bind_control(bq_control *control, const bq_descriptor *descriptor, const bne_kernel *kernels,
                    size_t kernel_count, bne_sink sink, bnr_error *error);
int bq_control_validate(const bq_control *control, bnr_error *error);
/* Shared pinned manifest selection/emission for optional control features. */
bool bq_control_kernel_template(const char *symbol, bne_kernel *kernel);
const bne_kernel *bq_control_kernel(const bq_control *control, const char *symbol);
int bq_emit_named(bq_control *control, const char *symbol, uint32_t groups, uint32_t threads,
                  const bne_arg *arguments, unsigned count, bnr_error *error);
int bq_emit_product(bq_control *control, const bq_tensor *tensor, bne_ref weights, bne_ref input,
                    bne_ref output, uint32_t count, uint32_t accumulate, bne_ref gate,
                    bnr_error *error);
int bq_emit_step(bq_control *control, uint32_t position, uint32_t forced_token,
                 uint32_t staging_slot, bool sample, float inverse_temperature, uint32_t seed,
                 bnr_error *error);
int bq_emit_prefill(bq_control *control, bne_ref stage, const uint32_t *tokens, uint32_t count,
                    uint32_t first_position, bool sample, float inverse_temperature, uint32_t seed,
                    bnr_error *error);
uint64_t bq_recurrent_state_bytes(const bq_control *control, bool mtp_carry);
int bq_emit_state_copy(bq_control *control, bne_ref snapshot, bool save, bne_ref mtp_carry,
                       bnr_error *error);
/* MTP is deliberately explicit until replay/commit traces have parity. */
int bq_emit_mtp_unsupported(bnr_error *error);
#endif
