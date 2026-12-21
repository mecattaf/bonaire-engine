/* SPDX-License-Identifier: GPL-3.0-only
 * Pack of Pups v2. Fold the standalone SiLU product into the first
 * butterfly of the signed 512-wide FWHT. Eight groups, one per expert.
 * The three buffers must be disjoint, and the input pairs 8-byte aligned.
 */
typedef unsigned int uint;
typedef float pair __attribute__((ext_vector_type(2)));
#define BARRIER() do { \
    __builtin_amdgcn_fence(__ATOMIC_RELEASE, "workgroup"); \
    __builtin_amdgcn_s_barrier(); \
    __builtin_amdgcn_fence(__ATOMIC_ACQUIRE, "workgroup"); \
} while (0)

static inline float product(float gate, float up) {
    return (gate / (1.0f + __builtin_exp2f(-gate * 0x1.715476p+0f))) * up;
}

kernel __attribute__((reqd_work_group_size(256,1,1)))
void loyal_silu_fwht(global const pair *gate_up, global const float *signs, global float *y) {
    local float bank[2][512];
    uint tid = __builtin_amdgcn_workitem_id_x();
    uint base = __builtin_amdgcn_workgroup_id_x() * 512;
    pair gate = gate_up[base + tid], up = gate_up[base + tid + 256];
    float a = product(gate.x, up.x), b = product(gate.y, up.y);
    bank[0][2 * tid] = a + b;
    bank[0][2 * tid + 1] = a - b;
    _Pragma("unroll") for (uint i = 1; i < 8; ++i) {
        BARRIER();
        uint stride = 1u << i, j = tid + (tid & ~(stride - 1));
        a = bank[(i-1)&1][j];
        b = bank[(i-1)&1][j + stride];
        bank[i&1][j] = a + b;
        bank[i&1][j + stride] = a - b;
    }
    BARRIER();
    a = bank[1][tid];
    b = bank[1][tid + 256];
    y[base + tid] = (a + b) * 0x1.6a09e6p-5f * signs[tid];
    y[base + tid + 256] = (a - b) * 0x1.6a09e6p-5f * signs[tid + 256];
}
