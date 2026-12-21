// SPDX-License-Identifier: GPL-3.0-only
// Strix sampling experiment. Temperature 1, min-p 0, top-k 20 then top-p
// 0.95 on that set. Independent of execution order in the compute pool.
#pragma once
#include <random>

struct Nucleus {
    std::mt19937 rng;
    explicit Nucleus(uint32_t seed):rng(seed) {}

    static int choose(const float *scores,const int *ordered,double unit) {
        double mass[20],total=0;
        for (int i=0;i<20;i++) {
            double diff=double(scores[ordered[i]])-scores[ordered[0]];
            total+=std::exp(diff);
            mass[i]=total;
        }
        int last=0;
        while (last<19 && mass[last]<0.95*total) ++last;
        double point=unit*mass[last];
        for (int i=0;i<last;i++) if (point<mass[i]) return ordered[i];
        return ordered[last];
    }
    int next(const float *scores,const int *ordered) {
        return choose(scores,ordered,double(rng())/4294967296.);
    }
};
