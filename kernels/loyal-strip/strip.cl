/* SPDX-License-Identifier: GPL-3.0-or-later
 * Multiple known rows of the SAME Pups expert. Keep the original raw
 * trits, lookup table, scale, accumulator and wave reduction. Include
 * the ordinary projections and FWHT so this lab can check singleton
 * parity without depending on a second code path for unpacking.
 */
#include "../loyal/pups.cl"

/* Keep Clang's ordinary target-specific multiply-add contraction
 * (MAC on gfx704, FMA on gfx1151), while forbidding reassociation.
 * The mixed-precision accumulation follows each target's scalar build. */
static inline float step_mac(float x, float scale, float acc) {
#pragma clang fp reassociate(off) contract(fast)
    return x * scale + acc;
}

/* One 64-byte job per bundle of W consumers. Fields are [trit byte,
 * phase, ratio byte, scale element, compact start, occurrence 0..W-1].
 * The host authenticates the offset planes and validates that all
 * occurrences form a permutation of prompt row * 8 + top-eight rank.
 * Gate+up writes a contiguous strip for the ordinary fused activation.
 * Clang 21.1.8 scalar wave64 uses (x*lookup)*scale+acc in y,x,w,z
 * order. Pin that order so reusing the lookup cannot reassociate the scale.
 * Down scatters to the original rank. No output atomics or slot aliasing.
 */
#define PROJECT(NAME, W, ROWS, COLS, GU) \
kernel __attribute__((reqd_work_group_size(64,1,1))) \
void NAME(global const u8 *arena, global const uint *jobs, global const f4 *lut, \
          global const f4 *x, global float *y) { \
    uint job = GID / ROWS, row = GID % ROWS, lane = LID; \
    global const uint *d = jobs + job*16; \
    global const u8 *packed = arena + d[0]; \
    uint start = d[1] + row*COLS + lane*4; \
    global const u8 *r = arena + d[2] + row*(COLS/16) + lane/4; \
    global const _Float16 *s = (global const _Float16 *)arena + d[3] + row*(COLS/256); \
    float acc[W] = {0.0f}; \
    _Pragma("unroll 2") for (uint b=0; b<COLS/256; ++b) { \
        uint pat = quartet(packed, start + b*256); \
        uint code = (r[b*16] >> ((lane & 3)*2)) & 3; \
        f4 w = lut[code*81 + pat]; float factor = (float)s[b]; \
        _Pragma("unroll") for (uint i=0; i<W; ++i) { \
            uint source = GU ? (d[5+i] >> 3) : d[4]+i; \
            f4 v = x[source*(COLS/4) + b*64 + lane] * w; \
            acc[i] = step_mac(v.y, factor, acc[i]); \
            acc[i] = step_mac(v.x, factor, acc[i]); \
            acc[i] = step_mac(v.w, factor, acc[i]); \
            acc[i] = step_mac(v.z, factor, acc[i]); \
        } \
    } \
    _Pragma("unroll") for (uint i=0; i<W; ++i) { \
        float total = sum64(acc[i]); \
        uint dest = GU ? d[4]+i : d[5+i]; \
        if (lane==0) y[dest*ROWS + row] = total; \
    } \
}
#define STRIP(W) PROJECT(loyal_strip_gate_##W,W,1024,2048,1) \
                 PROJECT(loyal_strip_down_##W,W,2048,512,0)
STRIP(1)
STRIP(2)
STRIP(4)
STRIP(8)

/* Preserve the rank-ordered sum of kernels/loyal-activation/activation.cl.
 * One group per 256 columns, eight groups per prompt row. */
kernel __attribute__((reqd_work_group_size(256,1,1)))
void loyal_strip_mix(global const float *down, global const float *weights, global float *out) {
#pragma clang fp reassociate(off) contract(off)
    uint token = GID / 8, column = (GID % 8) * 256 + LID;
    float sum = down[token*8*2048+column] * weights[token*8];
    /* The identity lane shuffle prevents Clang from fusing rank 0
     * instead of rank 1, which changes rounding even with reassociation off. */
    sum = SWAP(sum, 0);
    _Pragma("unroll") for (uint i=1; i<8; ++i)
        sum = step_mac(down[(token*8+i)*2048+column], weights[token*8+i], sum);
    out[token*2048+column] = sum;
}
