/* SPDX-License-Identifier: MIT
 * Standalone text-only table oracle from PrismML-Eng/llama.cpp43f31f4
 * ggml/src/ggml-cpu/ops.cpp: rope_yarn + ggml_mrope_cache_init.
 * Text has equal T/H/W/E positions, freq_scale1, ext_factor0, mscale1,
 * no freq factors and n_dims64. Shared frequency progression therefore
 * reduces exactly to this loop, retaining powf/cosf/sinf and F32 products.
 * See LICENSE.llama.cpp and PROVENANCE.md in this directory.
 */
#include <math.h>
#include <stdint.h>
void prism_qwen35_text_rope(float *out,uint32_t first,uint32_t count,float freq_base) {
    const float theta_scale=powf(freq_base,-2.0f/64.0f);
    for(uint32_t pos=0;pos<count;++pos) {
        float theta=(float)(first+pos);
        for(uint32_t pair=0;pair<32;++pair) {
            out[((uint64_t)pos*32+pair)*2]=cosf(theta);
            out[((uint64_t)pos*32+pair)*2+1]=sinf(theta);
            theta*=theta_scale;
        }
    }
}
