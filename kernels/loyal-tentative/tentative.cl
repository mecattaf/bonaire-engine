/* SPDX-License-Identifier: GPL-3.0-or-later
 * Pack of Pups v2 single-token decode, text only. Equations follow the
 * Apache-2.0 Transformers Qwen4 MoE implementation at 0012fdd57534.
 * BF16 parameters remain uint16 words. KV is FP16. All computation,
 * recurrent state and convolution history are FP32.
 */
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int uint;
typedef float f2 __attribute__((ext_vector_type(2)));
typedef float f4 __attribute__((ext_vector_type(4)));
typedef _Float16 h4 __attribute__((ext_vector_type(4)));
#define WAVE kernel __attribute__((reqd_work_group_size(64,1,1)))
#define BLOCK kernel __attribute__((reqd_work_group_size(256,1,1)))
#define LID __builtin_amdgcn_workitem_id_x()
#define GID __builtin_amdgcn_workgroup_id_x()
#define IDX (GID * 256 + LID)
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

static inline float bf(uint bits) {
    return __builtin_astype(bits << 16, float);
}

static inline float sigmoid(float x) {
    return 1.0f / (1.0f + __builtin_exp2f(-x * LOG2E));
}

/* Each dilation phase owns a three-row ring. slot identifies the oldest
 * row of that phase. One work item owns a complete channel across time. */
BLOCK void loyal_conv_probe(global float *x, global const u16 *w, global const float *ring,
                            global float *raw, uint slot) {
    uint i = IDX, phase = slot / 3 * 3;
    uint recent = phase + (slot + 2) % 3, middle = phase + (slot + 1) % 3;
    float cur = x[i];
    float z = cur * bf(w[4*i+3]) + ring[recent*8192+i] * bf(w[4*i+2]);
    z += ring[middle*8192+i] * bf(w[4*i+1]) + ring[slot*8192+i] * bf(w[4*i]);
    raw[i] = cur;
    x[i] = z * sigmoid(z);
}

/* One wave per value column. Physical state is [head,value,key]. */
WAVE void loyal_delta_probe(global const float *qkv, global const f2 *params,
                           global const f2 *state, global float *out,
                            global f2 *saved, global f2 *sp) {
    uint head = GID >> 7, pos = GID * 64 + LID;
    global const f2 *pairs = (global const f2 *)qkv;
    uint j = (head >> 1) * 64 + LID;
    f2 q = pairs[j], k = pairs[j+1024], p = params[head];
    f2 row = state[pos] * p.x;
    float memory = sum64(row.x * k.x + row.y * k.y);
    row += k * (p.y * (qkv[4096+GID] - memory));
    /* One lane writes each normalized input exactly once. Reuse the
     * existing delta_step for acceptance, including all FP32 rounding. */
    if (!(GID & 255)) {
        saved[j] = q;
        saved[j+1024] = k;
    }
    if (!LID) {
        ((global float *)saved)[4096+GID] = qkv[4096+GID];
        if (!(GID & 127)) sp[head] = p;
    }
    float y = sum64(row.x * q.x + row.y * q.y);
    if (LID == 0) out[GID] = y;
}

/* Copy only the accepted slot. The graph supplies its exact address. */
BLOCK void loyal_conv_commit(global const float *raw, global float *slot) {
    slot[IDX] = raw[IDX];
}
