/* SPDX-License-Identifier: GPL-3.0-only
 * Diagnostic-only kernels. They are separate from the unchanged control.
 * SHA256 identifies source/code; capacity's GPU-read checksum is explicitly
 * mix-sum32-xor32-v1, not a cryptographic weight identity claim.
 */
typedef unsigned int uint;
typedef unsigned long ulong;
#define LID __builtin_amdgcn_workitem_id_x()
#define GROUP __builtin_amdgcn_workgroup_id_x()
#define BARRIER() do { \
    __builtin_amdgcn_fence(__ATOMIC_RELEASE,"workgroup"); \
    __builtin_amdgcn_s_barrier(); \
    __builtin_amdgcn_fence(__ATOMIC_ACQUIRE,"workgroup"); \
} while(0)

kernel __attribute__((reqd_work_group_size(256,1,1)))
void xor_u32(global uint *data,uint n,uint salt) {
    uint i=GROUP*256+LID;
    if(i<n) data[i]^=salt+i*0x9e3779b9u;
}

/* Run with exactly 64 groups. Every source dword contributes to both sums.
 * Each group's two output dwords are combined independently by the host. */
kernel __attribute__((reqd_work_group_size(256,1,1)))
void checksum_u32(global const uint *data,global uint *out,uint n) {
    local uint sums[256],xors[256];
    uint sum=0,x=0;
    for(uint i=GROUP*256+LID;i<n;i+=64*256) {
        uint v=data[i]^(i*0x85ebca6bu);
        v^=v>>16;v*=0x7feb352du;v^=v>>15;v*=0x846ca68bu;v^=v>>16;
        uint shift=i&31;
        sum+=v;x^=(v<<shift)|(v>>((32-shift)&31));
    }
    sums[LID]=sum;xors[LID]=x;BARRIER();
    for(uint step=128;step;step>>=1) {
        if(LID<step){sums[LID]+=sums[LID+step];xors[LID]^=xors[LID+step];}
        BARRIER();
    }
    if(!LID){out[GROUP*2]=sums[0];out[GROUP*2+1]=xors[0];}
}

/* A wave of dependent VALU additions, 64 adds per loop. The unrolled inline
 * ISA prevents fast-math from replacing the dependency chain with a multiply.
 * On Bonaire each dependent wave64 v_add_f32 has four core-cycle latency.
 * The caller must cross-check the compiled loop and EOP/monotonic calibration;
 * the driver-reported counter rate is not an achieved-clock measurement. */
#ifndef BONAIRE_LAB_NO_CLOCK
kernel __attribute__((reqd_work_group_size(64,1,1)))
void clock_chain(global ulong *out,uint loops) {
    float value=0;
    ulong start=__builtin_amdgcn_s_memtime();
    #pragma clang loop unroll(disable)
    for(uint i=0;i<loops;++i) {
        #pragma unroll
        for(uint j=0;j<64;++j)
            __asm__ volatile("v_add_f32 %0, %0, 1.0" : "+v"(value));
    }
    __asm__ volatile("" : : "v"(value) : "memory");
    ulong stop=__builtin_amdgcn_s_memtime();
    if(!LID){out[0]=start;out[1]=stop;out[2]=(ulong)value;}
}
#endif
