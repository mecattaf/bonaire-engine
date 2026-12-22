// SPDX-License-Identifier: GPL-3.0-only
// Alternate projection tiles for the isolated CPU lab.
#pragma once
#include "dense.h"

namespace pups_simd {
// Compare a pair of rows with the existing paired dense tile. One
// call can decode both since the v2 scale groups and ratios are
// contiguous across row boundaries, and trit phase is absolute.
template<int width,int group=2>
inline void pair_project(const uint8_t *base,int key,int first,int end,const float *const *inputs,
                         float **outputs,int count,const uint8_t parts[5][512],const float *steps) {
    static_assert(width==512 || width==2048);
    static_assert(group==2 || group==3 || group==4);
    if (count<=1) {
        project<width>(base,key,first,end,inputs,outputs,count,parts,steps);
        return;
    }
    constexpr bool down=width==512;
    constexpr int rows=down?2048:1024;
    const auto *trits=base+(down?567040:0);
    const auto *scales=(const uint16_t *)(base+(down?776960:419584));
    const auto *ratio=base+(down?785152:435968);
    unsigned phase=(key%64)*(rows*width)%5;
    TritReader reader{parts,steps};
    alignas(64) float tile[width*group];
    int r=first;
    for (;r+group<=end;r+=group) {
        reader.decode<false>(trits,ratio+r*(width/16),scales+r*(width/256),
                             phase+r*width,group*width,nullptr,tile);
        if constexpr (group==2) {
            dots2(tile,inputs,outputs,count,r,width);
        } else {
            // Three or four projection rows share each token's input
            // loads. The lane reduction order stays exactly the same.
            for (int t=0;t<count;t++) {
                __m256 lo[group]{},hi[group]{};
                auto *x=inputs[t];
                for (int j=0;j<width;j+=16) {
                    auto a=_mm256_loadu_ps(x+j),b=_mm256_loadu_ps(x+j+8);
                    for (int u=0;u<group;u++) {
                        auto *w=tile+width*u+j;
                        lo[u]=_mm256_add_ps(lo[u],_mm256_mul_ps(a,_mm256_load_ps(w)));
                        hi[u]=_mm256_add_ps(hi[u],_mm256_mul_ps(b,_mm256_load_ps(w+8)));
                    }
                }
                for (int u=0;u<group;u++) outputs[t][r+u]=finish(lo[u],hi[u]);
            }
        }
    }
    if (r<end) project<width>(base,key,r,end,inputs,outputs,count,parts,steps);
}
} // namespace pups_simd
