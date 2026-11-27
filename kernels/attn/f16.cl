/* SPDX-License-Identifier: GPL-3.0-or-later
 * FP16 KV attention, 256 dimensions, 4 or 6 queries per KV head.
 * One KV vector is loaded to LDS per position and reused by every query head.
 * The sixth-head schedule is explicit; it does not widen a four-wave mask.
 * This is an unfused correctness-first implementation; performance is unclaimed.
 */
typedef unsigned int uint;
typedef unsigned long ulong;
typedef _Float16 half_t;
#define LID __builtin_amdgcn_workitem_id_x()
#define GID __builtin_amdgcn_workgroup_id_x()
#define BARRIER() do { \
    __builtin_amdgcn_fence(__ATOMIC_RELEASE,"workgroup"); \
    __builtin_amdgcn_s_barrier(); \
    __builtin_amdgcn_fence(__ATOMIC_ACQUIRE,"workgroup"); \
} while(0)
static float exp_(float x){return __builtin_exp2f(x*1.44269504f);}

/* q [kv_heads*R][256], k/v [sequence][kv_heads][256]. part_length in [1,128].
 * grid = kv_heads*ceil(sequence/part_length). partial/stats are indexed by
 * [part][query_head][256 or 2]. All query heads are written, including 4 and 5.
 */
#define ATTN_PART(NAME,R) \
kernel __attribute__((reqd_work_group_size(256,1,1))) \
void NAME(global const float *q,global const half_t *k,global const half_t *v, \
          global float *partial,global float *stats,uint sequence,uint kv_heads,uint part_length) { \
    local float ks[256],vs[256],dot[R*64]; \
    uint lid=LID,lane=lid&63,wave=lid>>6; \
    uint kv=GID%kv_heads,part=GID/kv_heads,qheads=kv_heads*R; \
    uint h0=kv*R+wave,h1=kv*R+wave+4; \
    float q0[4],q1[4],o0[4]={0,0,0,0},o1[4]={0,0,0,0}; \
    _Pragma("unroll") for(uint j=0;j<4;++j) { \
        q0[j]=q[(ulong)h0*256+lane+64*j]; \
        q1[j]=(R==6&&wave<2)?q[(ulong)h1*256+lane+64*j]:0; \
    } \
    float m0=-__builtin_inff(),l0=0,m1=-__builtin_inff(),l1=0; \
    uint begin=part*part_length,end=begin+part_length; \
    if(end>sequence)end=sequence; \
    for(uint position=begin;position<end;++position) { \
        ulong address=((ulong)position*kv_heads+kv)*256+lid; \
        ks[lid]=(float)k[address];vs[lid]=(float)v[address];BARRIER(); \
        float d0=0,d1=0; \
        _Pragma("unroll") for(uint j=0;j<4;++j) { \
            d0+=q0[j]*ks[lane+64*j]; \
            if(R==6&&wave<2)d1+=q1[j]*ks[lane+64*j]; \
        } \
        dot[wave*64+lane]=d0; \
        if(R==6&&wave<2)dot[(wave+4)*64+lane]=d1; \
        BARRIER(); \
        for(uint step=32;step;step>>=1) { \
            if(lane<step) { \
                dot[wave*64+lane]+=dot[wave*64+lane+step]; \
                if(R==6&&wave<2)dot[(wave+4)*64+lane]+=dot[(wave+4)*64+lane+step]; \
            } \
            BARRIER(); \
        } \
        float score0=dot[wave*64]*0.0625f,newm0=__builtin_fmaxf(m0,score0); \
        float a0=exp_(m0-newm0),b0=exp_(score0-newm0); \
        l0=l0*a0+b0;m0=newm0; \
        float a1=0,b1=0; \
        if(R==6&&wave<2) { \
            float score1=dot[(wave+4)*64]*0.0625f,newm1=__builtin_fmaxf(m1,score1); \
            a1=exp_(m1-newm1);b1=exp_(score1-newm1);l1=l1*a1+b1;m1=newm1; \
        } \
        _Pragma("unroll") for(uint j=0;j<4;++j) { \
            o0[j]=o0[j]*a0+vs[lane+64*j]*b0; \
            if(R==6&&wave<2)o1[j]=o1[j]*a1+vs[lane+64*j]*b1; \
        } \
        BARRIER(); \
    } \
    _Pragma("unroll") for(uint j=0;j<4;++j) { \
        partial[((ulong)part*qheads+h0)*256+lane+64*j]=o0[j]; \
        if(R==6&&wave<2)partial[((ulong)part*qheads+h1)*256+lane+64*j]=o1[j]; \
    } \
    if(!lane) { \
        stats[((ulong)part*qheads+h0)*2]=m0;stats[((ulong)part*qheads+h0)*2+1]=l0; \
        if(R==6&&wave<2){stats[((ulong)part*qheads+h1)*2]=m1;stats[((ulong)part*qheads+h1)*2+1]=l1;} \
    } \
}
ATTN_PART(attn_part_f16_r4,4)
ATTN_PART(attn_part_f16_r6,6)

/* grid = query_heads. A separate merge keeps each partial dispatch bounded. */
kernel __attribute__((reqd_work_group_size(64,1,1)))
void attn_merge_f16(global const float *partial,global const float *stats,global float *out,uint query_heads,uint parts) {
    uint h=GID,lane=LID;
    float maximum=-__builtin_inff();
    for(uint p=0;p<parts;++p)maximum=__builtin_fmaxf(maximum,stats[((ulong)p*query_heads+h)*2]);
    float normalizer=0,acc[4]={0,0,0,0};
    for(uint p=0;p<parts;++p) {
        ulong state=((ulong)p*query_heads+h)*2;
        float weight=exp_(stats[state]-maximum);
        normalizer+=weight*stats[state+1];
        #pragma unroll
        for(uint j=0;j<4;++j)acc[j]+=weight*partial[((ulong)p*query_heads+h)*256+lane+64*j];
    }
    #pragma unroll
    for(uint j=0;j<4;++j)out[(ulong)h*256+lane+64*j]=acc[j]/normalizer;
}
