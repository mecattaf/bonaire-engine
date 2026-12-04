typedef float float3 __attribute__((ext_vector_type(3)));
__attribute__((reqd_work_group_size(64, 1, 1)))
__kernel void lds96(__global const float *input, __global float *output) {
    volatile __local float3 tile[64];
    const unsigned i = __builtin_amdgcn_workitem_id_x();
    tile[i] = (float3)(input[3*i], input[3*i+1], input[3*i+2]);
    __builtin_amdgcn_s_barrier();
    float3 value = tile[(i + 1) & 63];
    output[3*i] = value.x;
    output[3*i+1] = value.y;
    output[3*i+2] = value.z;
}
