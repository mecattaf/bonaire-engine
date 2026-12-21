/* SPDX-License-Identifier: GPL-3.0-or-later
 * Strix lab only. Share each decoded weight across independent positions.
 * Each position keeps its own accumulator, reduction and contiguous output.
 */
#include "../projection.cl"

#define PREFILL(T) \
kernel __attribute__((reqd_work_group_size(64,1,1))) \
void prompt_##T(global const uint *q, global const _Float16 *s, global const f4 *x, \
                global float *y, uint width, uint rows) { \
    uint count = width >> 2, base = GID * count; \
    f4 a[T] = {}; \
    _Pragma("unroll 2") for (uint j = LID; j < count; j += 64) { \
        f4 w = decode(q[base + j], (float)s[(base + j) >> 5]); \
        _Pragma("unroll") for (uint t = 0; t < T; ++t) \
            a[t] += w * x[t * count + j]; \
    } \
    _Pragma("unroll") for (uint t = 0; t < T; ++t) { \
        float sum = sum64((a[t].x + a[t].y) + (a[t].z + a[t].w)); \
        if (LID == 0) y[t * rows + GID] = sum; \
    } \
}

PREFILL(2)
PREFILL(4)
PREFILL(8)
