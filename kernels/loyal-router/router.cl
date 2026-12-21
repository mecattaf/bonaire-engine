/* SPDX-License-Identifier: GPL-3.0-or-later
 * One token, 256 experts. Integer order preserves subnormals under fast math.
 * Both zero encodings tie. Non-finite values sort first and poison the route.
 */
typedef unsigned int uint;
#define BARRIER() do { \
    __builtin_amdgcn_fence(__ATOMIC_RELEASE, "workgroup"); \
    __builtin_amdgcn_s_barrier(); \
    __builtin_amdgcn_fence(__ATOMIC_ACQUIRE, "workgroup"); \
} while (0)

kernel __attribute__((reqd_work_group_size(256,1,1)))
void loyal_router(global const uint *logit_bits, global uint *ids,
                  global float *weights, global uint *valid) {
    local uint keys[256], winners[8], bits[8];
    local float exps[8];
    uint i = __builtin_amdgcn_workitem_id_x();
    uint raw = logit_bits[i], mag = raw & 0x7fffffffu;
    uint key = 0x80000000u + (raw >> 31 ? -mag : mag);
    if (mag >= 0x7f800000u) key = 0xffffffffu;
    keys[i] = key;
    BARRIER();

    /* Each surviving lane owns a unique rank. Stop at eight superior IDs. */
    uint rank = 0;
    _Pragma("unroll 1") for (uint j = 0; j < 256 && rank < 8; ++j) {
        uint other = keys[j];
        rank += (other > key) | ((other == key) & (j < i));
    }
    if (rank < 8) {
        winners[rank] = i;
        bits[rank] = raw;
    }
    BARRIER();

    uint ok = (bits[0] & 0x7fffffffu) < 0x7f800000u;
    if (i < 8 && ok) {
        float delta = __builtin_astype(bits[i], float) - __builtin_astype(bits[0], float);
        exps[i] = __builtin_exp2f(__builtin_fmaxf(-104.0f, delta) * 0x1.715476p+0f);
    }
    BARRIER();
    if (i < 8) {
        float sum = 0.0f;
        if (ok) {
            _Pragma("unroll") for (uint j = 0; j < 8; ++j) sum += exps[j];
        }
        ids[i] = ok ? winners[i] : 0xffffffffu;
        weights[i] = ok ? exps[i] / sum : 0.0f;
    }
    if (i == 0) *valid = ok;
}
