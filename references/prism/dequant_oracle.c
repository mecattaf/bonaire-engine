/* Exact dequant function from PrismML-Eng/llama.cpp 43f31f4. MIT; see LICENSE.llama.cpp. */
#include <assert.h>
#include <stdint.h>
#include <stddef.h>
#include <math.h>
#define GGML_RESTRICT restrict
#define QK_PTQ1_0 128
typedef struct { uint8_t qs[24]; uint8_t qh[2]; uint16_t d; } block_ptq1_0;
static const size_t ptq1_0_stages[3] = {32, 16, 8};
static float half_to_float(uint16_t bits) {
 unsigned e=(bits>>10)&31, m=bits&1023;
 float x=e==0 ? ldexpf((float)m,-24) : e==31 ? (m ? NAN : INFINITY) : ldexpf(1.0f+(float)m/1024,(int)e-15);
 return bits&0x8000 ? -x : x;
}
#define GGML_FP16_TO_FP32(x) half_to_float(x)
void dequantize_row_ptq1_0(const block_ptq1_0 * GGML_RESTRICT x, float * GGML_RESTRICT y, int64_t k) {
    assert(k % QK_PTQ1_0 == 0);
    const int64_t nb = k / QK_PTQ1_0;

    const uint8_t pow3[6] = {1, 3, 9, 27, 81, 243};

    for (int64_t i = 0; i < nb; ++i) {
        const float d = GGML_FP16_TO_FP32(x[i].d);

        size_t j = 0;
        for (size_t s = 0; s < 3; ++s) {
            const size_t c = ptq1_0_stages[s];
            for (; j + c <= sizeof(x->qs); j += c) {
                for (size_t n = 0; n < 5; ++n) {
                    for (size_t m = 0; m < c; ++m) {
                        uint8_t q = x[i].qs[j + m] * pow3[n];
                        int16_t xi = ((uint16_t) q * 3) >> 8;
                        *y++ = (float) (xi - 1) * d;
                    }
                }
            }
        }
        for (size_t n = 0; n < 4; ++n) {
            for (size_t h = 0; h < sizeof(x->qh); ++h) {
                uint8_t q = x[i].qh[h] * pow3[n];
                int16_t xi = ((uint16_t) q * 3) >> 8;
                *y++ = (float) (xi - 1) * d;
            }
        }
    }
}
