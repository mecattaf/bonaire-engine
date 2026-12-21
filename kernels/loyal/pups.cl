/* SPDX-License-Identifier: GPL-3.0-or-later
 * LoyalAI/Pack-of-Pups v2, unpack.py at 0fd0bfd5114e (Apache 2.0).
 * Read the three original streams directly. Caller validates all ranges,
 * base-3 bytes and descriptors before submission. See README.md for ABI.
 */
typedef unsigned char u8;
typedef unsigned int uint;
typedef unsigned long ulong;
typedef float f4 __attribute__((ext_vector_type(4)));
#define LID __builtin_amdgcn_workitem_id_x()
#define GID __builtin_amdgcn_workgroup_id_x()
#define BARRIER() do { \
    __builtin_amdgcn_fence(__ATOMIC_RELEASE, "workgroup"); \
    __builtin_amdgcn_s_barrier(); \
    __builtin_amdgcn_fence(__ATOMIC_ACQUIRE, "workgroup"); \
} while (0)

/* Each adjacent byte pair represents a ten-digit base-3 integer < 59049.
 * Division by 3^phase is exact with the rounded-up 24-bit reciprocal:
 * the upward error is <59049/2^24, less than the smallest gap 1/81.
 * Shifting the numerator by 8 selects a single high-half multiply.
 */
static inline uint quartet(global const u8 *base, uint start) {
    uint index = start / 5u, phase = start % 5u;
    uint lo = base[index], hi = base[index + (phase >= 2u)];
    uint inv = (phase == 0) * 16777216u + (phase == 1) * 5592406u +
               (phase == 2) * 1864136u + (phase == 3) * 621379u +
               (phase == 4) * 207127u;
    return (uint)(((ulong)((lo + 243u * hi) << 8) * inv) >> 32) % 81u;
}

/* One wave per output. Every lane consumes one contiguous quartet per
 * 256-wide block. No temporary decoded weights or CPU-side row repacking. */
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

#define GEMV(NAME, ROWS, COLS, STRIDE) \
kernel __attribute__((reqd_work_group_size(64,1,1))) \
void NAME(global const u8 *trits, global const u8 *ratio, global const _Float16 *scale, \
          global const uint *offsets, global const f4 *lut, global const f4 *x, global float *y) { \
    uint slot = GID / ROWS, row = GID % ROWS, lane = LID; \
    global const uint *d = offsets + slot * 4; \
    global const u8 *packed = trits + d[0]; \
    uint start = d[1] + row * COLS + lane * 4; \
    global const u8 *r = ratio + d[2] + row * (COLS / 16) + lane / 4; \
    global const _Float16 *s = scale + d[3] + row * (COLS / 256); \
    float acc = 0.0f; \
    _Pragma("unroll 2") for (uint b = 0; b < COLS / 256; ++b) { \
        uint pat = quartet(packed, start + b * 256); \
        uint code = (r[b * 16] >> ((lane & 3) * 2)) & 3; \
        f4 w = lut[code * 81 + pat] * (float)s[b]; \
        f4 v = x[slot * STRIDE + b * 64 + lane] * w; \
        acc += (v.x + v.y) + (v.z + v.w); \
    } \
    float total = sum64(acc); \
    if (lane == 0) y[GID] = total; \
}
GEMV(loyal_gate_up, 1024, 2048, 0)
GEMV(loyal_down, 2048, 512, 128)

/* Apply H512/sqrt(512) to activations first, then apply the published
 * signs. Each lane computes both outputs of one butterfly. Alternating
 * LDS banks need only one barrier per inter-stage dependency. */
kernel __attribute__((reqd_work_group_size(256,1,1)))
void loyal_fwht(global const float *x, global const float *signs, global float *y, uint blocks) {
    if (blocks != 1 && blocks != 4) return;
    local float bank[2][512];
    uint tid = LID, base = GID * 512, sign_base = (GID & (blocks - 1)) * 512;
    float a = x[base + 2 * tid], b = x[base + 2 * tid + 1];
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
    y[base + tid] = (a + b) * 0x1.6a09e6p-5f * signs[sign_base + tid];
    y[base + tid + 256] = (a - b) * 0x1.6a09e6p-5f * signs[sign_base + tid + 256];
}
