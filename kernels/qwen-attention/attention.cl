/* SPDX-License-Identifier: GPL-3.0-or-later
 * Bonaire Qwen4Exp. Q and gate interleave within a head, K/V share 8 queries.
 * The pinned GGUF normalizers already include the unit offset in FP32.
 * Run 18 wave64 groups. cs is [cos[32],sin[32]] for this position.
 */
typedef unsigned int uint;
typedef float f4 __attribute__((ext_vector_type(4)));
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

WAVE void qwen4_prepare_qkv(global const float *qg, global const float *k,
                            global const float *v, global const float *qw,
                            global const float *kw, global const float *cs,
                            global float *query, global _Float16 *keys,
                            global _Float16 *values, uint pos) {
    uint is_k = GID >= 16, h = is_k ? GID - 16 : GID;
    global const float *src = is_k ? k + h * 256 : qg + h * 512;
    global const float *w = is_k ? kw : qw;
    f4 t = ((global const f4 *)src)[LID];
    t *= t;
    float ss = sum64((t.x + t.y) + (t.z + t.w));
    float s = 1.0f / __builtin_sqrtf(ss / 256 + 1e-6f);
    _Pragma("unroll") for (uint i = LID; i < 256; i += 64) {
        float a = src[i] * w[i] * s;
        if (i < 64) {
            uint other = i ^ 32;
            float b = src[other] * w[other] * s;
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
