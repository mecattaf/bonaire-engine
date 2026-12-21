/* SPDX-License-Identifier: GPL-3.0-or-later
 * Strix lab. One wave keeps its query fragments in registers across several
 * selected positions. Share each FP16 key across NH adjacent query heads.
 * Preserve the baseline reduction and 16 by n layout, including short tails.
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

/* Host launches (16/NH)*ceil(n/NT) waves, 1 <= n <= 2051.
 * NH divides eight, so no tile straddles the two KV heads. */
#define SCORE(NAME,NH,NT,ROW) \
WAVE void NAME(global const f4 *query, global const h4 *keys, \
                             global const u16 *ids, global float *restrict scores, uint n) { \
    uint cols = (n + NT - 1) / NT; \
    uint first = (GID / cols) * NH, start = (GID % cols) * NT; \
    f4 q[NH]; \
    _Pragma("unroll") for (uint j = 0; j < NH; ++j) \
        q[j] = query[(first+j)*64 + LID]; \
    _Pragma("unroll") for (uint t = 0; t < NT; ++t) { \
        uint col = start + t; \
        if (col >= n) break; \
        f4 k = __builtin_convertvector(keys[((ROW)*2 + (first >> 3))*64 + LID], f4); \
        float s[NH]; \
        _Pragma("unroll") for (uint j = 0; j < NH; ++j) { \
            f4 a = q[j] * k; \
            s[j] = sum64((a.x + a.y) + (a.z + a.w)); \
        } \
        if (LID == 0) { \
            _Pragma("unroll") for (uint j = 0; j < NH; ++j) \
                scores[(first+j)*n + col] = s[j] * 0.0625f; \
        } \
    } \
}

#define TILE(NH,NT) SCORE(reuse_##NH##x##NT,NH,NT,ids[col])
TILE(1,4)
TILE(1,8)
TILE(2,4)
TILE(4,2)
TILE(4,4)
TILE(8,2)
TILE(8,4)

/* The Pups indexer emits intact four-position groups and at most one
 * incomplete final group. Only under this contract can we read once and
 * address the other keys using fixed strides. Keep the generic forms above. */
SCORE(group4_1,1,4,ids[start] + t)
SCORE(group4_4,4,4,ids[start] + t)
SCORE(group4_8,8,4,ids[start] + t)
