/* SPDX-License-Identifier: GPL-3.0-only
 * F32 layer primitives. Reduction/SiLU/residual donor: Garlic e8263d9
 * shaders/common.h, re-expressed with explicit separate output buffers.
 */
typedef unsigned int uint;
#define LID __builtin_amdgcn_workitem_id_x()
#define GID __builtin_amdgcn_workgroup_id_x()
#define BARRIER() do { __builtin_amdgcn_fence(__ATOMIC_RELEASE,"workgroup"); \
  __builtin_amdgcn_s_barrier();__builtin_amdgcn_fence(__ATOMIC_ACQUIRE,"workgroup"); } while(0)

kernel __attribute__((reqd_work_group_size(256,1,1)))
void norm_f32(global const float *x,global const float *weight,global float *out,uint n,float eps) {
    local float sums[256];float sum=0;
    for(uint i=LID;i<n;i+=256){float v=x[i];sum+=v*v;}
    sums[LID]=sum;BARRIER();
    for(uint step=128;step;step>>=1){if(LID<step)sums[LID]+=sums[LID+step];BARRIER();}
    float norm=__builtin_amdgcn_rsqf(sums[0]/(float)n+eps);
    for(uint i=LID;i<n;i+=256)out[i]=x[i]*norm*weight[i];
}

/* One exact 128-element activation block per workgroup; no quantization. */
kernel __attribute__((reqd_work_group_size(64,1,1)))
void sum128_f32(global const float *x,global float *out) {
    local float sums[64];uint base=GID*128;
    sums[LID]=x[base+LID]+x[base+LID+64];BARRIER();
    for(uint step=32;step;step>>=1){if(LID<step)sums[LID]+=sums[LID+step];BARRIER();}
    if(!LID)out[GID]=sums[0];
}

kernel __attribute__((reqd_work_group_size(256,1,1)))
void silu_mul_f32(global const float *gate,global const float *up,global float *out,uint n) {
    uint i=GID*256+LID;
    if(i<n){float value=gate[i];out[i]=(value/(1+__builtin_exp2f(-value*1.44269504f)))*up[i];}
}

kernel __attribute__((reqd_work_group_size(256,1,1)))
void residual_f32(global float *x,global const float *delta,uint n) {
    uint i=GID*256+LID;if(i<n)x[i]+=delta[i];
}
