/* SPDX-License-Identifier: GPL-3.0-only
 * Pack-of-Pups v2 routed FFN. Activation follows the existing SiLU
 * in kernels/qwen35/layer.cl with the original split gate/up layout.
 */
typedef unsigned int uint;
#define INDEX (__builtin_amdgcn_workgroup_id_x() * 256 + __builtin_amdgcn_workitem_id_x())

/* 16 groups × 256 lanes cover eight experts of width 512.
 * Both halves are contiguous within each expert's 1024-element row. */
kernel __attribute__((reqd_work_group_size(256,1,1)))
void loyal_silu_up(global const float *gate_up, global float *intermediate) {
    uint i = INDEX, j = (i / 512) * 1024 + (i % 512);
    float gate = gate_up[j];
    intermediate[i] = (gate / (1.0f + __builtin_exp2f(-gate * 0x1.715476p+0f))) * gate_up[j + 512];
}

/* 8 groups × 256 lanes. Each lane owns its column across all eight
 * slots, with no atomics. Weights arrive in dispatch order from routing. */
kernel __attribute__((reqd_work_group_size(256,1,1)))
void loyal_mix(global const float *down, global const float *routes, global float *output) {
    uint i = INDEX;
    float sum = 0.0f;
    _Pragma("unroll") for (uint slot = 0; slot < 8; ++slot)
        sum += down[slot * 2048 + i] * routes[slot];
    output[i] = sum;
}
