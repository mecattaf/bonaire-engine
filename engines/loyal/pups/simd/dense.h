// SPDX-License-Identifier: GPL-3.0-only
#pragma once
#include "project.h"
#include <algorithm>

namespace pups_simd {

// Input x is an integer code in [-127,128] times a finite clamped FP16
// scale. For a nonzero x with exponent e, adding a like-signed 2^(e+16)
// gives an FP32 spacing of 2^(e-7), exactly one BF16 ulp at x. The
// subtraction is exact. x=0 has positive sign since the scale is positive.
// Requires round-to-nearest-even, no reassociation, no contraction.
inline __m256 round_bf16(__m256 x) {
    auto mask=_mm256_castsi256_ps(_mm256_set1_epi32(-8388608));
    auto bias=_mm256_mul_ps(_mm256_and_ps(x,mask),_mm256_set1_ps(65536.f));
    return _mm256_sub_ps(_mm256_add_ps(x,bias),bias);
}

// Interleave code bytes with 0x64 to form binary16 encodings of exactly
// 1024 + q. F16C widens all eight at once. 1151 includes the zero point.
inline __m256 expand(__m128i encoded,__m256 d) {
    auto x=_mm256_sub_ps(_mm256_cvtph_ps(encoded),_mm256_set1_ps(1151.f));
    return round_bf16(_mm256_mul_ps(x,d));
}

template<bool gemv>
inline float u8(const uint8_t *q,const uint16_t *s,const float *x,float *row,int width) {
    __m256 s0=_mm256_setzero_ps(),s1=s0;
    auto high=_mm_set1_epi8(0x64);
    for (int j=0;j<width;j+=128) {
        __m256 d=_mm256_set1_ps(std::max(_cvtsh_ss(s[j/128]),1e-8f));
        for (int k=j;k<j+128;k+=16) {
            __m128i a=_mm_loadu_si128((const __m128i *)(q+k));
            auto w0=expand(_mm_unpacklo_epi8(a,high),d);
            auto w1=expand(_mm_unpackhi_epi8(a,high),d);
            if constexpr (gemv) {
                s0=_mm256_add_ps(s0,_mm256_mul_ps(w0,_mm256_loadu_ps(x+k)));
                s1=_mm256_add_ps(s1,_mm256_mul_ps(w1,_mm256_loadu_ps(x+k+8)));
            } else {
                _mm256_store_ps(row+k,w0);
                _mm256_store_ps(row+k+8,w1);
            }
        }
    }
    return finish(s0,s1);
}

template<bool gemv>
inline float bf16(const uint16_t *s,const float *x,float *row,int width) {
    __m128 s0=_mm_setzero_ps(),s1=s0,s2=s0,s3=s0;
    for (int k=0;k<width;k+=16) {
        auto a=_mm_loadu_si128((const __m128i *)(s+k));
        auto b=_mm_loadu_si128((const __m128i *)(s+k+8));
        auto zero=_mm_setzero_si128();
        auto w0=_mm_castsi128_ps(_mm_unpacklo_epi16(zero,a));
        auto w1=_mm_castsi128_ps(_mm_unpackhi_epi16(zero,a));
        auto w2=_mm_castsi128_ps(_mm_unpacklo_epi16(zero,b));
        auto w3=_mm_castsi128_ps(_mm_unpackhi_epi16(zero,b));
        if constexpr (gemv) {
            s0=_mm_add_ps(s0,_mm_mul_ps(w0,_mm_loadu_ps(x+k)));
            s1=_mm_add_ps(s1,_mm_mul_ps(w1,_mm_loadu_ps(x+k+4)));
            s2=_mm_add_ps(s2,_mm_mul_ps(w2,_mm_loadu_ps(x+k+8)));
            s3=_mm_add_ps(s3,_mm_mul_ps(w3,_mm_loadu_ps(x+k+12)));
        } else {
            _mm_store_ps(row+k,w0);
            _mm_store_ps(row+k+4,w1);
            _mm_store_ps(row+k+8,w2);
            _mm_store_ps(row+k+12,w3);
        }
    }
    return reduce(_mm_add_ps(_mm_add_ps(s0,s2),_mm_add_ps(s1,s3)));
}

// Compare paired rows and paired tokens in the same 32 KiB workspace.
inline void dots2(const float *row,const float *const *inputs,float **outputs,
                  int count,int r,int n) {
    int t=0;
    for (;t+2<=count;t+=2) {
        const float *a=inputs[t],*b=inputs[t+1];
        __m256 a0=_mm256_setzero_ps(),a1=a0,b0=a0,b1=a0,c0=a0,c1=a0,d0=a0,d1=a0;
        for (int j=0;j<n;j+=16) {
            __m256 x0=_mm256_loadu_ps(a+j),x1=_mm256_loadu_ps(a+j+8);
            __m256 y0=_mm256_loadu_ps(b+j),y1=_mm256_loadu_ps(b+j+8);
            __m256 p0=_mm256_load_ps(row+j),p1=_mm256_load_ps(row+j+8);
            __m256 q0=_mm256_load_ps(row+n+j),q1=_mm256_load_ps(row+n+j+8);
            a0=_mm256_add_ps(a0,_mm256_mul_ps(p0,x0));
            a1=_mm256_add_ps(a1,_mm256_mul_ps(p1,x1));
            b0=_mm256_add_ps(b0,_mm256_mul_ps(q0,x0));
            b1=_mm256_add_ps(b1,_mm256_mul_ps(q1,x1));
            c0=_mm256_add_ps(c0,_mm256_mul_ps(p0,y0));
            c1=_mm256_add_ps(c1,_mm256_mul_ps(p1,y1));
            d0=_mm256_add_ps(d0,_mm256_mul_ps(q0,y0));
            d1=_mm256_add_ps(d1,_mm256_mul_ps(q1,y1));
        }
        outputs[t][r]=finish(a0,a1);
        outputs[t][r+1]=finish(b0,b1);
        outputs[t+1][r]=finish(c0,c1);
        outputs[t+1][r+1]=finish(d0,d1);
    }
    if (t<count) {
        dots(row,inputs+t,outputs+t,1,r,n);
        dots(row+n,inputs+t,outputs+t,1,r+1,n);
    }
}

inline void dense(const uint8_t *q,const uint16_t *s,const float *x,float *out,
                  int rows,int width,int first,int end,int n,float *row) {
    if (n==1) {
        for (int r=first;r<end;r++) {
            int start=r*width;
            out[r]=q ? u8<true>(q+start,s+start/128,x,nullptr,width)
                     : bf16<true>(s+start,x,nullptr,width);
        }
        return;
    }
    const float *inputs[64];
    float *outputs[64];
    for (int i=0;i<n;++i) {
        inputs[i]=x+i*width;
        outputs[i]=out+i*rows;
    }
    if(width<=4096) for(;first+2<=end;first+=2) {
        int start=first*width;
        if (q) u8<false>(q+start,s+start/128,nullptr,row,width*2);
        else bf16<false>(s+start,nullptr,row,width*2);
        dots2(row,inputs,outputs,n,first,width);
    }
    for (int r=first;r<end;r++) {
        int start=r*width;
        if (q) u8<false>(q+start,s+start/128,nullptr,row,width);
        else bf16<false>(s+start,nullptr,row,width);
        dots(row,inputs,outputs,n,r,width);
    }
}

} // namespace pups_simd
