/* SPDX-License-Identifier: GPL-3.0-or-later
 * CPU-only functional emulation of pups.cl GEMVs. No GPU dispatch.
 * Replay all lanes through six lane exchanges. After pass i every lane
 * has reached exchange i with the correct input, regardless of lane order.
 * Pass 6 therefore sees all six correct inputs. This deliberately trades
 * speed for executing the shader's own accumulation and reduction code.
 */
#include <stdint.h>
#include <string.h>

static _Thread_local unsigned lid, gid, stage;
static _Thread_local int wave[6][64];

static int exchange(int value, unsigned src) {
    if (stage >= 6 || src >= 64)
        __builtin_trap();
    wave[stage][lid] = value;
    return wave[stage++][src];
}

static int swizzle(int value, unsigned mask) {
    /* DS_SWIZZLE_B32 bitmask mode operates within a half wave. */
    if (mask >= 32768)
        __builtin_trap();
    unsigned lane = ((lid & (mask & 31)) | ((mask >> 5) & 31)) ^ (mask >> 10);
    return exchange(value, (lid & 32) | lane);
}

#define __builtin_astype(value, type) __builtin_bit_cast(type, value)
#define __builtin_amdgcn_ds_swizzle swizzle
#define __builtin_amdgcn_readlane exchange
#define __builtin_amdgcn_workitem_id_x() lid
#define __builtin_amdgcn_workgroup_id_x() gid
#define kernel
#define global
#include "gemv.inc"

int run(unsigned down, unsigned slots, const u8 *bank, const uint *offsets,
        const f4 *lut, const f4 *x, float *y) {
    for (gid = 0; gid < slots * (down ? 2048 : 1024); ++gid) {
        memset(wave, 0, sizeof wave);
        for (unsigned pass = 0; pass <= 6; ++pass) {
            for (lid = 0; lid < 64; ++lid) {
                stage = 0;
                (down ? loyal_down : loyal_gate_up)(
                    bank, bank, (const _Float16 *)bank, offsets, lut, x, y);
                if (stage != 6)
                    return 1;
            }
        }
    }
    return 0;
}
