/* SPDX-License-Identifier: GPL-3.0-or-later
 * One wave per input normalization. Row zero reads E, row one reads
 * the complete 8192-wide hidden state before the target's final mixer.
 * Output contains four rows of concat(E, H_i), exactly 4096 floats each.
 */
typedef unsigned int uint;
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

WAVE void qwen4_draft_input(global const float *emb, global const float *hidden,
                            global const float *ew, global const float *hw,
                            global float *rows) {
    uint n = GID ? 8192 : 2048;
    global const float *in = GID ? hidden : emb;
    global const float *w = GID ? hw : ew;
    float ss = 0;
    for (uint j=LID; j<n; j+=64) ss += in[j]*in[j];
    float scale = 1.0f / __builtin_sqrtf(sum64(ss) / (float)n + 1e-6f);
    for (uint j=LID; j<n; j+=64) {
        float value = in[j] * scale * w[j];
        if (GID) {
            rows[4096*(j/2048) + 2048 + j%2048] = value;
        } else {
            for (uint i=0; i<4; ++i) rows[4096*i+j] = value;
        }
    }
}
