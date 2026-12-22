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

static inline float unpack(uint code, float d) {
    float w = (float)((int)(code & 255u) - 127) * d;
    uint b = __builtin_astype(w, uint);
    return __builtin_astype((b + 0x7fffu + ((b >> 16) & 1u)) & 0xffff0000u, float);
}

static inline f4 decode(uint q, float d) {
    d = __builtin_fmaxf(d, 1e-8f);
    return (f4)(unpack(q, d), unpack(q >> 8, d), unpack(q >> 16, d), unpack(q >> 24, d));
}

/* One 2048-wide row per wave. Decode once for two independent inputs.
 * Match loyal_u8_mv's lane stride, quartet ordering and two-way unroll.
 * The two destinations must be disjoint, including across workgroups. */
kernel __attribute__((reqd_work_group_size(64,1,1)))
void loyal_u8_pair(global const uint *q, global const _Float16 *s,
                   global const f4 *x0, global const f4 *x1,
                   global float *y0, global float *y1) {
    uint base = GID * 512u;
    f4 a = (f4)(0.0f), b = (f4)(0.0f);
    _Pragma("unroll 2") for (uint j = LID; j < 512u; j += 64) {
        f4 w = decode(q[base + j], (float)s[(base + j) >> 5]);
        a += w * x0[j];
        b += w * x1[j];
    }
    float s0 = sum64((a.x + a.y) + (a.z + a.w));
    float s1 = sum64((b.x + b.y) + (b.z + b.w));
    if (LID == 0) {
        y0[GID] = s0;
        y1[GID] = s1;
    }
}
