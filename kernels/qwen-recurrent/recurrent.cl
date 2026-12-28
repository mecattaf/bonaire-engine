/* SPDX-License-Identifier: GPL-3.0-or-later
 * One recurrent Qwen4Exp microstep. Wave64 state update adapted from
 * Bonaire c6ed0d4f kernels/loyal-graph-state/state.cl and Garlic's
 * consecutive-row idea (6b7dee70). Layout semantics follow upstream
 * llama.cpp e07f2c6c qwen4exp.cpp and ggml-cpu/ops.cpp (MIT).
 * Inputs use the published GGUF order. Native state is [V head,V,K].
 * Rejected or unverified proposals must never mutate committed state.
 */
typedef unsigned int uint;
typedef float f2 __attribute__((ext_vector_type(2)));
typedef float f4 __attribute__((ext_vector_type(4)));
#define WAVE kernel __attribute__((reqd_work_group_size(64,1,1)))
#define LID __builtin_amdgcn_workitem_id_x()
#define GID __builtin_amdgcn_workgroup_id_x()
#define SWAP(x,bit) __builtin_astype(__builtin_amdgcn_ds_swizzle( \
    __builtin_astype((x), int), 31 | ((bit) << 10)), float)
#define LOG2E 0x1.715476p+0f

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

static inline float sigmoid(float x) {
    return 1.0f / (1.0f + __builtin_exp2f(-x * LOG2E));
}

static inline float conv(global const float *x, global const f4 *weights,
                         global float *ring, uint slot, uint i) {
    float cur = x[i];
    f4 w = weights[i];
    uint mid = (slot + 1) % 3, recent = (slot + 2) % 3;
    float z = ring[8192*slot+i] * w.x + ring[8192*mid+i] * w.y;
    z += ring[8192*recent+i] * w.z + cur * w.w;
    ring[8192*slot+i] = cur;
    return z * sigmoid(z);
}

/* 64 waves, one per 128-element Q/K/V head. SSM_A is already -exp(A_log).
 * The output aliases QKV but leaves the trailing 4096 Z values untouched. */
WAVE void qwen4_prepare(global float *x, global const f4 *weights,
                        global float *ring, uint slot, global const float *ba,
                        global const float *bias, global const float *a,
                        global f2 *params) {
    uint i = GID*128 + 2*LID;
    float p = conv(x, weights, ring, slot, i);
    float q = conv(x, weights, ring, slot, i+1);
    if (GID < 32) {
        float inv = 1.0f / __builtin_sqrtf(sum64(p*p + q*q) + 1e-6f);
        p *= inv;
        q *= inv;
        if (LID == 0) {
            float alpha = ba[32+GID] + bias[GID];
            float sp = __builtin_fmaxf(alpha, 0.0f) +
                       __builtin_log2f(1 + __builtin_exp2f(-__builtin_fabsf(alpha)*LOG2E)) / LOG2E;
            params[GID] = (f2)(__builtin_exp2f(a[GID] * sp * LOG2E), sigmoid(ba[GID]));
        }
    }
    x[i] = p;
    x[i+1] = q;
}

/* 4096 waves, one per output element. GGUF uses tiled V heads.
 * The column used for a V head h is h % 16, unlike Pups' h / 2. */
static inline f2 advance(global const float *x, global const f2 *params,
                         f2 row, global float *out) {
    uint h = GID >> 7;
    uint j = (h & 15) * 64 + LID;
    global const f2 *pairs = (global const f2 *)x;
    f2 q = pairs[j], k = pairs[j+1024], p = params[h];
    row *= p.x;
    float cached = sum64(row.x*k.x + row.y*k.y);
    row += k * (p.y * (x[4096+GID] - cached));
    float result = sum64(row.x*q.x + row.y*q.y);
    if (LID == 0) out[GID] = result * 0x1.6a09e6p-4f;
    return row;
}

WAVE void qwen4_step(global const float *x, global const f2 *params,
                     global f2 *state, global float *out) {
    uint i = GID*64 + LID;
    state[i] = advance(x, params, state[i], out);
}

/* Two known prompt positions in causal order. Both histories have already
 * been advanced sequentially. The middle state stays in registers. */
WAVE void qwen4_pair(global const float *x0, global const f2 *params0,
                     global const float *x1, global const f2 *params1,
                     global f2 *state, global float *out0, global float *out1) {
    uint i = GID*64 + LID;
    f2 row = advance(x0, params0, state[i], out0);
    state[i] = advance(x1, params1, row, out1);
}

/* 32 waves. Folded FP32 RMS weights, sigmoid on Z. */
WAVE void qwen4_gate(global float *y, global const float *z, global const float *norm) {
    uint j = GID * 128 + LID;
    float a = y[j], b = y[j+64];
    float scale = 1.0f / __builtin_sqrtf(sum64(a*a + b*b) / 128 + 1e-6f);
    y[j] = a * norm[LID] * scale * sigmoid(z[j]);
    y[j+64] = b * norm[LID+64] * scale * sigmoid(z[j+64]);
}

/* Target token zero commits unconditionally. Token one is tentative.
 * Store only K[16,128], the per-column innovation[32,128] and decay[32].
 * The state after token zero remains live if the prediction is rejected.
 * Journal layout and update order have a one-to-one relationship with
 * advance(). No history, KV or reader lifetime is handled by this kernel.
 */
WAVE void qwen4_verify(global const float *x0, global const f2 *params0,
                       global const float *x1, global const f2 *params1,
                       global f2 *state, global float *out0, global float *out1,
                       global float *journal) {
    uint i = GID*64 + LID;
    f2 row = advance(x0, params0, state[i], out0);
    state[i] = row;
    uint h = GID >> 7;
    uint j = (h & 15) * 64 + LID;
    global const f2 *pairs = (global const f2 *)x1;
    f2 q = pairs[j], k = pairs[j+1024], p = params1[h];
    row *= p.x;
    float cached = sum64(row.x*k.x + row.y*k.y);
    float delta = p.y * (x1[4096+GID] - cached);
    row += k * delta;
    float result = sum64(row.x*q.x + row.y*q.y);
    if ((GID & 127) == 0 && h < 16) ((global f2 *)journal)[j] = k;
    if (LID == 0) {
        journal[2048+GID] = delta;
        if ((GID & 127) == 0) journal[6144+h] = p.x;
        out1[GID] = result * 0x1.6a09e6p-4f;
    }
}

WAVE void qwen4_accept(global f2 *state, global const float *journal) {
    uint h = GID >> 7;
    uint j = (h & 15) * 64 + LID;
    uint i = GID*64 + LID;
    f2 k = ((global const f2 *)journal)[j];
    f2 row = state[i] * journal[6144+h];
    state[i] = row + k * journal[2048+GID];
}
