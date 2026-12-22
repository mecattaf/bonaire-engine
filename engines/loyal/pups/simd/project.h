// SPDX-License-Identifier: GPL-3.0-only
#pragma once
#include <cstdint>
#include <immintrin.h>

#ifdef PUPS_RECYCLE_LAB
#include <cstring>
#endif

namespace pups_simd {

#ifdef PUPS_RECYCLE_LAB
// The recycled records can live in retired float arrays. Read their
// scale bits as bytes, which do not need uint16_t object lifetimes.
struct Scales {
    const uint8_t *base;
    Scales operator+(unsigned i) const { return {base+i*sizeof(uint16_t)}; }
    uint16_t operator[](unsigned i) const {
        uint16_t value;
        std::memcpy(&value,base+i*sizeof(value),sizeof(value));
        return value;
    }
};
#else
using Scales = const uint16_t *;
#endif

inline float reduce(__m128 v) {
    v=_mm_add_ps(v,_mm_movehl_ps(v,v));
    return _mm_cvtss_f32(_mm_add_ss(v,_mm_shuffle_ps(v,v,0x55)));
}
inline float finish(__m256 a,__m256 b) {
    auto t=_mm256_add_ps(a,b);
    return reduce(_mm_add_ps(_mm256_castps256_ps128(t),_mm256_extractf128_ps(t,1)));
}

// Every quartet uses the same FP16 group scale and one of four step
// tables. The start phase advances by 16 % 5 for each packed ratio byte.
struct TritReader {
    const uint8_t (*parts)[512];
    const float *steps;
    template<unsigned phase, unsigned group>
    inline __m128 weight(const uint8_t *p, unsigned ratio, __m128 scale) const {
        constexpr unsigned at=(phase+4*group)/5;
        constexpr unsigned digit=(phase+4*group)%5;
        const auto *t=parts[digit];
        unsigned pat=t[p[at]];
        if constexpr (digit>=2) pat+=t[256+p[at+1]];
        unsigned table=(ratio>>(2*group))&3;
        return _mm_mul_ps(_mm_loadu_ps(steps+4*(81*table+pat)),scale);
    }

    template<unsigned phase, bool gemv>
    inline void group(const uint8_t *p, unsigned ratio, __m128 scale, const float *x,
                      float *row, unsigned col, __m128 &s0, __m128 &s1, __m128 &s2, __m128 &s3) const {
        auto w0=weight<phase,0>(p,ratio,scale);
        auto w1=weight<phase,1>(p,ratio,scale);
        auto w2=weight<phase,2>(p,ratio,scale);
        auto w3=weight<phase,3>(p,ratio,scale);
        if constexpr (gemv) {
            s0=_mm_add_ps(s0,_mm_mul_ps(w0,_mm_loadu_ps(x+col)));
            s1=_mm_add_ps(s1,_mm_mul_ps(w1,_mm_loadu_ps(x+col+4)));
            s2=_mm_add_ps(s2,_mm_mul_ps(w2,_mm_loadu_ps(x+col+8)));
            s3=_mm_add_ps(s3,_mm_mul_ps(w3,_mm_loadu_ps(x+col+12)));
        } else {
            _mm_store_ps(row+col,w0);
            _mm_store_ps(row+col+4,w1);
            _mm_store_ps(row+col+8,w2);
            _mm_store_ps(row+col+12,w3);
        }
    }

    template<bool gemv>
    inline float decode(const uint8_t *trits,const uint8_t *ratio,Scales scale,
                        unsigned first,unsigned n,const float *x,float *row) const {
        __m128 s0=_mm_setzero_ps(),s1=s0,s2=s0,s3=s0;
        for (unsigned j=0;j<n;j+=256) {
            __m128 d=_mm_set1_ps(_cvtsh_ss(scale[j/256]));
            const unsigned start=first+j;
            unsigned i=0;
            const uint8_t *p=trits+start/5;
            const uint8_t *r=ratio+j/16;
            // Each phase has fixed byte offsets and masks. Peel enough
            // 16-element runs to align to a five-byte packing cycle.
#define PUPS_GROUP(k) do { group<k,gemv>(p,r[i],d,x,row,j+i*16,s0,s1,s2,s3); ++i; p+=(k==4?4:3); } while (0)
            switch (start%5) {
            case 1: PUPS_GROUP(1); [[fallthrough]];
            case 2: PUPS_GROUP(2); [[fallthrough]];
            case 3: PUPS_GROUP(3); [[fallthrough]];
            case 4: PUPS_GROUP(4);
            }
            while (i+5<=16) {
                PUPS_GROUP(0); PUPS_GROUP(1); PUPS_GROUP(2); PUPS_GROUP(3); PUPS_GROUP(4);
            }
            if (i<16) PUPS_GROUP(0);
            if (i<16) PUPS_GROUP(1);
            if (i<16) PUPS_GROUP(2);
            if (i<16) PUPS_GROUP(3);
#undef PUPS_GROUP
        }
        // Preserve the original reduction tree of two AVX1 accumulators.
        return reduce(_mm_add_ps(_mm_add_ps(s0,s2),_mm_add_ps(s1,s3)));
    }
};

inline void dots(const float *row,const float *const *inputs,float **outputs,
                 int count,int r,int n) {
    int t=0;
    for (;t+4<=count;t+=4) {
        const float *a=inputs[t],*b=inputs[t+1],*c=inputs[t+2],*d=inputs[t+3];
        __m256 a0=_mm256_setzero_ps(),a1=a0,b0=a0,b1=a0,c0=a0,c1=a0,d0=a0,d1=a0;
        for (int j=0;j<n;j+=16) {
            __m256 lo=_mm256_load_ps(row+j),hi=_mm256_load_ps(row+j+8);
            a0=_mm256_add_ps(a0,_mm256_mul_ps(lo,_mm256_loadu_ps(a+j)));
            a1=_mm256_add_ps(a1,_mm256_mul_ps(hi,_mm256_loadu_ps(a+j+8)));
            b0=_mm256_add_ps(b0,_mm256_mul_ps(lo,_mm256_loadu_ps(b+j)));
            b1=_mm256_add_ps(b1,_mm256_mul_ps(hi,_mm256_loadu_ps(b+j+8)));
            c0=_mm256_add_ps(c0,_mm256_mul_ps(lo,_mm256_loadu_ps(c+j)));
            c1=_mm256_add_ps(c1,_mm256_mul_ps(hi,_mm256_loadu_ps(c+j+8)));
            d0=_mm256_add_ps(d0,_mm256_mul_ps(lo,_mm256_loadu_ps(d+j)));
            d1=_mm256_add_ps(d1,_mm256_mul_ps(hi,_mm256_loadu_ps(d+j+8)));
        }
        outputs[t][r]=finish(a0,a1);
        outputs[t+1][r]=finish(b0,b1);
        outputs[t+2][r]=finish(c0,c1);
        outputs[t+3][r]=finish(d0,d1);
    }
    for (;t<count;t++) {
        __m256 lo=_mm256_setzero_ps(),hi=lo;
        for (int j=0;j<n;j+=16) {
            lo=_mm256_add_ps(lo,_mm256_mul_ps(_mm256_load_ps(row+j),_mm256_loadu_ps(inputs[t]+j)));
            hi=_mm256_add_ps(hi,_mm256_mul_ps(_mm256_load_ps(row+j+8),_mm256_loadu_ps(inputs[t]+j+8)));
        }
        outputs[t][r]=finish(lo,hi);
    }
}

// Receives a verified v2 slot and the same original lookup table, scales,
// phases and ratio bits as the scalar-address path.
template<int width>
inline void project(const uint8_t *base,int key,int first,int end,const float *const *inputs,
                    float **outputs,int count,const uint8_t parts[5][512],const float *steps) {
    static_assert(width==512 || width==2048);
    constexpr bool down=width==512;
    constexpr int rows=down?2048:1024;
    const auto *trits=base+(down?567040:0);
#ifdef PUPS_RECYCLE_LAB
    Scales scales{base+(down?776960:419584)};
#else
    const auto *scales=(const uint16_t *)(base+(down?776960:419584));
#endif
    const auto *ratio=base+(down?785152:435968);
    unsigned phase=(key%64)*(rows*width)%5;
    TritReader reader{parts,steps};
    if (count==1) {
        for (int r=first;r<end;r++) {
            outputs[0][r]=reader.decode<true>(trits,ratio+r*(width/16),scales+r*(width/256),
                                             phase+r*width,width,inputs[0],nullptr);
        }
    } else {
        alignas(64) float row[width];
        for (int r=first;r<end;r++) {
            reader.decode<false>(trits,ratio+r*(width/16),scales+r*(width/256),
                                 phase+r*width,width,nullptr,row);
            dots(row,inputs,outputs,count,r,width);
        }
    }
}

} // namespace pups_simd
