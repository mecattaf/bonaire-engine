/* SPDX-License-Identifier: GPL-3.0-only */
#define GGML_COMMON_DECL_C
#include "ggml-common.h"
#include <stdio.h>
#include <string.h>
#include <stddef.h>

#define ARGS int,float*,size_t,const void*,size_t,const void*,size_t,int
void ggml_vec_dot_tq1_0_q8_K_generic(ARGS);
void __wrap_ggml_vec_dot_tq1_0_q8_K(ARGS);

static uint32_t state = 27;
static uint32_t next(void) {
    state ^= state << 13;
    state ^= state >> 17;
    state ^= state << 5;
    return state;
}

int main(void) {
    extern void ggml_cpu_init(void);
    ggml_cpu_init();
    block_tq1_0 x[68];
    block_q8_K y[68];
    int widths[] = {256,5120,6144,17408};
    for (unsigned t=0; t<4096; ++t) {
        int n = widths[t%4];
        for (int i=0; i<n/256; ++i) {
            for (int j=0; j<52; ++j)
                ((unsigned char*)&x[i])[j] = t<256 ? t : next();
            x[i].d = 0x3000u + next()%4096;
            y[i].d = t%17 ? (int)(next()%255+1)/1000.0f : 0;
            memset(y[i].bsums,0,sizeof(y[i].bsums));
            for (int j=0; j<256; ++j) {
                y[i].qs[j]= !y[i].d ? 0 : t%11==0 ? -128 : t%13==0 ? 127 : (int8_t)next();
                y[i].bsums[j/16]+=y[i].qs[j];
            }
            if (!y[i].d) memset(y[i].bsums,0xa5,sizeof(y[i].bsums));
        }
        float a,b;
        ggml_vec_dot_tq1_0_q8_K_generic(n,&a,0,x,0,y,0,1);
        __wrap_ggml_vec_dot_tq1_0_q8_K(n,&b,0,x,0,y,0,1);
        if (memcmp(&a,&b,sizeof(a))) {
            fprintf(stderr,"case %u: expected %a, received %a\n", t,(double)a,(double)b);
            return 1;
        }
    }
    puts("4096 exact Jaguar TQ1 dot products");
    return 0;
}
