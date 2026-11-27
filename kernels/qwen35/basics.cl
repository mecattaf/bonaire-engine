/* SPDX-License-Identifier: GPL-3.0-or-later
 * Same-source Bonaire/Strix primitives for published-precision qwen35 packages.
 * FWHT order follows Prism llama.cpp 43f31f4 fwht.comp (MIT semantic donor).
 * Required scalar bounds are declared by the package, not guessed by a graph.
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

/* Each workgroup transforms one complete block. sign_width must be a positive
 * multiple of N. Signs are exactly +/-1. Out-of-place x/y avoids alias traps. */
#define FWHT(NAME,N,SCALE,INVERSE) \
kernel __attribute__((reqd_work_group_size(256,1,1))) \
void NAME(global const float *x,global const float *signs,global float *y,uint sign_width) { \
    local float shared[N]; \
    float values[N/256]; \
    uint tid=LID;ulong base=(ulong)GID*N; \
    _Pragma("unroll") for(uint i=0;i<N/256;++i) { \
        uint at=tid+i*256;float value=x[base+at]; \
        if(!INVERSE)value=value*signs[(base+at)%sign_width]; \
        shared[at]=value*SCALE; \
    } \
    BARRIER(); \
    for(uint h=1;h<N;h<<=1) { \
        _Pragma("unroll") for(uint i=0;i<N/256;++i) { \
            uint at=tid+i*256;float a=shared[at],b=shared[at^h]; \
            values[i]=(at&h)?b-a:a+b; \
        } \
        BARRIER(); \
        _Pragma("unroll") for(uint i=0;i<N/256;++i)shared[tid+i*256]=values[i]; \
        BARRIER(); \
    } \
    _Pragma("unroll") for(uint i=0;i<N/256;++i) { \
        uint at=tid+i*256;float value=shared[at]; \
        if(INVERSE)value=value*signs[(base+at)%sign_width]; \
        y[base+at]=value; \
    } \
}
FWHT(fwht_1024,1024,0.03125f,0)
FWHT(fwht_4096,4096,0.015625f,0)
FWHT(ifwht_1024,1024,0.03125f,1)
FWHT(ifwht_4096,4096,0.015625f,1)

/* One workgroup per output row, including the 32/48-row alpha/beta gates.
 * w is row-major F32 and x is the original unsigned, unrotated norm output. */
kernel __attribute__((reqd_work_group_size(64,1,1)))
void f32_gate(global const float *w,global const float *x,global float *y,uint rows,uint columns) {
    uint row=GID,tid=LID;
    if(row>=rows)return;
    local float sums[64];
    float sum=0;
    for(uint col=tid;col<columns;col+=64)sum+=w[(ulong)row*columns+col]*x[col];
    sums[tid]=sum;BARRIER();
    for(uint step=32;step;step>>=1){if(tid<step)sums[tid]+=sums[tid+step];BARRIER();}
    if(!tid)y[row]=sums[0];
}
