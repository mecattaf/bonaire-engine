/* SPDX-License-Identifier: GPL-3.0-or-later
 * Loyal 6GB Q3_K vocabulary projection. Block order and scale packing
 * follow GGML dequantize_row_q3_K (MIT). No Hadamard on output.weight.
 */
typedef unsigned char u8;
typedef unsigned int uint;
#define LID __builtin_amdgcn_workitem_id_x()
#define GID __builtin_amdgcn_workgroup_id_x()
#define SWAP(x,bit) __builtin_astype(__builtin_amdgcn_ds_swizzle( \
    __builtin_astype((x), int), 31 | ((bit) << 10)), float)

/* Each half-wave streams ten alternating 256-weight blocks. Every lane
 * decodes eight columns per block. The eight signed scales share four
 * low-nibble bytes and two high-pair bytes. Multiply by d once per block. */
kernel __attribute__((reqd_work_group_size(64,1,1)))
void loyal_q3k_head(global const u8 *weights, global const float *x, global float *logits) {
    uint lane = LID & 31, side = lane >> 4;
    float sum = 0.0f;
    _Pragma("unroll 2") for (uint b = LID >> 5; b < 20; b += 2) {
        global const u8 *p = weights + 2200u * GID + 110u * b;
        global const float *v = x + 256u * b + lane;
        uint mask = p[lane], lo = p[32 + lane], hi = p[64 + lane];
        uint high0 = p[104 + side], high1 = p[106 + side];
        float d = (float)*(global const _Float16 *)(p + 108);
        float a = 0.0f, c = 0.0f;
        _Pragma("unroll") for (uint j = 0; j < 4; ++j) {
            uint low = p[96 + 2 * j + side];
            uint high = ((j & 1) ? high1 : high0) >> (j & 2);
            int s0 = (int)((low & 15) | ((high & 3) << 4)) - 32;
            int s1 = (int)((low >> 4) | (high & 48)) - 32;
            int q0 = (int)((lo >> (2 * j)) & 3) - ((mask >> j) & 1 ? 0 : 4);
            int q1 = (int)((hi >> (2 * j)) & 3) - ((mask >> (j + 4)) & 1 ? 0 : 4);
            a += (float)(s0 * q0) * v[32 * j];
            c += (float)(s1 * q1) * v[128 + 32 * j];
        }
        sum += d * (a + c);
    }
    sum += SWAP(sum, 1);
    sum += SWAP(sum, 2);
    sum += SWAP(sum, 4);
    sum += SWAP(sum, 8);
    sum += SWAP(sum, 16);
    float upper = __builtin_astype(__builtin_amdgcn_readlane(__builtin_astype(sum, int), 32), float);
    if (LID == 0) logits[GID] = sum + upper;
}
