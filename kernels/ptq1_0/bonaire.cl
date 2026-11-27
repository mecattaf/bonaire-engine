// GPL-3.0-or-later. Harvested micro-kernels from the 2026-11-27 k11 study.
// Gate: builds only; no real-byte GPU execution until R1/R2 + R3.
// PTQ1_0 decode micro-kernels for instruction counting on Bonaire (gfx704 in LLVM). Not production code.
// Layout "t1p" (exact permutation of published PTQ1_0 bytes): tiles of 64 rows; per tile and 128-weight block,
// 7 runs of 64 dwords (lane = row): dword k<6 = qs[4k..4k+3]; dword 6 = qh[0] | qh[1]<<8 | fp16 d << 16.
// PTQ1_0 element order: qs[j] (j<16) level t -> e = 16t+j; qs[16+j] (j<8) -> e = 80+8t+j; qh[h] level t -> e = 120+2t+h.
typedef unsigned int uint;
typedef unsigned long ulong;
typedef _Float16 half2v __attribute__((ext_vector_type(2)));
#define LID __builtin_amdgcn_workitem_id_x()
#define GID __builtin_amdgcn_workgroup_id_x()
#define BARRIER() do { __builtin_amdgcn_fence(__ATOMIC_RELEASE, "workgroup"); __builtin_amdgcn_s_barrier(); \
                       __builtin_amdgcn_fence(__ATOMIC_ACQUIRE, "workgroup"); } while (0)
static float d_of(uint w6) { half2v h = __builtin_astype(w6, half2v); return (float)h.y; }

// ---------------- (a) arithmetic digit extraction, FP32 activations, pair-packed 16-bit lanes ----------------
#define LV(S, R, X, i0, i1) S += (float)(((R) >> 8) & 0xFFu) * X[i0]; S += (float)((R) >> 24) * X[i1];
#define A16(S, X, w, j) { uint P0 = (w) & 0x00FF00FFu, P1 = ((w) >> 8) & 0x00FF00FFu;                       \
    _Pragma("unroll") for (uint t = 0; t < 5; t++) { uint R0 = P0 * 3u, R1 = P1 * 3u;                   \
        LV(S, R0, X, 16 * t + (j), 16 * t + (j) + 2) LV(S, R1, X, 16 * t + (j) + 1, 16 * t + (j) + 3)  \
        P0 = R0 & 0x00FF00FFu; P1 = R1 & 0x00FF00FFu; } }
#define A8(S, X, w, j) { uint P0 = (w) & 0x00FF00FFu, P1 = ((w) >> 8) & 0x00FF00FFu;                        \
    _Pragma("unroll") for (uint t = 0; t < 5; t++) { uint R0 = P0 * 3u, R1 = P1 * 3u;                   \
        LV(S, R0, X, 80 + 8 * t + (j), 80 + 8 * t + (j) + 2) LV(S, R1, X, 80 + 8 * t + (j) + 1, 80 + 8 * t + (j) + 3) \
        P0 = R0 & 0x00FF00FFu; P1 = R1 & 0x00FF00FFu; } }
#define AQH(S, X, w) { uint P = ((w) & 0xFFu) | (((w) & 0xFF00u) << 8);                                    \
    _Pragma("unroll") for (uint t = 0; t < 4; t++) { uint R = P * 3u;                                     \
        LV(S, R, X, 120 + 2 * t, 121 + 2 * t) P = R & 0x00FF00FFu; } }

kernel __attribute__((reqd_work_group_size(256, 1, 1)))
void ta_mv(global const uint* restrict w, global const float* restrict x, global const float* restrict xsum,
           global float* restrict y, uint nb) {
    local float part[256];
    uint l = LID & 63, wv = __builtin_amdgcn_readfirstlane(LID >> 6);
    global const uint* wp = w + (ulong)GID * nb * 448 + l;
    float acc = 0.0f;
    for (uint b = wv; b < nb; b += 4) {
        global const uint* q = wp + (ulong)b * 448;
        uint w0 = q[0], w1 = q[64], w2 = q[128], w3 = q[192], w4 = q[256], w5 = q[320], w6 = q[384];
        global const float* xb = x + b * 128;
        float s = 0.0f;
        A16(s, xb, w0, 0) A16(s, xb, w1, 4) A16(s, xb, w2, 8) A16(s, xb, w3, 12) A8(s, xb, w4, 0) A8(s, xb, w5, 4)
        AQH(s, xb, w6)
        acc += d_of(w6) * (s - xsum[b]);
    }
    part[LID] = acc;
    BARRIER();
    if (wv == 0) y[GID * 64 + l] = part[l] + part[64 + l] + part[128 + l] + part[192 + l];
}

// ---------------- (a') telescoped: c_n = byte1(P * 3^(n+1)) with z_n = x_n - 3 x_(n+1), no masking ----------------
#define T16(S, Z, w, j) { uint P0 = (w) & 0x00FF00FFu, P1 = ((w) >> 8) & 0x00FF00FFu; uint m = 3u;         \
    _Pragma("unroll") for (uint t = 0; t < 5; t++) { uint R0 = P0 * m, R1 = P1 * m;                     \
        LV(S, R0, Z, 16 * t + (j), 16 * t + (j) + 2) LV(S, R1, Z, 16 * t + (j) + 1, 16 * t + (j) + 3) m *= 3u; } }
#define T8(S, Z, w, j) { uint P0 = (w) & 0x00FF00FFu, P1 = ((w) >> 8) & 0x00FF00FFu; uint m = 3u;          \
    _Pragma("unroll") for (uint t = 0; t < 5; t++) { uint R0 = P0 * m, R1 = P1 * m;                     \
        LV(S, R0, Z, 80 + 8 * t + (j), 80 + 8 * t + (j) + 2) LV(S, R1, Z, 80 + 8 * t + (j) + 1, 80 + 8 * t + (j) + 3) m *= 3u; } }
#define TQH(S, Z, w) { uint P = ((w) & 0xFFu) | (((w) & 0xFF00u) << 8); uint m = 3u;                       \
    _Pragma("unroll") for (uint t = 0; t < 4; t++) { uint R = P * m; LV(S, R, Z, 120 + 2 * t, 121 + 2 * t) m *= 3u; } }

kernel __attribute__((reqd_work_group_size(256, 1, 1)))
void ta2_mv(global const uint* restrict w, global const float* restrict z, global const float* restrict xsum,
            global float* restrict y, uint nb) {
    local float part[256];
    uint l = LID & 63, wv = __builtin_amdgcn_readfirstlane(LID >> 6);
    global const uint* wp = w + (ulong)GID * nb * 448 + l;
    float acc = 0.0f;
    for (uint b = wv; b < nb; b += 4) {
        global const uint* q = wp + (ulong)b * 448;
        uint w0 = q[0], w1 = q[64], w2 = q[128], w3 = q[192], w4 = q[256], w5 = q[320], w6 = q[384];
        global const float* zb = z + b * 128;
        float s = 0.0f;
        T16(s, zb, w0, 0) T16(s, zb, w1, 4) T16(s, zb, w2, 8) T16(s, zb, w3, 12) T8(s, zb, w4, 0) T8(s, zb, w5, 4)
        TQH(s, zb, w6)
        acc += d_of(w6) * (s - xsum[b]);
    }
    part[LID] = acc;
    BARRIER();
    if (wv == 0) y[GID * 64 + l] = part[l] + part[64 + l] + part[128 + l] + part[192 + l];
}

// ---------------- (b) LUT of partial sums in LDS, indexed by the published byte ----------------
// One work-group = one 128-weight K block for all rows (split-K); 26 tables of 256 floats = 26 KiB of LDS.
// Each lane sweeps rows tile*64 + l, writes the block's partial (a second kernel sums the K blocks).
#define LK(g, w, i) T[(g) * 256 + (((w) >> (8 * (i))) & 0xFFu)]
#define LK4(g, w) (LK(g, w, 0) + LK(g + 1, w, 1) + LK(g + 2, w, 2) + LK(g + 3, w, 3))
kernel __attribute__((reqd_work_group_size(256, 1, 1)))
void tb_mv(global const uint* restrict w, global const float* restrict x, global const float* restrict xsum,
           global float* restrict part_out, uint nb, uint ntiles) {
    local float T[26 * 256];
    uint lid = LID, b = GID;
    {
        global const float* xb = x + b * 128;
        uint P = lid; float tr[5], u[4];
        _Pragma("unroll") for (uint t = 0; t < 5; t++) { uint R = P * 3u; tr[t] = (float)(R >> 8); P = R & 0xFFu; }
        P = lid;
        _Pragma("unroll") for (uint t = 0; t < 4; t++) { uint R = P * 3u; u[t] = (float)(R >> 8); P = R & 0xFFu; }
        _Pragma("unroll") for (uint j = 0; j < 16; j++)
            T[j * 256 + lid] = tr[0] * xb[j] + tr[1] * xb[16 + j] + tr[2] * xb[32 + j] + tr[3] * xb[48 + j] + tr[4] * xb[64 + j];
        _Pragma("unroll") for (uint j = 0; j < 8; j++)
            T[(16 + j) * 256 + lid] = tr[0] * xb[80 + j] + tr[1] * xb[88 + j] + tr[2] * xb[96 + j] + tr[3] * xb[104 + j] + tr[4] * xb[112 + j];
        _Pragma("unroll") for (uint h = 0; h < 2; h++)
            T[(24 + h) * 256 + lid] = u[0] * xb[120 + h] + u[1] * xb[122 + h] + u[2] * xb[124 + h] + u[3] * xb[126 + h];
    }
    BARRIER();
    float xs = xsum[b];
    for (uint tile = lid >> 6; tile < ntiles; tile += 4) {
        global const uint* q = w + ((ulong)tile * nb + b) * 448 + (lid & 63);
        uint w0 = q[0], w1 = q[64], w2 = q[128], w3 = q[192], w4 = q[256], w5 = q[320], w6 = q[384];
        float s = LK4(0, w0) + LK4(4, w1) + LK4(8, w2) + LK4(12, w3) + LK4(16, w4) + LK4(20, w5)
                + LK(24, w6, 0) + LK(25, w6, 1);
        part_out[((ulong)b * ntiles + tile) * 64 + (lid & 63)] = d_of(w6) * (s - xs);
    }
}

