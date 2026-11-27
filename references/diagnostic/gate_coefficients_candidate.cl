/* GPL-3.0-only. Lab-only instrumentation of Garlic e8263d9 delta gate math.
 * No deployment bundle. Each group writes the exact intermediates of one
 * coefficient, with the same fast-math/source expressions as delta_step_prism.
 */
typedef unsigned int uint;
#define LID __builtin_amdgcn_workitem_id_x()
#define GID __builtin_amdgcn_workgroup_id_x()
static float exp_(float x){return __builtin_exp2f(x*1.44269504f);}
kernel __attribute__((reqd_work_group_size(64,1,1)))
void gate_coefficients(global const float *alpha,global const float *beta,global const float *A,
 global const float *dt,global float *out) {
    uint i=GID,h=i%32;
    float raw=alpha[i]+dt[h];
    float sp = alpha[i]+dt[h];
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
    float g=A[h]*sp,decay;
    if(g>-0.03125f && g<=0.0f) {
        float poly=__builtin_fmaf(g,1.0f/720.0f,1.0f/120.0f);
        poly=__builtin_fmaf(g,poly,1.0f/24.0f);
        poly=__builtin_fmaf(g,poly,1.0f/6.0f);
        poly=__builtin_fmaf(g,poly,1.0f/2.0f);
        poly=__builtin_fmaf(g,poly,1.0f);
        decay=__builtin_fmaf(g,poly,1.0f);
    } else decay=exp_(g);
    float beta_value=1.0f/(1.0f+exp_(-beta[i]));
    if(!LID){out[i*6]=raw;out[i*6+1]=exp_(raw);out[i*6+2]=sp;out[i*6+3]=g;out[i*6+4]=decay;out[i*6+5]=beta_value;}

}
