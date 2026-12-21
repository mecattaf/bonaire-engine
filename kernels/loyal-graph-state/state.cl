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

static inline float inv_norm(float x) {
    return 1.0f / __builtin_sqrtf(x + 1e-6f);
}

static inline float sum4(f4 x) {
    return (x.x + x.y) + (x.z + x.w);
}

/* Four independent residual streams. The final mixer omits injection. */
WAVE void loyal_hc_norm(global const float *x, global const u16 *w, global float *h) {
    uint start = GID * 2048 + LID;
    float ss = 0.0f;
    _Pragma("unroll 4") for (uint j = start; j < start + 2048; j += 64)
        ss += x[j] * x[j];
    float scale = inv_norm(sum64(ss) / 2048);
    _Pragma("unroll 4") for (uint j = start; j < start + 2048; j += 64)
        h[j] = x[j] * (1.0f + bf(w[j])) * scale;
}

BLOCK void loyal_hc_silu(global float *down) {
    float z = down[LID] * 0.25f;
    down[LID] = z * sigmoid(z);
}

BLOCK void loyal_hc_blend(global const float *h, global const float *up, global float *blend) {
    float acc = 0;
    _Pragma("unroll") for (uint j = IDX; j < 8192; j += 2048)
        acc += sigmoid(up[j]) * h[j];
    blend[IDX] = acc * 0.25f;
}

BLOCK void loyal_residual(global float *x, global const float *inject, global const float *y) {
    x[IDX] += 2.0f * sigmoid(inject[IDX >> 11] * 0.25f) * y[IDX & 2047];
}

BLOCK void loyal_shared_mul(global const float *gate, global const float *up, global float *h) {
    float g = gate[IDX];
    h[IDX] = g * sigmoid(g) * up[IDX];
}

BLOCK void loyal_mlp_add(global float *x, global const float *inject, global const float *shared,
                         global const float *gate, global const float *routed) {
    float y = shared[IDX] * sigmoid(*gate) + routed[IDX];
    _Pragma("unroll") for (uint stream = 0; stream < 4; ++stream)
        x[IDX + stream * 2048] += 2.0f * sigmoid(inject[stream] * 0.25f) * y;
}

/* Each dilation phase owns a three-row ring. slot identifies the oldest
 * row of that phase. One work item owns a complete channel across time. */
BLOCK void loyal_conv(global float *x, global const u16 *w, global float *ring, uint slot) {
    uint i = IDX, phase = slot / 3 * 3;
    uint recent = phase + (slot + 2) % 3, middle = phase + (slot + 1) % 3;
    float cur = x[i];
    float z = cur * bf(w[4*i+3]) + ring[recent*8192+i] * bf(w[4*i+2]);
    z += ring[middle*8192+i] * bf(w[4*i+1]) + ring[slot*8192+i] * bf(w[4*i]);
    ring[slot*8192+i] = cur;
    x[i] = z * sigmoid(z);
}

/* Gated delta network. 16 query/key heads shared by 32 value heads.
 * The first sixteen groups normalize Q and K once, in place. */
WAVE void loyal_delta_params(global f2 *qkv, global const float *a, global const float *b,
                             global const u16 *bias, global const u16 *log_a, global f2 *params) {
    uint h = GID, j = 64 * h + LID;
    if (h < 16) {
        f2 q = qkv[j], k = qkv[j+1024];
        float norm_q = inv_norm(sum64(q.x*q.x + q.y*q.y));
        float norm_k = inv_norm(sum64(k.x*k.x + k.y*k.y));
        qkv[j] = q * norm_q * 0x1.6a09e6p-4f;
        qkv[j+1024] = k * norm_k;
    }
    if (LID == 0) {
        float z = a[h] + bf(bias[h]);
        float sp = __builtin_fmaxf(z, 0.0f) +
                   __builtin_log2f(1 + __builtin_exp2f(-__builtin_fabsf(z) * LOG2E)) / LOG2E;
        float rate = __builtin_exp2f(bf(log_a[h]) * LOG2E);
        params[h] = (f2)(__builtin_exp2f(-rate * sp * LOG2E), sigmoid(b[h]));
    }
}

/* One wave per value column. Physical state is [head,value,key]. */
WAVE void loyal_delta_step(global const float *qkv, global const f2 *params,
                           global f2 *state, global float *out) {
    uint head = GID >> 7, pos = GID * 64 + LID;
    global const f2 *pairs = (global const f2 *)qkv;
    uint j = (head >> 1) * 64 + LID;
    f2 q = pairs[j], k = pairs[j+1024], p = params[head];
    f2 row = state[pos] * p.x;
    float memory = sum64(row.x * k.x + row.y * k.y);
    row += k * (p.y * (qkv[4096+GID] - memory));
    state[pos] = row;
    float y = sum64(row.x * q.x + row.y * q.y);
    if (LID == 0) out[GID] = y;
}

WAVE void loyal_delta_out(global float *y, global const float *z, global const u16 *norm) {
    uint j = GID * 128 + LID;
    float a = y[j], b = y[j+64];
    float s = inv_norm(sum64(a*a + b*b) / 128);
    y[j] = a * bf(norm[LID]) * s * sigmoid(z[j]);
    y[j+64] = b * bf(norm[LID+64]) * s * sigmoid(z[j+64]);
}

/* Short context full attention. Q and gate interleave by head. Rotate
 * the first 64 elements, using 32 cosines then 32 sines supplied by host. */
WAVE void loyal_prepare_qkv(global const float *qg, global const float *k, global const float *v,
                            global const u16 *qw, global const u16 *kw, global const float *cs,
                            global float *query, global _Float16 *keys,
                            global _Float16 *values, uint pos) {
    uint is_k = GID >= 16, h = is_k ? GID - 16 : GID;
    global const float *src = is_k ? k + h * 256 : qg + h * 512;
    global const u16 *w = is_k ? kw : qw;
    f4 t = ((global const f4 *)src)[LID];
    float s = inv_norm(sum64(sum4(t * t)) / 256);
    _Pragma("unroll") for (uint i = LID; i < 256; i += 64) {
        float a = src[i] * (1.0f + bf(w[i])) * s;
        if (i < 64) {
            uint other = i ^ 32;
            float b = src[other] * (1.0f + bf(w[other])) * s;
            a = a * cs[i & 31] + (i < 32 ? -b : b) * cs[32 + (i & 31)];
        }
        if (is_k) {
            uint j = pos * 512 + h * 256 + i;
            keys[j] = (_Float16)a;
            values[j] = (_Float16)v[h*256+i];
        } else {
            query[h*256+i] = a;
        }
    }
}

WAVE void loyal_attention_score(global const f4 *query, global const h4 *keys,
                                global float *scores, uint length) {
    uint h = GID / length, t = GID % length;
    f4 q = query[h*64 + LID];
    f4 k = __builtin_convertvector(keys[(t*2 + (h >> 3))*64 + LID], f4);
    float score = sum64(sum4(q * k)) * 0.0625f;
    if (LID == 0) scores[GID] = score;
}

BLOCK void loyal_attention_mix(global const float *scores, global const _Float16 *values,
                               global const float *qg, global float *y, uint length) {
    global const float *s = scores + GID * length;
    float top = s[0];
    for (uint t = 1; t < length; ++t) top = __builtin_fmaxf(top, s[t]);
    float total = 0, acc = 0;
    for (uint t = 0; t < length; ++t) {
        float p = __builtin_exp2f((s[t] - top) * LOG2E);
        total += p;
        acc += p * (float)values[t*512 + (GID >> 3)*256 + LID];
    }
    y[IDX] = (acc / total) * sigmoid(qg[GID*512 + 256 + LID]);
}

/* Sixteen 32-byte records. Raw trit bytes at 0, starting phase at 27,
 * original little-endian FP16 scale at 28. No trits are re-encoded. */
WAVE void loyal_ple_row(global const u8 *records, global float *out) {
    global const u8 *r = records + GID * 32;
    float d = __builtin_fmaxf((float)*(global const _Float16 *)(r + 28), 1e-8f);
    _Pragma("unroll") for (uint i = LID; i < 128; i += 64) {
        uint j = i + r[27], p = j % 5, q = r[j / 5];
        uint digit = p == 0 ? q : p == 1 ? q/3 : p == 2 ? q/9 : p == 3 ? q/27 : q/81;
        float value = (float)((int)(digit % 3) - 1) * d;
        uint b = __builtin_astype(value, uint);
        out[GID*128+i] = bf((b + 0x7fffu + ((b >> 16) & 1u)) >> 16);
    }
}

WAVE void loyal_ple_gate(global const float *key, global const float *query,
                         global const float *value, global float *v) {
    uint start = GID * 2048 + LID;
    float acc = 0;
    _Pragma("unroll 4") for (uint i = start; i < start + 2048; i += 64)
        acc += key[i] * query[i];
    float gate = sum64(acc) * 0x1.6a09e6p-6f;
    float a = __builtin_sqrtf(__builtin_fmaxf(__builtin_fabsf(gate), 1e-6f));
    float mul = sigmoid(gate > 0 ? a : (gate < 0 ? -a : 0));
    _Pragma("unroll 4") for (uint i = start; i < start + 2048; i += 64)
        v[i] = mul * value[i & 2047];
}

BLOCK void loyal_ple_add(global float *x, global const float *v, global const float *conv) {
    x[IDX] += v[IDX] + conv[IDX];
}
