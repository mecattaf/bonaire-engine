/* SPDX-License-Identifier: GPL-3.0-only
 * Explicitly approximate shadow experiments only. The caller compacts
 * surviving IDs in original rank order and supplies their coefficients.
 */
typedef unsigned int uint;
kernel __attribute__((reqd_work_group_size(256,1,1)))
void qwen4_mix_subset(global const float *down, global const float *weights,
                      global float *out, uint count) {
    uint i = __builtin_amdgcn_workgroup_id_x() * 256 + __builtin_amdgcn_workitem_id_x();
    float sum = 0.0f;
    for (uint j = 0; j < count; ++j) sum += down[j*2048+i] * weights[j];
    out[i] = sum;
}
