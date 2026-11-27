/* SPDX-License-Identifier: MIT
 * Prism43f31f4 ggml/src/ggml-cpu/ops.cpp raw gate float path, plus an
 * independently compiled C rendering of Garlic's exp2/log2 expressions.
 * Auxiliary drift investigation, not a replacement for the NP64 gate.
 */
#include <math.h>
#include <stdint.h>
void prism_gate_coefficients(const float *alpha,const float *beta,const float *A,const float *dt,float *out,uint32_t n,int donor) {
    for(uint32_t i=0;i<n;++i) {
        uint32_t h=i%32;float sp=alpha[i]+dt[h];
        float u=donor?exp2f(sp*1.44269504f):expf(sp);
        float soft=sp>20.0f?sp:(donor?log2f(1.0f+u)*0.69314718f:logf(1.0f+u));
        float g=A[h]*soft;
        float decay=donor?exp2f(g*1.44269504f):expf(g);
        float b=1.0f/(1.0f+(donor?exp2f(-beta[i]*1.44269504f):expf(-beta[i])));
        out[i*6]=sp;out[i*6+1]=u;out[i*6+2]=soft;out[i*6+3]=g;out[i*6+4]=decay;out[i*6+5]=b;
    }
}
