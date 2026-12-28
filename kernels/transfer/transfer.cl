/* SPDX-License-Identifier: GPL-3.0-or-later
 * Offline experiments only. Requires 64 lanes. Uses Bonaire state.cl FP32
 * update order, with two known prompt rows as in Garlic's delta_rows.
 * Q5_0 layout follows ggml-quants.c. Input is a gathered contiguous slab.
 */
typedef unsigned char u8;
typedef unsigned int uint;
typedef float f2 __attribute__((ext_vector_type(2)));
#define WAVE kernel __attribute__((reqd_work_group_size(64,1,1)))
#define LID __builtin_amdgcn_workitem_id_x()
#define GID __builtin_amdgcn_workgroup_id_x()
#define SWAP(x,bit) __builtin_astype(__builtin_amdgcn_ds_swizzle( \
    __builtin_astype((x), int), 31 | ((bit) << 10)), float)
static inline float sum64(float x) {
    x += SWAP(x, 1);
    x += SWAP(x, 2);
    x += SWAP(x, 4);
    x += SWAP(x, 8);
    x += SWAP(x, 16);
    int bits = __builtin_astype(x, int);
    return __builtin_astype(__builtin_amdgcn_readlane(bits, 0), float) +
           __builtin_astype(__builtin_amdgcn_readlane(bits, 32), float);
}

/* 4096 groups. Each lane owns two adjacent FP32 entries in one column.
 * Q,K have already been normalized. No tentative or rejected row is valid here. */
static inline f2 advance_delta(global const float *qkv, global const f2 *params,
                               f2 row, global float *out) {
    uint head = GID >> 7;
    uint j = (head >> 1) * 64 + LID;
    global const f2 *pairs = (global const f2 *)qkv;
    f2 q = pairs[j], k = pairs[j+1024], p = params[head];
    row *= p.x;
    float memory = sum64(row.x * k.x + row.y * k.y);
    row += k * (p.y * (qkv[4096+GID] - memory));
    float y = sum64(row.x * q.x + row.y * q.y);
    if (!LID) out[GID] = y;
    return row;
}
WAVE void loyal_delta_pair(global const float *qkv0, global const f2 *params0,
                           global const float *qkv1, global const f2 *params1,
                           global f2 *state, global float *out0, global float *out1) {
    uint pos = GID * 64 + LID;
    f2 row = advance_delta(qkv0, params0, state[pos], out0);
    state[pos] = advance_delta(qkv1, params1, row, out1);
}

/* One wave per 128-value row. Four 22-byte blocks, no aligned u32 load
 * at offset two. Integer high bits cover the two halves independently. */
WAVE void qwen4_ple_q5(global const u8 *slab, global float *out) {
    uint lane = LID & 15, block = GID * 4 + (LID >> 4);
    global const u8 *p = slab + block * 22;
    float scale = (float)(*(global const _Float16 *)p);
    uint packed = p[6 + lane], shift = lane & 7;
    uint h0 = (p[2 + (lane>>3)] >> shift) & 1;
    uint h1 = (p[4 + (lane>>3)] >> shift) & 1;
    uint base = block * 32 + lane;
    out[base] = scale * (float)((int)((packed & 15) | h0 * 16) - 16);
    out[base+16] = scale * (float)((int)((packed >> 4) | h1 * 16) - 16);
}

/* Qwen4 GGUF converter has already folded the RMS gamma. No +1.
 * 4 groups, one per residual stream. */
WAVE void qwen4_hc_norm(global const float *x, global const float *gamma, global float *out) {
    uint start = GID*2048 + LID;
    float ss = 0.0f;
    _Pragma("unroll 4") for (uint j = start; j < start + 2048; j += 64)
        ss += x[j]*x[j];
    float scale = 1.0f/__builtin_sqrtf(sum64(ss)/2048 + 1e-6f);
    _Pragma("unroll 4") for (uint j = start; j < start + 2048; j += 64)
        out[j] = x[j]*gamma[j]*scale;
}
