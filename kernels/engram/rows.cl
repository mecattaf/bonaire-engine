/* SPDX-License-Identifier: GPL-3.0-or-later
 * Offline Pups / Qwen4 precision experiment. Each wave expands one
 * 128-value row. Launch 8 waves to replace one half (adjust the output
 * pointer), or 16 waves for the whole packet. Little endian.
 * Q8_0 uses four 34-byte blocks per row, per ggml-quants.h (MIT).
 */
typedef unsigned int uint;
typedef signed char i8;
typedef _Float16 f16;
typedef float f2 __attribute__((ext_vector_type(2)));
#define WAVE kernel __attribute__((reqd_work_group_size(64,1,1)))
#define PAIR (__builtin_amdgcn_workgroup_id_x()*64+__builtin_amdgcn_workitem_id_x())

WAVE void engram_bf16(global const uint *rows, global f2 *dst) {
    uint bits=rows[PAIR];
    dst[PAIR]=(f2)(__builtin_astype(bits<<16,float),__builtin_astype(bits&0xffff0000u,float));
}

WAVE void engram_q8_0(global const i8 *rows, global f2 *dst) {
    global const i8 *block=rows+(PAIR>>4)*34;
    float scale=(float)*(global const f16 *)block;
    uint i=2+(PAIR&15)*2;
    dst[PAIR]=(f2)((float)block[i]*scale,(float)block[i+1]*scale);
}
