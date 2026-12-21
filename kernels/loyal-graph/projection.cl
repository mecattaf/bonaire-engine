/* SPDX-License-Identifier: GPL-3.0-or-later
 * LoyalAI/Pack-of-Pups v2, Apache-2.0 unpack.py at 0fd0bfd5114e.
 * Shared U8 rows use a zero point of 127 and one FP16 scale per 128
 * elements. Round the reconstructed weight to BF16 before the FP32 dot.
 */
typedef unsigned int uint;
typedef unsigned short u16;
typedef float f4 __attribute__((ext_vector_type(4)));
typedef u16 h4 __attribute__((ext_vector_type(4)));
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
    return x + __builtin_astype(__builtin_amdgcn_readlane(__builtin_astype(x, int), 32), float);
}

static inline float expand(uint bits) {
    return __builtin_astype(bits << 16, float);
}

static inline float unpack(uint code, float d) {
    float w = (float)((int)(code & 255u) - 127) * d;
    uint b = __builtin_astype(w, uint);
    return __builtin_astype((b + 0x7fffu + ((b >> 16) & 1u)) & 0xffff0000u, float);
}

static inline f4 decode(uint q, float d) {
    d = __builtin_fmaxf(d, 1e-8f);
    return (f4)(unpack(q, d), unpack(q >> 8, d), unpack(q >> 16, d), unpack(q >> 24, d));
}

/* One wave per output. Width in individual weights, multiple of 256.
 * The two halves of each wave read consecutive 128-wide scale groups. */
kernel __attribute__((reqd_work_group_size(64,1,1)))
void loyal_u8_mv(global const uint *q, global const _Float16 *s,
                 global const f4 *x, global float *y, uint width) {
    uint count = width >> 2, base = GID * count;
    f4 a = (f4)(0.0f);
    _Pragma("unroll 2") for (uint j = LID; j < count; j += 64)
        a += decode(q[base + j], (float)s[(base + j) >> 5]) * x[j];
    float sum = sum64((a.x + a.y) + (a.z + a.w));
    if (LID == 0) y[GID] = sum;
}

/* Router logits, shared gate, hyper-connection injection and decay
 * projections use original BF16 planes directly. */
kernel __attribute__((reqd_work_group_size(64,1,1)))
void loyal_bf16_mv(global const h4 *w, global const f4 *x, global float *y, uint width) {
    uint count = width >> 2;
    f4 a = (f4)(0.0f);
    _Pragma("unroll 2") for (uint j = LID; j < count; j += 64) {
        h4 b = w[GID * count + j];
        a += (f4)(expand(b.x), expand(b.y), expand(b.z), expand(b.w)) * x[j];
    }
    float sum = sum64((a.x + a.y) + (a.z + a.w));
    if (LID == 0) y[GID] = sum;
}

/* Stage just one raw 2,080-byte row from the file-backed input table.
 * Two workgroups create all four identical hyper-connection streams. */
kernel __attribute__((reqd_work_group_size(256,1,1)))
void loyal_embed(global const uint *q, global const _Float16 *s, global f4 *y) {
    uint j = GID * 256 + LID;
    f4 v = decode(q[j], (float)s[j >> 5]);
    _Pragma("unroll") for (uint h = 0; h < 4; ++h) y[j + h * 512] = v;
}
