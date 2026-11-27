/* SPDX-License-Identifier: GPL-3.0-or-later
 * Q4_K/Q6_K packed GEMV with FP32 activations, including 32/48-row gates.
 * Codec semantic donor: Prism llama.cpp 43f31f4 ggml-quants.c (MIT).
 * Correctness-first row-major path; no matrix dequantization or requantization.
 */
typedef unsigned int uint;
typedef unsigned long ulong;
typedef unsigned char uchar;
typedef signed char schar;
typedef _Float16 half_t;
#define LID __builtin_amdgcn_workitem_id_x()
#define GID __builtin_amdgcn_workgroup_id_x()
#define BARRIER() do { __builtin_amdgcn_fence(__ATOMIC_RELEASE,"workgroup"); \
    __builtin_amdgcn_s_barrier();__builtin_amdgcn_fence(__ATOMIC_ACQUIRE,"workgroup"); } while(0)

static float q4k_at(global const uchar *block,uint at) {
    uint group=at>>5;
    global const uchar *sc=block+4;
    uint scale,minimum;
    if(group<4){scale=sc[group]&63;minimum=sc[group+4]&63;}
    else{scale=(sc[group+4]&15)|((sc[group-4]>>6)<<4);minimum=(sc[group+4]>>4)|((sc[group]>>6)<<4);}
    uint byte=block[16+(at>>6)*32+(at&31)];
    uint quant=(at&32)?byte>>4:byte&15;
    float d=(float)((global const half_t*)block)[0];
    float m=(float)((global const half_t*)block)[1];
    return d*(float)scale*(float)quant-m*(float)minimum;
}

static float q6k_at(global const uchar *block,uint at) {
    uint group=at>>7,quarter=(at&127)>>5,lane=at&31;
    uint low=block[group*64+lane+((quarter&1)?32:0)];
    low=quarter<2?low&15:low>>4;
    uint high=(block[128+group*32+lane]>>(2*quarter))&3;
    int quant=(int)(low|(high<<4))-32;
    int scale=((global const schar*)(block+192))[at>>4];
    float d=(float)(*(global const half_t*)(block+208));
    return d*(float)scale*(float)quant;
}

#define GEMV(NAME,BYTES,DECODE) \
kernel __attribute__((reqd_work_group_size(64,1,1))) \
void NAME(global const uchar *w,global const float *x,global float *y,uint rows,uint columns) { \
    uint row=GID,tid=LID; \
    if(row>=rows)return; \
    local float sums[64];float sum=0;uint nb=columns/256; \
    for(uint b=0;b<nb;++b) { \
        global const uchar *block=w+((ulong)row*nb+b)*BYTES; \
        _Pragma("unroll") for(uint j=0;j<4;++j){uint at=tid+64*j;sum+=DECODE(block,at)*x[b*256+at];} \
    } \
    sums[tid]=sum;BARRIER(); \
    for(uint step=32;step;step>>=1){if(tid<step)sums[tid]+=sums[tid+step];BARRIER();} \
    if(!tid)y[row]=sums[0]; \
}
GEMV(q4k_mv,144,q4k_at)
GEMV(q6k_mv,210,q6k_at)
