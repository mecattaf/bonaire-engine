#ifndef BONAIRE_LOYAL_INDEX_H
#define BONAIRE_LOYAL_INDEX_H

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

enum {
    LOYAL_INDEX_CONTEXT = 16384,
    LOYAL_INDEX_GROUP = 4,
    LOYAL_INDEX_WIDTH = 128,
    LOYAL_INDEX_HEADS = 4,
    LOYAL_INDEX_BUDGET = 2048,
    LOYAL_INDEX_MAX_IDS = LOYAL_INDEX_BUDGET + LOYAL_INDEX_GROUP - 1
};

/* One unpadded Qwen4 text sequence, one full-attention layer. Allocate
 * zero-initialized off stack. Save this state together with the KV cache. */
struct loyal_index {
    uint32_t count;
    float tail[LOYAL_INDEX_GROUP - 1][LOYAL_INDEX_WIDTH];
    float keys[LOYAL_INDEX_CONTEXT / LOYAL_INDEX_GROUP][LOYAL_INDEX_WIDTH];
};

/* Append raw [4 queries, 1 key] from index_qk_proj. Norm weights exclude
 * the implicit +1. position is zero-based and must equal state->count.
 * ids has room for LOYAL_INDEX_MAX_IDS unique ascending KV positions.
 * Returns number written or -1 on invalid input, leaving state unchanged.
 * Inputs, state and output must not overlap. */
int loyal_index_append(struct loyal_index *state, size_t position,
                       const float *qk, const float *q_norm,
                       const float *k_norm, uint16_t *ids);

/* Stateless selection for validation or a caller with prepared rows.
 * query is normalized and rotated [4,128] FP32, keys are rotated FP32
 * [count/4,128] in token order. count includes the current query.
 * If supplied, scores receives count/4 FP32 scores, including when all
 * groups fit. Returns the same ascending IDs and count as append. */
int loyal_index_select(size_t count, const float *query, const float *keys,
                       uint16_t *ids, float *scores);

#ifdef __cplusplus
}
#endif

#endif
