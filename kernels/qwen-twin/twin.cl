/* SPDX-License-Identifier: GPL-3.0-or-later
 * Reuse the original K-quant decoders. Prefix the included scalar exports
 * to avoid module collisions on the lab device. BF16 accumulation follows
 * kernels/loyal-graph/projection.cl. Split identical to the scalar kernels.
 * All matrices use one wave64 per row; width is a multiple of 256.
 */
#define q4k_mv qr_reference_q4k_mv
#define q6k_mv qr_reference_q6k_mv
#include "../kquant/direct.cl"
#undef q4k_mv
#undef q6k_mv
typedef float f2 __attribute__((ext_vector_type(2)));
typedef float f4 __attribute__((ext_vector_type(4)));
typedef unsigned short h4 __attribute__((ext_vector_type(4)));
#define WAVE kernel __attribute__((reqd_work_group_size(64,1,1)))
#define XOR32(x,bit) __builtin_astype(__builtin_amdgcn_ds_swizzle( \
    __builtin_astype((x), int), 31 | ((bit) << 10)), float)

/* K-quant reduces 32,16,8,4,2,1. Share a barrier across the two rows. */
static inline float sum32_desc(float x) {
    x += XOR32(x,16);
    x += XOR32(x,8);
    x += XOR32(x,4);
    x += XOR32(x,2);
    x += XOR32(x,1);
    return x;
}

/* With pinned Clang 21 fast math, scalar Q6 computes
 * fma((d*scale)*x, quant, acc). Materializing d*scale*quant before x
 * changes the result. Keep the two factors separate across both inputs. */
static inline f2 q6_factors(global const uchar *block, uint at) {
    uint g=at>>7, q=(at&127)>>5, lane=at&31;
    uint low=block[g*64+lane+((q&1)?32:0)];
    low=q<2 ? low&15 : low>>4;
    uint high=(block[128+g*32+lane]>>(2*q))&3;
    int quant=(int)(low|(high<<4))-32;
    int scale=((global const schar*)(block+192))[at>>4];
    float d=(float)(*(global const half_t*)(block+208));
    return (f2)(d*(float)scale, (float)quant);
}

static inline f2 q4_factors(global const uchar *block, uint at) {
    return (f2)(1.0f, q4k_at(block,at));
}

#define TWIN(NAME,BYTES,DECODE) \
WAVE void NAME(global const uchar *w, global const float *x0, global const float *x1, \
               global float *y0, global float *y1, uint width) { \
    uint blocks=width>>8; \
    global const uchar *row=w+GID*blocks*BYTES; \
    local f2 hi[32]; \
    float a=0, b=0; \
    for(uint i=0;i<blocks;++i) { \
        _Pragma("unroll") for(uint r=0;r<4;++r) { \
            uint j=LID+64*r; \
            f2 weight=DECODE(row+i*BYTES,j); \
            a=__builtin_fmaf(weight.x*x0[256*i+j],weight.y,a); \
            b=__builtin_fmaf(weight.x*x1[256*i+j],weight.y,b); \
        } \
    } \
    if(LID>=32) hi[LID-32]=(f2)(a,b); \
    BARRIER(); \
    if(LID<32) {a+=hi[LID].x; b+=hi[LID].y;} \
    a=sum32_desc(a); b=sum32_desc(b); \
    if(!LID) {y0[GID]=a; y1[GID]=b;} \
}
TWIN(qwen4_q4_pair,144,q4_factors)
TWIN(qwen4_q6_pair,210,q6_factors)

static inline float bf(uint bits) {
    return __builtin_astype(bits<<16, float);
}

static inline float sum64_asc(f4 v) {
    float x=(v.x+v.y)+(v.z+v.w);
    x += XOR32(x,1);
    x += XOR32(x,2);
    x += XOR32(x,4);
    x += XOR32(x,8);
    x += XOR32(x,16);
    return x + __builtin_astype(__builtin_amdgcn_readlane(__builtin_astype(x,int),32),float);
}

WAVE void qwen4_bf16_pair(global const h4 *w, global const f4 *x0, global const f4 *x1,
                          global float *y0, global float *y1, uint width) {
    uint n=width>>2;
    f4 a=(f4)(0.0f), b=(f4)(0.0f);
    _Pragma("unroll 2") for(uint j=LID;j<n;j+=64) {
        h4 u=w[GID*n+j];
        f4 row=(f4)(bf(u.x),bf(u.y),bf(u.z),bf(u.w));
        a+=row*x0[j];
        b+=row*x1[j];
    }
    float u=sum64_asc(a),v=sum64_asc(b);
    if(!LID) {y0[GID]=u; y1[GID]=v;}
}
