/* SPDX-License-Identifier: GPL-3.0-or-later
 * Granite Vision 5.0 4B. Direct Q4_K / Q6_K decoders from ../kquant/direct.cl
 * (ggml-quants.c, MIT). Only dequantize in registers. Eight prompt rows
 * share a read. Rotation uses adjacent pairs as in the released GGUF.
 */
typedef unsigned int uint;
typedef unsigned long ulong;
typedef unsigned char uchar;
typedef signed char schar;
typedef _Float16 half_t;
#define LID __builtin_amdgcn_workitem_id_x()
#define GID __builtin_amdgcn_workgroup_id_x()
static float q4k_at(global const uchar *block,uint at) {
    uint group=at>>5;
    global const uchar *sc=block+4;
    uint scale,minimum;
    if(group<4){scale=sc[group]&63;minimum=sc[group+4]&63;}
    else{scale=(sc[group+4]&15)|((sc[group-4]>>6)<<4);minimum=(sc[group+4]>>4)|((sc[group]>>6)<<4);}
    uint byte=block[16+(at>>6)*32+(at&31)];
    uint quant=(at&32)?byte>>4:byte&15;
    float d=(float)((global const half_t*)block)[0];
    float m=(float)((global const half_t*)block)[1];
    return d*(float)scale*(float)quant-m*(float)minimum;
}

static float q6k_at(global const uchar *block,uint at) {
    uint group=at>>7,quarter=(at&127)>>5,lane=at&31;
    uint low=block[group*64+lane+((quarter&1)?32:0)];
    low=quarter<2?low&15:low>>4;
    uint high=(block[128+group*32+lane]>>(2*quarter))&3;
    int quant=(int)(low|(high<<4))-32;
    int scale=((global const schar*)(block+192))[at>>4];
    float d=(float)(*(global const half_t*)(block+208));
    return d*(float)scale*(float)quant;
}

#define EX 0x1.715476p+0f
#define XOR(x,bit) __builtin_astype(__builtin_amdgcn_ds_swizzle( \
    __builtin_astype((x), int), 31 | ((bit) << 10)), float)
#define LANE(x,i) __builtin_astype(__builtin_amdgcn_readlane(__builtin_astype((x), int), (i)), float)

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


#define K kernel __attribute__((reqd_work_group_size(64,1,1)))
#define I LID
#define G GID

#define MM(name,bytes,decode,B) \
K void name(global const uchar *w,global const float *x,global float *y, \
            uint cols,uint rows,uint count) { \
    float accum[B]={0}; \
    for(uint b=0;b<cols/256;b++) { \
        global const uchar *p=w+(G*(cols/256)+b)*bytes; \
        _Pragma("unroll") for(uint j=0;j<4;j++) { \
            uint k=I+j*64;float weight=decode(p,k); \
            _Pragma("unroll") for(uint i=0;i<B;i++) \
                if(i<count)accum[i]=__builtin_fmaf(weight,x[i*cols+b*256+k],accum[i]); \
        } \
    } \
    _Pragma("unroll") for(uint i=0;i<B;i++){ \
        float a=sum64(accum[i]);if(!I && i<count)y[i*rows+G]=a; \
    } \
}
MM(vision_q4,144,q4k_at,1)
MM(vision_q6,210,q6k_at,1)
MM(vision_q4_rows,144,q4k_at,8)
MM(vision_q6_rows,210,q6k_at,8)

K void vision_embed(global const uchar *w,global const uint *desc,global const float *image,global float *x){
    uint i=G/40,b=G%40, pos=desc[2*i+1], tok=desc[2*i];
    float v;
    if(pos==0xffffffffu)v=12.0f*q6k_at(w+(tok*10+b/4)*210,(b%4)*64+I);
    else v=image[pos*2560+b*64+I];
    x[G*64+I]=v;
}

K void vision_norm(global const float *x,global const float *gamma,global float *h) {
    uint start=G*2560;
    float total=0;
    for(uint j=I;j<2560;j+=64) {
        float a=x[start+j];
        total+=a*a;
    }
    float inv=1.0f/__builtin_sqrtf(sum64(total)*(1.0f/2560)+1e-5f);
    for(uint j=I;j<2560;j+=64)h[start+j]=x[start+j]*inv*gamma[j];
}

K void vision_add(global float *x,global const float *y,global const uint *desc,
               global const float *image,uint inject) {
    uint i=G/40,b=G%40,j=64*G+I;
    float a=x[j]+y[j]*0.22f;
    if(inject && desc[2*i+1]!=0xffffffffu)a+=image[desc[2*i+1]*2560+64*b+I];
    x[j]=a;
}

K void vision_silu(global float *g,global const float *up) {
    uint j=G*64+I;
    float a=g[j];
    g[j]=(a/(1.0f+__builtin_exp2f(-a*EX)))*up[j];
}

typedef float f2 __attribute__((ext_vector_type(2)));
typedef _Float16 h2 __attribute__((ext_vector_type(2)));
K void vision_rotate(global f2 *q,global const f2 *k,global const f2 *v,
        global const f2 *cs,global h2 *keys,global h2 *values,uint first) {
    uint token=G/24, pair=G%24;
    f2 c=cs[(first+token)*32+I%32];
    if(pair<20){
        uint at=token*1280+pair*64+I;
        f2 u=q[at];
        q[at]=(f2)(u.x*c.x-u.y*c.y,u.y*c.x+u.x*c.y);
    }else{
        uint at=token*256+(pair-20)*64+I,dst=at+first*256;
        f2 u=k[at];
        keys[dst]=__builtin_convertvector((f2)(u.x*c.x-u.y*c.y,u.y*c.x+u.x*c.y),h2);
        values[dst]=__builtin_convertvector(v[at],h2);
    }
}

/* Five query heads share each KV head. One wave accumulates the five
 * partial value vectors while reading the KV tile once. Each cache row has
 * 512 FP16 values. Input and output remain FP32. */
K void vision_part(global const float *q,global const half_t *keys,global const half_t *values,
                   global float *part,uint first,uint tiles) {
    uint row=G/tiles, start=(G%tiles)*64;
    uint live=first+row/8+1;
    if(start>=live)return;
    uint len=live-start<64?live-start:64;
    float acc[5]={0}, total[5]={0},top[5]={-3.4e38f,-3.4e38f,-3.4e38f,-3.4e38f,-3.4e38f};
    float query[5];
    _Pragma("unroll") for(uint h=0;h<5;h++)query[h]=q[(row*5+h)*64+I];
    for(uint i=0;i<len;i++){
        uint at=(start+i)*512+(row%8)*64+I;
        float k=(float)keys[at], v=(float)values[at];
        _Pragma("unroll") for(uint h=0;h<5;h++) {
            float s=sum64(k*query[h])*0.015625f;
            float m=__builtin_fmaxf(top[h],s);
            float a=__builtin_exp2f((top[h]-m)*EX),b=__builtin_exp2f((s-m)*EX);
            total[h]=a*total[h]+b;acc[h]=a*acc[h]+b*v;top[h]=m;
        }
    }
    _Pragma("unroll") for(uint h=0;h<5;h++) {
        uint off=(G*5+h)*66;
        part[off+I]=acc[h];
        if(!I){part[off+64]=top[h];part[off+65]=total[h];}
    }
}
K void vision_merge(global const float *part,global float *out,uint first,uint slots) {
    uint tiles=(first+G/40+64)/64;
    global const float *x=part+((G/5)*slots*5+G%5)*66;
    float top=x[64];
    for(uint t=1;t<tiles;t++)top=__builtin_fmaxf(top,x[t*330+64]);
    float total=0,acc=0;
    for(uint t=0;t<tiles;t++){
        float ratio=__builtin_exp2f((x[t*330+64]-top)*EX);
        total+=x[t*330+65]*ratio;
        acc+=x[t*330+I]*ratio;
    }
    out[G*64+I]=acc/total;
}
