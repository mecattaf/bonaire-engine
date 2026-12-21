/* SPDX-License-Identifier: GPL-3.0-or-later
 * Strix lab only. Share each selected FP16 K across adjacent query heads.
 * Preserve the reference wave reduction and the 16 x N score layout.
 */
typedef unsigned short u16;
typedef unsigned int uint;
typedef float f4 __attribute__((ext_vector_type(4)));
typedef _Float16 h4 __attribute__((ext_vector_type(4)));
#define WAVE kernel __attribute__((reqd_work_group_size(64,1,1)))
#define LID __builtin_amdgcn_workitem_id_x()
#define GID __builtin_amdgcn_workgroup_id_x()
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

#define GROUPED(NH) \
WAVE void grouped_score_##NH(global const f4 *query, global const h4 *keys, \
                             global const u16 *ids, global float *scores, uint n) { \
    uint first = (GID / n) * NH, col = GID % n; \
    f4 k = __builtin_convertvector(keys[(ids[col]*2 + (first >> 3))*64 + LID], f4); \
    float s[NH]; \
    _Pragma("unroll") for (uint j = 0; j < NH; ++j) { \
        f4 a = query[(first+j)*64 + LID] * k; \
        s[j] = sum64((a.x + a.y) + (a.z + a.w)); \
    } \
    if (LID == 0) { \
        _Pragma("unroll") for (uint j = 0; j < NH; ++j) \
            scores[(first+j)*n + col] = s[j] * 0.0625f; \
    } \
}

GROUPED(2)
GROUPED(4)
GROUPED(8)
