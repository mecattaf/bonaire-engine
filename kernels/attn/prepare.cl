/* SPDX-License-Identifier: GPL-3.0-or-later
 * Qwen35 text attention preparation. Pinned Prism43f31f4 qwen35.cpp:
 * per-head Q256|gate256, RMS over256, NeoX64, F16 KV cache.
 * tables[position][32][cos,sin] keep position construction explicit.
 */
typedef unsigned int uint;
typedef unsigned long ulong;
typedef _Float16 half_t;
#define LID __builtin_amdgcn_workitem_id_x()
#define GID __builtin_amdgcn_workgroup_id_x()
#define BARRIER() do { __builtin_amdgcn_fence(__ATOMIC_RELEASE,"workgroup"); \
 __builtin_amdgcn_s_barrier();__builtin_amdgcn_fence(__ATOMIC_ACQUIRE,"workgroup"); } while(0)

kernel __attribute__((reqd_work_group_size(256,1,1)))
void qk_rope_f16(global const float *qg,global const float *k,global const float *v,
 global const float *qnorm,global const float *knorm,global const float *tables,
 global float *qout,global half_t *kcache,global half_t *vcache,global float *gate,
 uint position,float eps) {
    local float sums[256],values[256];uint head=GID,i=LID;int isq=head<16;
    uint h=isq?head:head-16;
    float raw=isq?qg[h*512+i]:k[h*256+i];sums[i]=raw*raw;BARRIER();
    for(uint step=128;step;step>>=1){if(i<step)sums[i]+=sums[i+step];BARRIER();}
    float weight=isq?qnorm[i]:knorm[i];
    values[i]=raw*__builtin_amdgcn_rsqf(sums[0]/256+eps)*weight;BARRIER();
    float value=values[i];
    if(i<64){uint p=i&31;float co=tables[(ulong)position*64+p*2],si=tables[(ulong)position*64+p*2+1];
      value=i<32?values[p]*co-values[p+32]*si:values[p]*si+values[p+32]*co;}
    if(isq){qout[h*256+i]=value;gate[h*256+i]=qg[h*512+256+i];}
    else {ulong offset=((ulong)position*4+h)*256+i;kcache[offset]=(half_t)value;vcache[offset]=(half_t)v[h*256+i];}
}

kernel __attribute__((reqd_work_group_size(256,1,1)))
void sigmoid_gate_f32(global const float *attention,global const float *gate,global float *out,uint n) {
    uint i=GID*256+LID;if(i<n)out[i]=attention[i]/(1+__builtin_exp2f(-gate[i]*1.44269504f));
}
