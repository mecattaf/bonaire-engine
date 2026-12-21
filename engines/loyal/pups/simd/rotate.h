// SPDX-License-Identifier: GPL-3.0-only
#pragma once
#include <cmath>
#include <immintrin.h>

namespace pups_simd {

inline __m256 rotate8(__m256 x) {
    // Preserve each binary butterfly, including the direction of subtract.
    auto evens=_mm256_moveldup_ps(x);
    auto odds=_mm256_movehdup_ps(x);
    auto p=_mm256_permute_ps(_mm256_addsub_ps(evens,odds),0xb1);
    auto a=_mm256_permute_ps(p,0x44), b=_mm256_permute_ps(p,0xee);
    auto q=_mm256_blend_ps(_mm256_add_ps(a,b),_mm256_sub_ps(a,b),0xcc);
    auto lo=_mm256_permute2f128_ps(q,q,0x00);
    auto hi=_mm256_permute2f128_ps(q,q,0x11);
    return _mm256_blend_ps(_mm256_add_ps(lo,hi),_mm256_sub_ps(lo,hi),0xf0);
}

inline void butterfly(__m256 &a,__m256 &b) {
    auto lo=_mm256_add_ps(a,b);
    b=_mm256_sub_ps(a,b);
    a=lo;
}

// Independent 512-column blocks. Apply the original signs last.
inline void rotate(float *x, int width,const float *signs) {
    const auto scale=_mm256_set1_ps(1/std::sqrt(512.f));
    for (int i=0;i<width;i+=32) {
        auto a=rotate8(_mm256_loadu_ps(x+i));
        auto b=rotate8(_mm256_loadu_ps(x+i+8));
        auto c=rotate8(_mm256_loadu_ps(x+i+16));
        auto d=rotate8(_mm256_loadu_ps(x+i+24));
        butterfly(a,b);
        butterfly(c,d);
        butterfly(a,c);
        butterfly(b,d);
        _mm256_storeu_ps(x+i,a);
        _mm256_storeu_ps(x+i+8,b);
        _mm256_storeu_ps(x+i+16,c);
        _mm256_storeu_ps(x+i+24,d);
    }
    for (int block=0;block<width;block+=512) {
        for (int j=block;j<block+32;j+=8) {
            for (int i=j;i<block+512;i+=128) {
                auto a=_mm256_loadu_ps(x+i);
                auto b=_mm256_loadu_ps(x+i+32);
                auto c=_mm256_loadu_ps(x+i+64);
                auto d=_mm256_loadu_ps(x+i+96);
                butterfly(a,b);
                butterfly(c,d);
                butterfly(a,c);
                butterfly(b,d);
                _mm256_storeu_ps(x+i,a);
                _mm256_storeu_ps(x+i+32,b);
                _mm256_storeu_ps(x+i+64,c);
                _mm256_storeu_ps(x+i+96,d);
            }
        }
        for (int i=block;i<block+128;i+=8) {
            auto a=_mm256_loadu_ps(x+i);
            auto b=_mm256_loadu_ps(x+i+128);
            auto c=_mm256_loadu_ps(x+i+256);
            auto d=_mm256_loadu_ps(x+i+384);
            butterfly(a,b);
            butterfly(c,d);
            butterfly(a,c);
            butterfly(b,d);
            _mm256_storeu_ps(x+i,_mm256_mul_ps(a,_mm256_mul_ps(scale,_mm256_loadu_ps(signs+i))));
            _mm256_storeu_ps(x+i+128,_mm256_mul_ps(b,_mm256_mul_ps(scale,_mm256_loadu_ps(signs+i+128))));
            _mm256_storeu_ps(x+i+256,_mm256_mul_ps(c,_mm256_mul_ps(scale,_mm256_loadu_ps(signs+i+256))));
            _mm256_storeu_ps(x+i+384,_mm256_mul_ps(d,_mm256_mul_ps(scale,_mm256_loadu_ps(signs+i+384))));
        }
    }
}

} // namespace pups_simd
