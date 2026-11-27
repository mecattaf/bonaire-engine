/* SPDX-License-Identifier: GPL-3.0-only
 * Garlic e8263d9 qwen35.cl conv/delta kernel donor. Preserve original
 * register-resident state schedule; adapt only names and Prism L2 semantics.
 * Stable tail-softplus and near-one expm1/FMA avoid long-state decay bias.
 * Original normalized inputs and FP32 state are required. No extra quantization.
 */
typedef unsigned int uint;
typedef unsigned long ulong;
#define LID __builtin_amdgcn_workitem_id_x()
#define GID __builtin_amdgcn_workgroup_id_x()
#define BARRIER() do { __builtin_amdgcn_fence(__ATOMIC_RELEASE,"workgroup"); \
  __builtin_amdgcn_s_barrier(); __builtin_amdgcn_fence(__ATOMIC_ACQUIRE,"workgroup"); } while(0)
static float rsq(float x) {return __builtin_amdgcn_rsqf(x);}
static float exp_(float x) {return __builtin_exp2f(x*1.44269504f);}
#define DK 128
#define DV 128

// Causal conv over the n channels of q, k, v: y = w0 s0 + w1 s1 + w2 s2 + w3 x, then SiLU; the state keeps the
// last 3 inputs per channel. w: [n][4]; state: [n][3] (zero at the start of a conversation).
kernel __attribute__((reqd_work_group_size(256, 1, 1)))
void conv_silu_prism(global float* x, global const float* w, global float* state, uint n) {
    uint c = GID * 256 + LID;
    if (c >= n) return;
    global float* s = state + 3 * (ulong)c;
    global const float* wc = w + 4 * (ulong)c;
    float s0 = s[0], s1 = s[1], s2 = s[2], v = x[c];
    float y = wc[0] * s0 + wc[1] * s1 + wc[2] * s2 + wc[3] * v;
    s[0] = s1;
    s[1] = s2;
    s[2] = v;
    x[c] = y / (1.0f + exp_(-y));
}

// One group of 256 threads per value head. Thread t: state column v = t & 127, key rows 64 side .. 64 side + 63
// (side = t >> 7), held in registers between the two passes. S: [n_vh][DK][DV], DV contiguous (coalesced).
kernel __attribute__((reqd_work_group_size(256, 1, 1)))
void delta_step_prism(global const float* x, global const float* A, global const float* dt_bias, global float* S_all,
                global const float* gw, global float* out, uint n_kh, uint n_vh, float eps) {
    local float qs[DK], ks[DK];
    local float red[256];
    uint h = GID, t = LID, kh = h / (n_vh / n_kh);
    uint kd = n_kh * DK, vd = n_vh * DV;
    global const float* vin = x + 2 * kd + h * DV;
    global const float* z = x + 2 * kd + vd + h * DV;
    float b = x[2 * kd + 2 * vd + h], a = x[2 * kd + 2 * vd + n_vh + h];

    // l2-normalise q (threads 0..127) and k (threads 128..255)
    float val = t < DK ? x[kh * DK + t] : x[kd + kh * DK + (t - DK)];
    red[t] = val * val;
    BARRIER();
    for (uint s = 64; s > 0; s >>= 1) {
        if ((t & 127) < s) red[t] += red[t + s];
        BARRIER();
    }
    float nrm = 1.0f / __builtin_fmaxf(__builtin_sqrtf(red[t & 128]), eps);
    if (t < DK) qs[t] = val * nrm * 0.08838834764831845f;     // 1 / sqrt(128)
    else ks[t - DK] = val * nrm;
    BARRIER();

    float beta = 1.0f / (1.0f + exp_(-b));
    /* log1p tail: six alternating terms, remainder <5.33e-10 for u<1/16. */
    float sp = a + dt_bias[h];
    if(sp<=20.0f) {
        float u=exp_(sp);
        if(u<0.0625f) {
            float poly=__builtin_fmaf(u,-1.0f/6.0f,1.0f/5.0f);
            poly=__builtin_fmaf(u,poly,-1.0f/4.0f);
            poly=__builtin_fmaf(u,poly,1.0f/3.0f);
            poly=__builtin_fmaf(u,poly,-1.0f/2.0f);
            sp=u*__builtin_fmaf(u,poly,1.0f);
        } else sp=__builtin_log2f(1.0f+u)*0.69314718f;
    }
    /* Carry expm1 separately near one. FMA avoids rounding 1+expm1
     * before multiplying the existing FP32 state. No extra state storage. */
    float g=A[h]*sp,decay,decay_delta=0;
    if(g>-0.03125f && g<=0.0f) {
        float poly=__builtin_fmaf(g,1.0f/720.0f,1.0f/120.0f);
        poly=__builtin_fmaf(g,poly,1.0f/24.0f);
        poly=__builtin_fmaf(g,poly,1.0f/6.0f);
        poly=__builtin_fmaf(g,poly,1.0f/2.0f);
        poly=__builtin_fmaf(g,poly,1.0f);
        decay=1.0f;decay_delta=g*poly;
    } else decay=exp_(g);


    uint vi = t & 127, k0 = (t >> 7) * 64;
    global float* S = S_all + (ulong)h * DK * DV + (ulong)k0 * DV + vi;
    float st[64];
    float kv = 0.0f;
#pragma unroll
    for (uint i = 0; i < 64; i++) {
        float prior=S[(ulong)i * DV];
        st[i] = __builtin_fmaf(prior,decay_delta,prior*decay);
        kv += st[i] * ks[k0 + i];
    }
    red[t] = kv;
    BARRIER();
    float delta = (vin[vi] - (red[vi] + red[vi + 128])) * beta;
    BARRIER();
    float o = 0.0f;
#pragma unroll
    for (uint i = 0; i < 64; i++) {
        st[i] += ks[k0 + i] * delta;
        S[(ulong)i * DV] = st[i];
        o += st[i] * qs[k0 + i];
    }
    red[t] = o;
    BARRIER();
    o = red[vi] + red[vi + 128];
    BARRIER();

    // gated RMS norm over the head's 128 outputs (threads 0..127)
    red[t] = t < DV ? o * o : 0.0f;
    BARRIER();
    for (uint s = 64; s > 0; s >>= 1) {
        if (t < s) red[t] += red[t + s];
        BARRIER();
    }
    if (t < DV) {
        float r = rsq(red[0] / (float)DV + eps), zz = z[t];
        out[h * DV + t] = o * r * gw[t] * (zz / (1.0f + exp_(-zz)));
    }
}

