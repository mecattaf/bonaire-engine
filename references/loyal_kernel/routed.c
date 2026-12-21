/* SPDX-License-Identifier: GPL-3.0-or-later
 * CPU trace reference for the two packed expert projections. Decode one
 * FP32 row for all tokens routed to this expert, then discard it.
 */
#include <stdint.h>

typedef float four __attribute__((ext_vector_type(4), aligned(4)));
typedef float wide __attribute__((ext_vector_type(16), aligned(4)));

void project(const uint8_t *trits, const _Float16 *scale, const uint8_t *ratio,
             unsigned phase, unsigned rows, unsigned width, const uint8_t *parts,
             const four *lut, const wide *input, float *output, unsigned count) {
    _Alignas(64) four w[512];
    for (unsigned row = 0; row < rows; ++row) {
        for (unsigned b = 0; b < width / 256; ++b) {
            unsigned block = row * (width / 256) + b;
            float d = scale[block];
            unsigned start = phase + 256 * block;
            for (unsigned k = 0; k < 64; ++k) {
                unsigned i = (start + k * 4) / 5, p = (start + k * 4) % 5;
                const uint8_t *digits = parts + p * 512;
                unsigned pat = digits[trits[i]] + digits[256 + trits[i + (p >= 2)]];
                unsigned code = (ratio[block * 16 + k / 4] >> (2 * (k % 4))) & 3;
                w[b * 64 + k] = lut[code * 81 + pat] * d;
            }
        }
        for (unsigned t = 0; t < count; ++t) {
            wide sum = 0;
            for (unsigned k = 0; k < width / 16; ++k)
                sum += ((const wide *)w)[k] * input[t * (width / 16) + k];
            for (unsigned step = 8; step; step /= 2)
                for (unsigned i = 0; i < step; ++i)
                    sum[i] += sum[i + step];
            output[t * rows + row] = sum[0];
        }
    }
}
