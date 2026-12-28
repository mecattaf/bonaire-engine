/* SPDX-License-Identifier: GPL-3.0-or-later
 * Eight already-selected experts. The host validates offsets and capacities.
 * Import the two scalar references and decode functions from the same commit.
 */
#include "../kquant/direct.cl"
#define WAVE kernel __attribute__((reqd_work_group_size(64,1,1)))
#define XOR32(x,bit) __builtin_astype(__builtin_amdgcn_ds_swizzle( \
    __builtin_astype((x), int), 31 | ((bit) << 10)), float)

/* Match the original 32,16,8,4,2,1 reduction order. Only the first
 * reduction crosses a half-wave. No wave of a different width is allowed. */
static inline float reduce64(float x, local float *hi) {
    if (LID >= 32) hi[LID-32] = x;
    BARRIER();
    if (LID < 32) x += hi[LID];
    x += XOR32(x,16);
    x += XOR32(x,8);
    x += XOR32(x,4);
    x += XOR32(x,2);
    x += XOR32(x,1);
    return x;
}

/* Gate and up share the input. Each record starts with 1024 Q4_K rows.
 * 8192 groups, one wave per row. */
WAVE void qwen4_gate_up8(global const uchar *bank, global const uint *offsets,
                          global const float *x, global float *out) {
    uint slot = GID / 1024, row = GID % 1024;
    global const uchar *w = bank + offsets[slot] + row*8*144;
    local float hi[32];
    float sum = 0;
    for (uint b=0;b<8;++b) {
        _Pragma("unroll") for(uint j=0;j<4;++j) {
            uint at=LID+64*j;
            sum += q4k_at(w+b*144,at)*x[b*256+at];
        }
    }
    float total=reduce64(sum,hi);
    if (!LID) out[GID]=total;
}

/* Each expert uses its own 512 activations. 16384 groups per layer. */
#define DOWN(NAME,BYTES,DECODE) \
WAVE void NAME(global const uchar *bank, global const uint *offsets, \
               global const float *x, global float *out) { \
    uint slot=GID/2048, row=GID%2048; \
    global const uchar *w=bank+offsets[slot]+1179648+row*2*BYTES; \
    local float hi[32];float sum=0; \
    for(uint b=0;b<2;++b) { \
        _Pragma("unroll") for(uint j=0;j<4;++j) { \
            uint at=LID+64*j; \
            sum+=DECODE(w+b*BYTES,at)*x[slot*512+b*256+at]; \
        } \
    } \
    float total=reduce64(sum,hi); \
    if(!LID) out[GID]=total; \
}
DOWN(qwen4_down4_8,144,q4k_at)
DOWN(qwen4_down6_8,210,q6k_at)
