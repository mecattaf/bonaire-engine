/* SPDX-License-Identifier: GPL-3.0-or-later
 * Pack of Pups v2 single-token QSA gather. The host supplies validated
 * ascending uint16 positions, N in [1,2051]. Four query heads in the
 * indexer choose a common set for all 16 main attention heads.
 */
typedef unsigned short u16;
typedef unsigned int uint;
typedef float f4 __attribute__((ext_vector_type(4)));
typedef _Float16 h4 __attribute__((ext_vector_type(4)));
#define WAVE kernel __attribute__((reqd_work_group_size(64,1,1)))
#define LID __builtin_amdgcn_workitem_id_x()
#define GID __builtin_amdgcn_workgroup_id_x()
#define LOG2E 0x1.715476p+0f
#define SWAP(x,bit) __builtin_astype(__builtin_amdgcn_ds_swizzle( \
    __builtin_astype((x), int), 31 | ((bit) << 10)), float)
#define LANE(x,i) __builtin_astype(__builtin_amdgcn_readlane(__builtin_astype((x), int), (i)), float)

static inline float sum64(float x) {
    x += SWAP(x, 1);
    x += SWAP(x, 2);
    x += SWAP(x, 4);
    x += SWAP(x, 8);
    x += SWAP(x, 16);
    return LANE(x, 0) + LANE(x, 32);
}

static inline float max64(float x) {
    x = __builtin_fmaxf(x, SWAP(x, 1));
    x = __builtin_fmaxf(x, SWAP(x, 2));
    x = __builtin_fmaxf(x, SWAP(x, 4));
    x = __builtin_fmaxf(x, SWAP(x, 8));
    x = __builtin_fmaxf(x, SWAP(x, 16));
    return __builtin_fmaxf(LANE(x, 0), LANE(x, 32));
}

/* One wave per selected token and query head, one FP32 score. */
WAVE void loyal_index_score(global const f4 *query, global const h4 *keys,
                            global const u16 *ids, global float *scores, uint n) {
    uint head = GID / n, t = ids[GID % n];
    f4 q = query[head*64 + LID];
    f4 k = __builtin_convertvector(keys[(t*2 + (head >> 3))*64 + LID], f4);
    f4 a = q * k;
    float s = sum64((a.x + a.y) + (a.z + a.w));
    if (LID == 0) scores[GID] = s * 0.0625f;
}

/* Partition a head into tiles of 64 positions. Parallelize softmax across
 * lanes, then broadcast each lane's probability and ID for a contiguous
 * 256-value gather. Each tile outputs 256 weighted sums and (max, sum). */
WAVE void loyal_attn_part(global const float *scores, global const h4 *values,
                          global const u16 *ids, global f4 *partial, uint n) {
    uint tiles = (n + 63) >> 6;
    uint head = GID / tiles, start = (GID % tiles) * 64;
    uint len = n - start < 64 ? n - start : 64;
    uint j = start + (LID < len ? LID : 0);
    float s = scores[head*n + j];
    float top = max64(s);
    float p = LID < len ? __builtin_exp2f((s - top) * LOG2E) : 0.0f;
    float total = sum64(p);
    int id = ids[j];
    f4 acc = (f4)(0.0f);
    _Pragma("unroll 4") for (uint t = 0; t < len; ++t) {
        uint row = __builtin_amdgcn_readlane(id, t);
        f4 v = __builtin_convertvector(values[(row*2 + (head >> 3))*64 + LID], f4);
        acc += v * LANE(p, t);
    }
    partial[GID*65 + LID] = acc;
    if (LID == 0) partial[GID*65 + 64] = (f4)(top, total, 0.0f, 0.0f);
}

/* Merge at a common maximum. Every tile is weighted by its own normalizer,
 * including the last partial tile and the unfinished index group. */
WAVE void loyal_attn_merge(global const f4 *partial, global const float *qg,
                           global float *y, uint n) {
    uint tiles = (n + 63) >> 6;
    global const f4 *src = partial + GID * tiles * 65;
    float top = src[64].x;
    for (uint t = 1; t < tiles; ++t) top = __builtin_fmaxf(top, src[t*65+64].x);
    f4 acc = (f4)(0.0f);
    float total = 0.0f;
    for (uint t = 0; t < tiles; ++t) {
        f4 stats = src[t*65 + 64];
        float ratio = __builtin_exp2f((stats.x - top) * LOG2E);
        acc += src[t*65 + LID] * ratio;
        total += stats.y * ratio;
    }
    _Pragma("unroll") for (uint j = 0; j < 4; ++j) {
        uint col = LID*4 + j;
        float gate = qg[GID*512 + 256 + col];
        y[GID*256 + col] = (acc[j] / total) / (1.0f + __builtin_exp2f(-gate * LOG2E));
    }
}
