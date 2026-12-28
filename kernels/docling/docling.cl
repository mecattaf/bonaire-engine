/* SPDX-License-Identifier: GPL-3.0-or-later
 * Granite Docling V2 2B, IBM MLX 8-bit model 893a0b60.
 * Semantic reference: Hugging Face Transformers v5.23.0 GraniteDocling
 * (Apache-2.0). Each matrix row has one affine parameter pair per wave.
 * GQA tiles adapt the reduction in ../loyal-graph-index/index.cl.
 * Inputs, strides, counts, token and image positions are checked by the host.
 */
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int uint;
typedef _Float16 f16;
typedef float f2 __attribute__((ext_vector_type(2)));
typedef _Float16 h2 __attribute__((ext_vector_type(2)));
#define K kernel __attribute__((reqd_work_group_size(64,1,1)))
#define I __builtin_amdgcn_workitem_id_x()
#define G __builtin_amdgcn_workgroup_id_x()
#define EX 0x1.715476p+0f
#define XOR(x,bit) __builtin_astype(__builtin_amdgcn_ds_swizzle( \
    __builtin_astype((x), int), 31 | ((bit) << 10)), float)
#define LANE(x,i) __builtin_astype(__builtin_amdgcn_readlane(__builtin_astype((x), int), (i)), float)

static inline float bf(u16 x) {
    return __builtin_astype(((uint)x)<<16,float);
}
static inline float sum64(float x) {
    x+=XOR(x,1); x+=XOR(x,2); x+=XOR(x,4); x+=XOR(x,8); x+=XOR(x,16);
    return LANE(x,0)+LANE(x,32);
}
static inline float max64(float x) {
    x=__builtin_fmaxf(x,XOR(x,1)); x=__builtin_fmaxf(x,XOR(x,2));
    x=__builtin_fmaxf(x,XOR(x,4)); x=__builtin_fmaxf(x,XOR(x,8));
    x=__builtin_fmaxf(x,XOR(x,16));
    return __builtin_fmaxf(LANE(x,0),LANE(x,32));
}

/* One wave consumes a 64-byte group. Columns in all matrices are exact
 * multiples of 64. Accumulate in FP32, retaining the original U32 byte order.
 * During prefill the same dequantized value is shared by up to eight rows. */
#define MAT(name,B) \
K void name(global const u8 *w,global const u16 *s,global const u16 *z, \
            global const float *x,global float *y,uint cols,uint rows,uint count) { \
    float accum[B]={0}; \
    uint base=G*(cols/64); \
    for(uint b=0;b<cols/64;b++){ \
        uint k=base+b; \
        float a=(float)w[k*64+I]*bf(s[k])+bf(z[k]); \
        _Pragma("unroll") for(uint i=0;i<B;i++){ \
            if(i<count)accum[i]+=a*x[i*cols+b*64+I]; \
        } \
    } \
    _Pragma("unroll") for(uint i=0;i<B;i++){ \
        float r=sum64(accum[i]); \
        if(I==0 && i<count)y[i*rows+G]=r; \
    } \
}
MAT(doc_linear,1)
MAT(doc_tile,8)

/* Descriptors are pairs (token id, image offset or 0xffffffff). */
K void doc_embed(global const u8 *w,global const u16 *s,global const u16 *z,
                 global const uint *desc,global const float *image,global float *x) {
    uint i=G>>5, b=G&31, pos=desc[2*i+1], tok=desc[2*i];
    uint k=tok*32+b;
    float v=pos==0xffffffffu ? (float)w[k*64+I]*bf(s[k])+bf(z[k])
                              : image[pos*2048+b*64+I];
    x[G*64+I]=12.0f*v;
}

/* One wave per input row. */
K void doc_norm(global const float *x,global const u16 *gamma,global float *h) {
    uint start=G*2048;
    float total=0;
    for(uint j=I;j<2048;j+=64) {
        float a=x[start+j];
        total+=a*a;
    }
    float inv=1.0f/__builtin_sqrtf(sum64(total)*(1.0f/2048)+1e-5f);
    for(uint j=I;j<2048;j+=64)h[start+j]=x[start+j]*inv*bf(gamma[j]);
}

K void doc_add(global float *x,global const float *y,global const uint *desc,
               global const float *image,uint inject) {
    uint i=G>>5,b=G&31,j=64*G+I;
    float a=x[j]+y[j]*0.22f;
    if(inject && desc[2*i+1]!=0xffffffffu)a+=image[desc[2*i+1]*2048+64*b+I];
    x[j]=a;
}

K void doc_silu(global float *g,global const float *up) {
    uint j=G*64+I;
    float a=g[j];
    g[j]=(a/(1.0f+__builtin_exp2f(-a*EX)))*up[j];
}

/* 16 query and four KV heads. Rotation pairs the two halves of each head.
 * The last four waves per token emit KV rows for subsequent steps. */
K void doc_rotate(global float *q,global const float *k,global const float *v,
                  global const float *cs,global f16 *keys,global f16 *values,uint first) {
    uint token=G/20,head=G%20;
    uint j=token*2048+head*128+I;
    float a=cs[(first+token)*128+I],b=cs[(first+token)*128+I+64];
    if(head<16){
        float u=q[j],w=q[j+64];
        q[j]=u*a-w*b; q[j+64]=w*a+u*b;
    }else{
        uint at=token*512+(head-16)*128+I,dst=at+first*512;
        float u=k[at],w=k[at+64];
        keys[dst]=(f16)(u*a-w*b); keys[dst+64]=(f16)(w*a+u*b);
        values[dst]=(f16)v[at]; values[dst+64]=(f16)v[at+64];
    }
}

/* One wave per input row, query head and attended position. n=first+count.
 * Causal masking occurs below, including in the partial tile. */
K void doc_score(global const f2 *q,global const h2 *keys,global float *out,uint n) {
    uint row=G/n,head=row%16,t=G%n;
    f2 u=q[row*64+I];
    f2 w=__builtin_convertvector(keys[(t*4+head/4)*64+I],f2);
    float v=sum64(u.x*w.x+u.y*w.y);
    if(!I)out[G]=v*0.0078125f;
}

K void doc_part(global const float *scores,global const h2 *values,
                global f2 *part,uint first,uint n) {
    uint tiles=(n+63)/64, row=G/tiles, start=(G%tiles)*64;
    uint live=first+row/16+1;
    if(start>=live)return;
    uint len=live-start<64?live-start:64;
    float s=scores[row*n+start+(I<len?I:0)];
    float top=max64(s);
    float p=I<len?__builtin_exp2f((s-top)*EX):0;
    float total=sum64(p);
    f2 acc=(f2)(0.0f);
    _Pragma("unroll 4") for(uint t=0;t<len;t++){
        f2 v=__builtin_convertvector(values[((start+t)*4+(row%16)/4)*64+I],f2);
        acc+=v*LANE(p,t);
    }
    part[G*65+I]=acc;
    if(!I)part[G*65+64]=(f2)(top,total);
}

K void doc_merge(global const f2 *part,global f2 *out,uint first,uint n) {
    uint tiles=(first+G/16+64)/64;
    global const f2 *x=part+G*((n+63)/64)*65;
    float top=x[64].x;
    for(uint t=1;t<tiles;t++)top=__builtin_fmaxf(top,x[t*65+64].x);
    float total=0;
    f2 acc=(f2)(0.0f);
    for(uint t=0;t<tiles;t++){
        f2 stats=x[t*65+64];
        float ratio=__builtin_exp2f((stats.x-top)*EX);
        total+=stats.y*ratio;
        acc+=x[t*65+I]*ratio;
    }
    out[G*64+I]=acc/total;
}
