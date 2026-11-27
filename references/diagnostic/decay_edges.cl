/* GPL-3.0-only. Lab-only branch-edge instrumentation.
 * Exact math fragments extracted from deltanet_candidate2.cl; no nativebundle. */
typedef unsigned int uint;
#define LID __builtin_amdgcn_workitem_id_x()
#define GID __builtin_amdgcn_workgroup_id_x()
static float exp_(float x){return __builtin_exp2f(x*1.44269504f);}
kernel __attribute__((reqd_work_group_size(64,1,1)))
void decay_edges(global const float *inputs,global float *out) {
    float sp = inputs[GID*3];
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
    float g=inputs[GID*3+1],decay,decay_delta=0;
    if(g>-0.03125f && g<=0.0f) {
        float poly=__builtin_fmaf(g,1.0f/720.0f,1.0f/120.0f);
        poly=__builtin_fmaf(g,poly,1.0f/24.0f);
        poly=__builtin_fmaf(g,poly,1.0f/6.0f);
        poly=__builtin_fmaf(g,poly,1.0f/2.0f);
        poly=__builtin_fmaf(g,poly,1.0f);
        decay=1.0f;decay_delta=g*poly;
    } else decay=exp_(g);
    float prior=inputs[GID*3+2];
    if(!LID){out[GID*3]=sp;out[GID*3+1]=__builtin_fmaf(prior,decay_delta,prior*decay);out[GID*3+2]=decay_delta;}
}
