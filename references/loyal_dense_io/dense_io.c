/* CPU reference for LoyalAI/loyal-6gb's untied, unrotated vocabulary tables.
 * Each row is 20 source blocks. No additional quantization or transformed copy. */
#include <math.h>
#include <stddef.h>
#include <stdint.h>

enum { WIDTH = 5120, VOCAB = 248320, EMBED_BYTES = 1680, HEAD_BYTES = 2200 };

/* Read the IEEE binary16 little-endian scale without unaligned loads. */
static float scale(const uint8_t *p) {
    unsigned v = p[0] | ((unsigned)p[1] << 8), exp = (v >> 10) & 31;
    if (exp == 31)
        return NAN;
    float x = ldexpf((float)((v & 1023) + (exp ? 1024 : 0)), exp ? (int)exp - 25 : -24);
    return v & 32768 ? -x : x;
}

int loyal_embedding_rows(const uint8_t *src, size_t bytes, unsigned rows, float *out) {
    if (!src || !out || !rows || rows > VOCAB || bytes != rows * EMBED_BYTES)
        return -1;
    for (unsigned block = 0; block < 20 * rows; ++block, src += 84, out += 256) {
        float d = scale(src + 80), m = scale(src + 82);
        if (!isfinite(d) || !isfinite(m))
            return -1;
        for (unsigned g = 0; g < 16; ++g) {
            float step = d * (src[g] & 15), bias = m * (src[g] >> 4);
            unsigned shift = g & 6;
            const uint8_t *q = src + 16 + (g / 8) * 32 + (g & 1) * 16;
            for (unsigned i = 0; i < 16; ++i)
                out[g * 16 + i] = step * ((q[i] >> shift) & 3) - bias;
        }
    }
    return 0;
}

/* Optionally expose each decoded row for bit comparison. Normal execution
 * needs only eight accumulators and the caller's final-normalized input. */
int loyal_head_rows(const uint8_t *src, size_t bytes, unsigned rows, const float *x,
                    float *logits, float *decoded) {
    if (!src || !x || !logits || !rows || rows > VOCAB || bytes != rows * HEAD_BYTES)
        return -1;
    for (unsigned row = 0; row < rows; ++row) {
        float acc[8] = {0};
        for (unsigned block = 0; block < 20; ++block, src += 110) {
            float d = scale(src + 108);
            if (!isfinite(d))
                return -1;
            for (unsigned g = 0; g < 16; ++g) {
                unsigned lo = (src[96 + g % 8] >> (4 * (g / 8))) & 15;
                unsigned hi = (src[104 + g % 4] >> (2 * (g / 4))) & 3;
                float step = d * ((int)(lo + 16 * hi) - 32);
                unsigned start = 256 * block + 16 * g;
                const uint8_t *q = src + 32 + (g / 8) * 32 + (g & 1) * 16;
                const uint8_t *high = src + (g & 1) * 16;
                for (unsigned i = 0; i < 16; ++i) {
                    int low = (q[i] >> (g & 6)) & 3;
                    float w = step * (low - ((high[i] >> (g / 2)) & 1 ? 0 : 4));
                    if (decoded)
                        decoded[(size_t)row * WIDTH + start + i] = w;
                    acc[i % 8] += w * x[start + i];
                }
            }
        }
        float sum = 0;
        for (unsigned i = 0; i < 8; ++i)
            sum += acc[i];
        if (!isfinite(sum))
            return -1;
        logits[row] = sum;
    }
    return 0;
}
