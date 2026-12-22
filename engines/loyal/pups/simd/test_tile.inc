// SPDX-License-Identifier: GPL-3.0-only
#include "tile.h"

template<int width>
static void tiles(const std::vector<Sample> &samples,int n,int trials,bool irregular) {
    constexpr int rows=width==512?2048:1024;
    int count=int(samples.size());
    // Native gate/up inputs have stride 2048. Down inputs share a
    // 1024-float middle buffer. Also test off-alignment and partial tiles.
    int stride=irregular ? width+3 : (width==512?1024:2048);
    int size=rows*n*count;
    Row input(n*stride),ref(size),test(size);
    for (float &f:input) f=(int(random_u32()%1048576)-524288)/524288.f;
    input[0]=-0.f;
    input[1]=0.f;
    input[2]=std::ldexp(1.f,-120);
    const float *src[64];
    for (int t=0;t<n;t++) src[t]=input.data()+t*stride;
    auto run=[&](int arm) {
        for (int s=0;s<count;s++) {
            float *dst[64];
            for (int t=0;t<n;t++) dst[t]=(arm?test:ref).data()+(s*n+t)*rows;
            auto p=samples[s].data.data();
            int key=samples[s].key;
            for (int a=irregular?3:0;a<(irregular?rows-2:rows);a+=irregular?127:128) {
                int b=std::min(irregular?rows-2:rows,a+(irregular?127:128));
                switch (arm) {
                    case 0: baseline<width>(p,key,a,b,src,dst,n); break;
                    case 1: pups_simd::project<width>(p,key,a,b,src,dst,n,parts,steps); break;
                    case 2: pups_simd::pair_project<width,2>(p,key,a,b,src,dst,n,parts,steps); break;
                    case 3: pups_simd::pair_project<width,3>(p,key,a,b,src,dst,n,parts,steps); break;
                    case 4: pups_simd::pair_project<width,4>(p,key,a,b,src,dst,n,parts,steps); break;
                }
            }
        }
    };
    run(0);
    auto check_run=[&](int arm) {
        // Poison only the output lanes that must be written.
        std::fill(test.begin(),test.end(),0.f);
        for (int i=0;i<n*count;i++)
            std::fill(test.data()+i*rows+(irregular?3:0),test.data()+(i+1)*rows-(irregular?2:0),NAN);
        auto elapsed=micros([&]{run(arm);});
        check(!memcmp(ref.data(),test.data(),ref.size()*4),"tiled projection mismatch");
        return elapsed/count;
    };
    for (int i=1;i<=4;i++) check_run(i);
    std::vector<double> times[4];
    for (int i=0;i<trials;i++) {
        for (int j=0;j<4;j++) {
            int k=(i+(i<4?j:3-j))%4;
            times[k].push_back(check_run(k+1));
        }
    }
    if (trials) {
        printf("{\"width\":%d,\"batch\":%d,\"samples\":%d,\"trials\":%d,\"outputs\":%d,\"us\":[",
               width,n,count,trials,size);
        for (int i=0;i<4;i++) {
            printf("%s[",i?",":"");
            for (int j=0;j<trials;j++) printf("%s%.3f",j?",":"",times[i][j]);
            printf("]");
        }
        printf("],\"ratio\":[");
        for (int i=1;i<=3;i++) printf("%s%.4f",i>1?",":"",median(times[0])/median(times[i]));
        puts("]}");
        fflush(stdout);
    }
}

int main(int argc,char **argv) {
    check(argc<=2 && _MM_GET_ROUNDING_MODE()==_MM_ROUND_NEAREST,"tile invocation");
    for (int j=0,pow=1;j<5;j++,pow*=3) for (int b=0;b<243;b++) {
        parts[j][b]=b/pow%81;
        parts[j][256+b]=b*(243/pow)%81;
    }
    std::vector<Sample> samples;
    for (int k:{0,1,2,3,4,63,64,127,128,191,192,255,256,5003,9984,10239})
        samples.emplace_back(k);
    bool real=argc==2;
    if (real) load(argv[1],samples);
    else synthetic(samples);
    for (int n:{1,2,3,4,5,8,16,32,63,64}) {
        int trials=real && n!=1 && n!=5 && n!=63 ? 8 : 0;
        bool irregular=!trials;
        tiles<2048>(samples,n,trials,irregular);
        tiles<512>(samples,n,trials,irregular);
    }
    return 0;
}
