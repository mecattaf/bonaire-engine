/* SPDX-License-Identifier: MIT
 * PQ2 function verbatim from PrismML-Eng/llama.cpp 43f31f400c66dd44ce52a044119db77c271fed06,
 * ggml/src/ggml-quants.c. The PTQ source is the existing pinned oracle.
 * See references/prism/LICENSE.llama.cpp. CPU fixture only.
 */
#include "../../references/prism/dequant_oracle.c"
#define QK_PQ2_0 128
typedef struct {
    uint16_t d;
    uint8_t qs[QK_PQ2_0 / 4];
} block_pq2_0;
_Static_assert(sizeof(block_pq2_0) == 34, "published PQ2 ABI");
void dequantize_row_pq2_0(const block_pq2_0 * GGML_RESTRICT x, float * GGML_RESTRICT y, int64_t k) {
    static const int qk = QK_PQ2_0;

    assert(k % qk == 0);

    const int nb = k / qk;

    for (int i = 0; i < nb; i++) {
        const float d = GGML_FP16_TO_FP32(x[i].d);

        for (int j = 0; j < qk; ++j) {
            const int byte_index = j / 4;
            const int bit_offset = (j % 4) * 2;
            const uint8_t q = (x[i].qs[byte_index] >> bit_offset) & 0x03;
            // 00=-1, 01=0, 10=+1, 11=+2
            y[i*qk + j] = ((int)q - 1) * d;
        }
    }
}
