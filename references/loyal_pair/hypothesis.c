// SPDX-License-Identifier: GPL-3.0-only
// Test a fixed hypothesis against every published row. The only output is
// per-thread statistics reduced into exact integer counters. No weight output.
#include <stddef.h>
#include <stdint.h>
#include <math.h>
#include <string.h>

static float value(uint16_t bits) {
    uint32_t v = (uint32_t)bits << 16;
    float x;
    memcpy(&x,&v,sizeof(x));
    return x;
}

void diagnose(size_t rows, const uint16_t *src, const unsigned char *codes,
              const _Float16 *scale, uint64_t *totals) {
    uint64_t stats[16]={0};
    #pragma omp parallel for schedule(static) reduction(+:stats[:16])
    for (size_t r=0;r<rows;++r) {
        float a[128], sum=0;
        size_t start=r*128;
        for (int j=0;j<128;++j) {
            a[j]=fabsf(value(src[start+j]));
            sum+=a[j];
        }
        float stored=scale[r], step=1.5f*(sum/128);
        uint64_t bad=0, full=0, ties=0, kept=0, inferred=0;
        if (!(stored>0 && isfinite(stored) && isfinite(sum) && sum>0)) {
            ++stats[15];
            continue;
        }
        for (int iter=0;iter<=5;iter++) {
            stats[iter]+=((float)(_Float16)step==stored);
            if (iter==4) {
                for (int j=0;j<128;++j) {
                    static const int div[5]={1,3,9,27,81};
                    size_t k=start+j;
                    int observed=(codes[k/5]/div[k%5])%3-1;
                    int sign=(src[k]&32768)?-1:1;
                    bad+=observed!=sign*(a[j]>stored*.5f);
                    inferred+=observed!=sign*(a[j]>(float)(_Float16)step*.5f);
                    full+=observed!=sign*(a[j]>step*.5f);
                    ties+=a[j]==stored*.5f;
                    kept+=observed!=0;
                }
                stats[6]+=bad;
                stats[7]+=full;
                stats[8]+=ties;
                stats[9]+=kept;
                stats[10]+=bad==0;
                stats[11]+=full==0;
                stats[12]+=inferred==0 && (float)(_Float16)step==stored;
                stats[13]+=full==0 && (float)(_Float16)step==stored;
                stats[14]+=1;
            }
            if (iter==5) break;
            float next=0;
            int n=0;
            for (int j=0;j<128;++j) {
                int take=a[j]>step*.5f;
                next+=take?a[j]:0;
                n+=take;
            }
            if (!n) {
                ++stats[15];
                break;
            }
            step=next/n;
        }
    }
    memcpy(totals,stats,sizeof(stats));
}
