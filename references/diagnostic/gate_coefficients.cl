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
    float sp=alpha[i]+dt[h],u=exp_(sp);
    float soft=sp>20.0f?sp:__builtin_log2f(1.0f+u)*0.69314718f;
    float g=A[h]*soft,decay=exp_(g),b=1.0f/(1.0f+exp_(-beta[i]));
    if(!LID){out[i*6]=sp;out[i*6+1]=u;out[i*6+2]=soft;out[i*6+3]=g;out[i*6+4]=decay;out[i*6+5]=b;}
}
