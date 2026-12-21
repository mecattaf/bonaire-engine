/* SPDX-License-Identifier: GPL-3.0-only
 * Jaguar SSSE3 + F16C, pinned ggml TQ1_0 x Q8_K ABI. Keep the donor's
 * activation conversion, block scales and scalar FP32 summation order. */
#define GGML_COMMON_DECL_C
#include "ggml-common.h"
#include <immintrin.h>
#include <stdlib.h>
#include <string.h>

static inline __m128i three(__m128i q) {
    return _mm_add_epi8(q, _mm_add_epi8(q, q));
}

static inline __m128i product(__m128i q, const int8_t *y) {
    /* floor(3*q/256) has transitions at bytes 86 and 171. */
    const __m128i u = _mm_xor_si128(q, _mm_set1_epi8(-128));
    const __m128i a = _mm_cmpgt_epi8(u, _mm_set1_epi8(85-128));
    const __m128i b = _mm_cmpgt_epi8(u, _mm_set1_epi8(170-128));
    const __m128i d = _mm_sub_epi8(_mm_setzero_si128(), _mm_add_epi8(a,b));
    return _mm_maddubs_epi16(d, _mm_loadu_si128((const __m128i *)y));
}

static inline __m128i five(const uint8_t *q, const int8_t *y, unsigned stride) {
    __m128i digit = _mm_loadu_si128((const __m128i *)q);
    __m128i sum = product(digit,y);
    for (unsigned j=1; j<5; ++j) {
        digit = three(digit);
        sum = _mm_add_epi16(sum, product(digit,y+j*stride));
    }
    return sum;
}

static inline int block(const block_tq1_0 *x, const block_q8_K *y) {
    /* Three groups of five 16-byte vectors plus four digits of four bytes.
     * Each accumulated lane is bounded by 32*2*128 before centering. */
    __m128i a = five(x->qs, y->qs, 32);
    __m128i b = five(x->qs+16, y->qs+16, 32);
    __m128i c = five(x->qs+32, y->qs+160, 16);
    int h;
    memcpy(&h, x->qh, sizeof(h));
    __m128i q = _mm_cvtsi32_si128(h);
    __m128i r = three(q);
    __m128i pair = _mm_unpacklo_epi32(q,r);
    __m128i tail = _mm_unpacklo_epi64(pair, three(three(pair)));
    __m128i d = product(tail,y->qs+240);
    __m128i sums = _mm_add_epi16(_mm_add_epi16(a,b), _mm_add_epi16(c,d));
    __m128i bias = _mm_add_epi16(_mm_loadu_si128((const __m128i *)y->bsums),
                                 _mm_loadu_si128((const __m128i *)(y->bsums+8)));
    __m128i v = _mm_madd_epi16(_mm_sub_epi16(sums,bias), _mm_set1_epi16(1));
    v = _mm_add_epi32(v, _mm_srli_si128(v,8));
    return _mm_cvtsi128_si32(_mm_add_epi32(v,_mm_srli_si128(v,4)));
}

/* The static linker redirects only the pinned CPU backend's TQ1 dot call. */
void __wrap_ggml_vec_dot_tq1_0_q8_K(int n, float *s, size_t bs, const void *vx, size_t bx,
                                    const void *vy, size_t by, int nrc) {
    (void)bs; (void)bx; (void)by;
    if (nrc != 1 || n < 0 || n%256) abort();
    const block_tq1_0 *x = vx;
    const block_q8_K *y = vy;
    float sum = 0;
    for (int i=0; i<n/256; ++i) {
        /* ggml may leave bsums uninitialized on an all-zero activation. */
        if (y[i].d != 0.0f)
            sum += (float)block(x+i,y+i) * (_cvtsh_ss(x[i].d) * y[i].d);
    }
    *s = sum;
}
