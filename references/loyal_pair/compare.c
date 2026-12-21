// SPDX-License-Identifier: GPL-3.0-only
// Strix only. Decode authenticated arrays, never overwrite either checkpoint.
// All input lengths and dtypes checked at the Python boundary. Work units
// are complete 128-value rows (lookup/U8) or 512-value Hadamard blocks.
#include <math.h>
#include <stdint.h>
#include <string.h>
#include <stddef.h>

static float unpack(uint16_t bits) {
    uint32_t v=(uint32_t)bits<<16;
    float x;
    memcpy(&x,&v,4);
    return x;
}

static float bf(float x) {
    uint32_t v;
    memcpy(&v,&x,4);
    return unpack((v+32767+((v>>16)&1))>>16);
}

static int trit(const unsigned char *p,size_t i) {
    static const int div[5]={1,3,9,27,81};
    return ((int)p[i/5]/div[i%5])%3-1;
}

static void butterfly(float *v) {
    for (unsigned gap=1;gap<512;gap*=2)
        for (unsigned at=0;at<512;at+=gap*2)
            for (unsigned i=at;i<at+gap;i++) {
                float a=v[i],b=v[i+gap];
                v[i]=a+b;
                v[i+gap]=a-b;
            }
}

// Four 2-bit codes packed low to high. FP32 signed unitary synthesis
// followed by BF16 rounding. FWHT and dense GEMM can differ on ties.
static void expert(float *v,size_t at,unsigned width,const uint8_t *p,
                   const _Float16 *s,const uint8_t *ratio,const float *levels,
                   const float *signs) {
    for (int j=0;j<512;j+=4) {
        size_t k=at+j;
        int code=(ratio[k/16]>>(2*((k/4)%4)))&3;
        int used=0;
        for (int d=0;d<4;d++) {
            int t=trit(p,k+d);
            used+=t!=0;
            v[j+d]=t*signs[(k+d)%width];
        }
        float step=1.f+levels[code]/sqrtf(used?used:1);
        float scale=(float)s[k/256]*fmaxf(.125f,fminf(2.f,step));
        for (int d=0;d<4;d++) v[j+d]*=scale;
    }
    butterfly(v);
    for (int j=0;j<512;j++) v[j]=bf(v[j]*(float)(1./sqrt(512.)));
}

// kind 0=plain, 1=shared, 2=lookup, 3=expert. Per-block reductions in
// fixed row order then fixed tile order, independent of worker scheduling.
void distances(int kind,size_t count,unsigned width,const uint16_t *original,
               const uint8_t *packed,const _Float16 *scale,const uint8_t *ratio,
               const float *levels,const float *signs,double *out) {
    size_t block=kind==3?512:128;
    #pragma omp parallel for schedule(static)
    for (size_t tile=0;tile<(count+65535)/65536;tile++) {
        double *bucket=out+tile*16;
        size_t end=(tile+1)*65536<count?(tile+1)*65536:count;
        for (size_t k=tile*65536;k<end;k+=block) {
            float v[512];
            size_t n=end-k<block?end-k:block;
            if (kind==3) expert(v,k,width,packed,scale,ratio,levels,signs);
            else if (kind>0) {
                float f=fmaxf(scale[k/128],1.e-8f);
                for (size_t j=0;j<n;j++)
                    v[j]=bf(f*(kind==2?trit(packed,k+j):packed[k+j]-127));
            } else {
                for (size_t j=0;j<n;j++)
                    v[j]=unpack(((const uint16_t *)packed)[k+j]);
            }
            double xx=0,yy=0,xy=0,err=0,eq=0,flip=0,zero=0,xzero=0,abs=0;
            for (size_t j=0;j<n;j++) {
                double x=unpack(original[k+j]),y=v[j],d=x-y;
                xx+=x*x;
                yy+=y*y;
                xy+=x*y;
                err+=d*d;
                abs+=fabs(d);
                eq+=x==y;
                flip+=x*y<0;
                zero+=y==0;
                xzero+=x==0;
            }
            bucket[0]+=n;
            bucket[1]+=xx;
            bucket[2]+=yy;
            bucket[3]+=xy;
            bucket[4]+=err;
            bucket[5]+=abs;
            bucket[6]+=eq;
            bucket[7]+=flip;
            bucket[8]+=zero;
            bucket[9]+=xzero;
            if (kind==2) {
                double cos=xx*yy>0?xy/sqrt(xx*yy):0;
                bucket[10]+=1;
                bucket[11]+=cos;
                bucket[12]+=cos<.5;
                bucket[13]+=cos<.8;
                bucket[14]+=cos>=.9;
                bucket[15]+=xx*yy==0;
            }
        }
    }
}
