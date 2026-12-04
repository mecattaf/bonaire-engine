/* SPDX-License-Identifier: GPL-3.0-or-later
 * Bonsai2B Hadamard-v2 block512 transforms only.
 * Semantic donor: Prism llama.cpp 43f31f4 (MIT), llama-model.cpp's
 * normalized parity matrix and llama-graph.cpp's forward/inverse sign order.
 * Derived from the separately preserved Bonaire basics.cl work organization.
 * CPU fixture parity does not establish numerical execution of this bundle.
 */
typedef unsigned int uint;
typedef unsigned long ulong;
#define LID __builtin_amdgcn_workitem_id_x()
#define GID __builtin_amdgcn_workgroup_id_x()
#define BARRIER() do { \
    __builtin_amdgcn_fence(__ATOMIC_RELEASE,"workgroup"); \
    __builtin_amdgcn_s_barrier(); \
    __builtin_amdgcn_fence(__ATOMIC_ACQUIRE,"workgroup"); \
} while(0)

/* One group per 512-element block; the caller owns complete input/output ranges.
 * The exact published sign width is 2048 or 6144, repeated for each input row.
 * The hex literal is F32(1.0f/sqrtf(512.0f)), not a width-wide normalization.
 * Invalid widths return before input/sign reads and leave output untouched.
 */
#define FWHT512(NAME,INVERSE) \
kernel __attribute__((reqd_work_group_size(256,1,1))) \
void NAME(global const float *x,global const float *signs,global float *y,uint sign_width) { \
    if(sign_width!=2048u && sign_width!=6144u)return; \
    local float shared[512]; \
    float values[2];uint tid=LID;ulong base=(ulong)GID*512; \
    _Pragma("unroll") for(uint i=0;i<2;++i) { \
        uint at=tid+i*256;float value=x[base+at]; \
        if(!INVERSE)value*=signs[(base+at)%sign_width]; \
        shared[at]=value*0x1.6a09e6p-5f; \
    } \
    BARRIER(); \
    for(uint stride=1;stride<512;stride<<=1) { \
        _Pragma("unroll") for(uint i=0;i<2;++i) { \
            uint at=tid+i*256;float a=shared[at],b=shared[at^stride]; \
            values[i]=(at&stride)?b-a:a+b; \
        } \
        BARRIER(); \
        _Pragma("unroll") for(uint i=0;i<2;++i)shared[tid+i*256]=values[i]; \
        BARRIER(); \
    } \
    _Pragma("unroll") for(uint i=0;i<2;++i) { \
        uint at=tid+i*256;float value=shared[at]; \
        if(INVERSE)value*=signs[(base+at)%sign_width]; \
        y[base+at]=value; \
    } \
}
FWHT512(fwht_512,0)
FWHT512(ifwht_512,1)
