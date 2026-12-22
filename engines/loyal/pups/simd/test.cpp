// SPDX-License-Identifier: GPL-3.0-only
// Isolated test of Jaguar projections, never a console runner.
#include "project.h"
extern "C" {
#include "bank.h"
#include "cache.h"
#include "hash.h"
}
#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>

using Bytes=std::vector<uint8_t>;
using Row=std::vector<float>;
static uint8_t parts[5][512];
static float steps[4*81*4];
static uint32_t random_state=0x5ca1ab1e;
static unsigned random_u32() {
    random_state^=random_state<<13;
    random_state^=random_state>>17;
    random_state^=random_state<<5;
    return random_state;
}
static void check(bool ok,const char *label) {
    if (!ok) {
        fprintf(stderr,"%s\n",label);
        std::exit(1);
    }
}
static float dot(const float *a,const float *b,int n) {
    __m256 lo=_mm256_setzero_ps(),hi=lo;
    for (int j=0;j<n;j+=16) {
        lo=_mm256_add_ps(lo,_mm256_mul_ps(_mm256_loadu_ps(a+j),_mm256_loadu_ps(b+j)));
        hi=_mm256_add_ps(hi,_mm256_mul_ps(_mm256_loadu_ps(a+j+8),_mm256_loadu_ps(b+j+8)));
    }
    auto v=_mm256_add_ps(lo,hi);
    auto s=_mm_add_ps(_mm256_castps256_ps128(v),_mm256_extractf128_ps(v,1));
    s=_mm_add_ps(s,_mm_movehl_ps(s,s));
    return _mm_cvtss_f32(_mm_add_ss(s,_mm_shuffle_ps(s,s,0x55)));
}
template<int width>
static void baseline(const uint8_t *base,int key,int a,int b,
                     const float *const *inputs,float **outputs,int count) {
    constexpr bool down=width==512;
    constexpr int rows=down?2048:1024;
    const auto *trits=base+(down?567040:0);
    const auto *scales=(const uint16_t *)(base+(down?776960:419584));
    const auto *ratio=base+(down?785152:435968);
    unsigned phase=(key%64)*(rows*width)%5;
    alignas(64) float row[width];
    for (int r=a;r<b;r++) {
        for (int j=0;j<width;j+=256) {
            unsigned start=phase+r*width+j;
            __m128 d=_mm_set1_ps(_cvtsh_ss(scales[(r*width+j)/256]));
            for (unsigned k=0;k<256;k+=4) {
                unsigned pos=(start+k)/5, rem=(start+k)%5;
                const auto *t=parts[rem];
                unsigned pat=t[trits[pos]]+t[256+trits[pos+(rem>=2)]];
                unsigned code=(ratio[(r*width+j+k)/16]>>((k%16)/2))&3;
                _mm_store_ps(row+j+k,_mm_mul_ps(_mm_loadu_ps(steps+4*(code*81+pat)),d));
            }
        }
        for (int i=0;i<count;i++) outputs[i][r]=dot(row,inputs[i],width);
    }
}

struct Sample {
    int key;
    Bytes data;
    Sample(int id):key(id),data(LOYAL_SLOT_BYTES) {}
};

static double median(std::vector<double> a) {
    std::sort(a.begin(),a.end());
    return a[a.size()/2];
}

template<class Fn>
static double micros(Fn fn) {
    auto begin=std::chrono::steady_clock::now();
    fn();
    return std::chrono::duration<double,std::micro>(std::chrono::steady_clock::now()-begin).count();
}

template<int width>
static void experts(const std::vector<Sample> &samples,int n,int trials,bool real) {
    constexpr int rows=width==512?2048:1024;
    int count=samples.size();
    Row input((width+3)*n),ref(count*rows*n,0),test(count*rows*n,0);
    for (float &f:input) f=(int(random_u32()%1048576)-524288)/524288.f;
    input[0]=-0.f;
    input[1]=0.f;
    input[2]=std::ldexp(1.f,-120);
    const float *src[64];
    for (int t=0;t<n;t++) src[t]=input.data()+(width+3)*t;
    auto run=[&](bool candidate) {
        for (int s=0;s<count;s++) {
            float *dst[64];
            for (int t=0;t<n;t++) dst[t]=(candidate?test:ref).data()+(s*n+t)*rows;
            auto p=samples[s].data.data();
            int key=samples[s].key;
            for (int a=0;a<rows;a+=128) {
                if (candidate) pups_simd::project<width>(p,key,a,a+128,src,dst,n,parts,steps);
                else baseline<width>(p,key,a,a+128,src,dst,n);
            }
        }
    };
    run(false);
    run(true);
    check(!memcmp(ref.data(),test.data(),ref.size()*4),"expert output mismatch");
    std::vector<double> old,now;
    for (int i=0;i<trials;i++) {
        for (int j=0;j<2;j++) {
            bool candidate=(i+j)%2;
            auto elapsed=micros([&]{run(candidate);});
            (candidate?now:old).push_back(elapsed/count);
        }
        check(!memcmp(ref.data(),test.data(),ref.size()*4),"timed output mismatch");
    }
    if (trials) printf("{\"real\":%s,\"op\":\"expert\",\"width\":%d,\"rows\":%d,\"batch\":%d,"
                       "\"samples\":%d,\"trials\":%d,\"exact_outputs\":%zu,"
                       "\"baseline_us\":%.3f,\"simd_us\":%.3f,\"ratio\":%.3f}\n",
                       real?"true":"false",width,rows,n,count,trials,ref.size(),median(old),median(now),median(old)/median(now));
}

static void synthetic(std::vector<Sample> &samples) {
    for (float &f:steps) f=(int(random_u32()%5)-2)*0.43f;
    for (auto &sample:samples) {
        for (auto &x:sample.data) x=random_u32()%243;
        for (int p:{419584,776960}) {
            int n=p==419584?8192:4096;
            auto *s=(uint16_t*)(sample.data.data()+p);
            for (int j=0;j<n;j++) s[j]=random_u32()%0x4000;
        }
        for (int p:{435968,785152}) {
            int n=p==435968?131072:65536;
            for (int j=0;j<n;j++) sample.data[p+j]=random_u32()&255;
        }
    }
}

static void load(const std::string &path,std::vector<Sample> &samples) {
    auto *bank=loyal_bank_open(path.c_str());
    check(bank!=nullptr,"bank open");
    for (auto &sample:samples) check(!loyal_bank_read(bank,sample.key,sample.data.data()),"slot integrity");
    loyal_bank_close(bank);
    auto *f=fopen((path+"/steps.f32").c_str(),"rb");
    check(f && fread(steps,1,sizeof(steps),f)==sizeof(steps) && fgetc(f)==EOF && !fclose(f),"read step table");
    bnr_sha256 h;
    uint8_t digest[32];
    char sha[65];
    bnr_sha256_init(&h);
    bnr_sha256_update(&h,steps,sizeof(steps));
    bnr_sha256_final(&h,digest);
    bnr_sha256_hex(digest,sha);
    check(!strcmp(sha,"1d72f89d78fc7a0899c9bc90fbc276cd28bb0478f761641f866eea76db6e25a2"),"step digest");
}

#ifdef PUPS_TILE_TEST
#include "test_tile.inc"
#else
#include "test_dense.inc"
#include "test_rotate.inc"

int main(int argc,char **argv) {
    check_round();
    if (argc==3 && !strcmp(argv[1],"--dense")) { dense_bank(argv[2]); return 0; }
    check(argc<=2,"test-pups-simd [VERIFIED_BANK]");
    for (int j=0,pow=1;j<5;j++,pow*=3) for (int b=0;b<243;b++) {
        parts[j][b]=b/pow%81;
        parts[j][256+b]=b*(243/pow)%81;
    }
    std::vector<Sample> samples;
    for (int key:{0,1,2,3,4,63,64,127,128,191,192,255,256,5003,9984,10239})
        samples.emplace_back(key);
    bool real=argc==2;
    rotations(real?argv[1]:"");
    if (real) load(argv[1],samples);
    else synthetic(samples);
    for (int n:{1,2,3,4,5,8,16,64}) {
        int trials=real && n!=3 && n!=5 ? 7 : 0;
        experts<2048>(samples,n,trials,real);
        experts<512>(samples,n,trials,real);
    }
    return 0;
}
#endif
