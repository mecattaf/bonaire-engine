/* SPDX-License-Identifier: GPL-3.0-or-later
 * LoyalAI/loyal-6gb. The TQ1_0 byte layout follows GGML 1f1e6cb26a47.
 * FP32 activations and accumulation. Each matrix is a separate binding.
 */
typedef unsigned char u8;
typedef unsigned int uint;
#define LID __builtin_amdgcn_workitem_id_x()
#define GID __builtin_amdgcn_workgroup_id_x()
#define SWAP(x,bit) __builtin_astype(__builtin_amdgcn_ds_swizzle( \
    __builtin_astype((x), int), 31 | ((bit) << 10)), float)
#define BARRIER() do { \
    __builtin_amdgcn_fence(__ATOMIC_RELEASE, "workgroup"); \
    __builtin_amdgcn_s_barrier(); \
    __builtin_amdgcn_fence(__ATOMIC_ACQUIRE, "workgroup"); \
} while (0)

/* The byte multiplied by a power of three wraps modulo 256 BEFORE
 * extracting the top trit. The output follows dequantize_row_tq1_0. */
static inline float trit(uint code, uint mul) {
    return (float)(int)((((code * mul) & 255u) * 3u) >> 8) - 1.0f;
}

kernel __attribute__((reqd_work_group_size(64,1,1)))
void loyal_tq1_mv(global const u8 *weights, global const float *rotated,
                  global float *y, uint blocks_per_row) {
    uint lane = LID & 31, row = GID;
    uint mul = lane < 16 ? 1u : 3u;
    uint offset = lane < 16 ? 32 + lane : 48 + (lane & 3);
    uint tail = lane < 16 ? 81u : lane < 20 ? 1u : lane < 24 ? 3u : lane < 28 ? 9u : 27u;
    float sum = 0.0f;
    // Each half-wave consumes one whole 54-byte block, eight values per lane.
    for (uint b = LID >> 5; b < blocks_per_row; b += 2) {
        global const u8 *p = weights + 54u * (row * blocks_per_row + b);
        global const float *x = rotated + 256u * b + lane;
        uint a = p[lane], c = p[32 + (lane & 15)], d = p[offset];
        float scale = (float)*(global const _Float16 *)(p + 52);
        float lo = trit(a, 1) * x[0] + trit(a, 3) * x[32]
                 + trit(a, 9) * x[64] + trit(a, 27) * x[96];
        float hi = trit(a, 81) * x[128] + trit(c, mul) * x[160]
                 + trit(c, 9 * mul) * x[192] + trit(d, tail) * x[224];
        sum += (lo + hi) * scale;
    }
    sum += SWAP(sum, 1);
    sum += SWAP(sum, 2);
    sum += SWAP(sum, 4);
    sum += SWAP(sum, 8);
    sum += SWAP(sum, 16);
    float upper = __builtin_astype(__builtin_amdgcn_readlane(__builtin_astype(sum, int), 32), float);
    if (LID == 0) y[row] = sum + upper;
}

/* H1024 then D, with signs indexed over the whole input vector. Each lane
 * holds four columns. Stages 0..4 stay in each half-wave, 5..7 cross
 * half-waves through LDS, 8..9 combine the four registers in each lane. */
kernel __attribute__((reqd_work_group_size(256,1,1)))
void loyal_h1024(global const float *x, global const float *signs, global float *y) {
    local float bank[2][1024];
    uint tid = LID, base = GID * 1024 + tid;
    float a[4];
    _Pragma("unroll") for (uint j = 0; j < 4; ++j) {
        float v = x[base + 256 * j];
#define STEP(bit) do { float other = SWAP(v, bit); v = (tid & bit) ? other - v : other + v; } while (0)
        STEP(1);
        STEP(2);
        STEP(4);
        STEP(8);
        STEP(16);
#undef STEP
        a[j] = v;
    }
    _Pragma("unroll") for (uint i = 5; i < 8; ++i) {
        uint bit = 1u << i;
        _Pragma("unroll") for (uint j = 0; j < 4; ++j)
            bank[i & 1][tid + 256 * j] = a[j];
        BARRIER();
        _Pragma("unroll") for (uint j = 0; j < 4; ++j) {
            float other = bank[i & 1][(tid ^ bit) + 256 * j];
            a[j] = (tid & bit) ? other - a[j] : other + a[j];
        }
    }
    float p = a[0] + a[1], q = a[0] - a[1];
    float r = a[2] + a[3], s = a[2] - a[3];
    y[base]       = (p + r) * 0.03125f * signs[base];
    y[base + 256] = (q + s) * 0.03125f * signs[base + 256];
    y[base + 512] = (p - r) * 0.03125f * signs[base + 512];
    y[base + 768] = (q - s) * 0.03125f * signs[base + 768];
}
