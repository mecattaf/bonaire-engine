// SPDX-License-Identifier: GPL-3.0-only
#pragma once
#include "runtime.h"
extern "C" {
#include "engines/loyal/input_rows.h"
}
#include "simd/dense.h"
#include "simd/rotate.h"
#include "engines/loyal/cold/cold.h"

inline float sigmoid(float x) { return 1.f/(1.f+std::exp(-x)); }
inline float silu(float x) { return x*sigmoid(x); }
inline void softmax(float *p,int n) {
    float peak=*std::max_element(p,p+n), total=0;
    for (int i=0;i<n;++i) total+=(p[i]=std::exp(p[i]-peak));
    for (int i=0;i<n;++i) p[i]/=total;
}
inline float as_float(uint32_t bits) {
    float x;
    memcpy(&x,&bits,4);
    return x;
}
inline float bf(float x) {
    uint32_t bits;
    memcpy(&bits,&x,4);
    return as_float((bits+32767+((bits>>16)&1))&0xffff0000u);
}
inline float sum4(__m128 v) {
    v=_mm_add_ps(v,_mm_movehl_ps(v,v));
    return _mm_cvtss_f32(_mm_add_ss(v,_mm_shuffle_ps(v,v,0x55)));
}
inline float sum8(__m256 v) {
    return sum4(_mm_add_ps(_mm256_castps256_ps128(v),_mm256_extractf128_ps(v,1)));
}
inline float dot(const float *a,const float *b,int n) {
    __m256 lo=_mm256_setzero_ps(),hi=lo;
    for (int j=0;j<n;j+=16) {
        lo=_mm256_add_ps(lo,_mm256_mul_ps(_mm256_loadu_ps(a+j),_mm256_loadu_ps(b+j)));
        hi=_mm256_add_ps(hi,_mm256_mul_ps(_mm256_loadu_ps(a+j+8),_mm256_loadu_ps(b+j+8)));
    }
    return sum8(_mm256_add_ps(lo,hi));
}
inline void norm(const float *x,const float *w,float *out,int n,float offset=1) {
    float r=1/std::sqrt(dot(x,x,n)/n+1e-6f);
    for (int j=0;j<n;++j) out[j]=x[j]*(w[j]+offset)*r;
}
inline void rotate(float *x, int width,const float *signs) {
    pups_simd::rotate(x,width,signs);
}

// Unsigned bytes with zero point 127, 128-element FP16 scales. Reproduce
// the donor's BF16 rounding at the projection input. No int8 activations.
inline __m128 four(__m128i q,__m128 d) {
    __m128 x=_mm_mul_ps(_mm_cvtepi32_ps(_mm_sub_epi32(_mm_cvtepu8_epi32(q),_mm_set1_epi32(127))),d);
    __m128i b=_mm_castps_si128(x);
    __m128i odd=_mm_and_si128(_mm_srli_epi32(b,16),_mm_set1_epi32(1));
    return _mm_castsi128_ps(_mm_and_si128(_mm_add_epi32(b,_mm_add_epi32(odd,_mm_set1_epi32(32767))),
                                           _mm_set1_epi32(-65536)));
}
inline void unpack(const uint8_t *q,const uint16_t *s,float *out,int width) {
    for (int j=0;j<width;j+=128) {
        __m128 d=_mm_set1_ps(std::max(_cvtsh_ss(s[j/128]),1e-8f));
        for (int k=j;k<j+128;k+=16) {
            auto a=_mm_loadu_si128((const __m128i *)(q+k));
            _mm_storeu_ps(out+k,   four(a,d));
            _mm_storeu_ps(out+k+4, four(_mm_srli_si128(a,4),d));
            _mm_storeu_ps(out+k+8, four(_mm_srli_si128(a,8),d));
            _mm_storeu_ps(out+k+12,four(_mm_srli_si128(a,12),d));
        }
    }
}

struct Matrix {
    int rows, width;
    const uint8_t *q;
    const uint16_t *s;
    const float *f;
    const int64_t *ids;
};

#ifdef PUPS_FIRST_TOUCH_LAB
#if !defined(PUPS_LAYER_LAB) || !defined(PUPS_LAB) || defined(PUPS_LAYER_CANDIDATE)
#error cold first-touch experiment requires a private layer link
#endif
// Only the verified cold reader may fill these bytes. A failed or partial
// load throws before the buffer is returned or any matrix points into it.
class ColdBytes {
    std::unique_ptr<uint8_t[]> ptr;
    size_t count;
public:
    explicit ColdBytes(size_t n):ptr(new uint8_t[n]),count(n) {}
    size_t size() const { return count; }
    uint8_t *data() const { return ptr.get(); }
};
#else
using ColdBytes = Bytes;
#endif

inline ColdBytes cold(Gate &g,const string &path,loyal_cold_id id,size_t bytes) {
    g.check();
    ColdBytes buf(bytes);
    require(!loyal_cold_load(path.c_str(),id,buf.data(),buf.size(),4,Gate::cancelled,&g),
            "cold input verification failed");
    g.check();
    return buf;
}

struct Weights {
    ColdBytes shared, small, head;
    Bytes hashes;
    File inputs;
    std::unique_ptr<loyal_input_rows> rows=std::make_unique<loyal_input_rows>();
    std::map<string,Matrix> tensors;
    std::vector<Row> expanded;
    Workers &pool;
    Weights(Workers &p,const string &source,const string &cache):
        shared(cold(p.gate,source+"/shared.safetensors",LOYAL_COLD_SHARED,1806824480)),
        small(cold(p.gate,source+"/small.safetensors",LOYAL_COLD_SMALL,58710536)),
        head(cold(p.gate,cache+"/emb/head.bin",LOYAL_COLD_HEAD,516505600)),
        hashes(verified(p.gate,cache+"/emb/inputs.sha256",7946240,
            "36710076c3c52cd532bfbf5c78f7599aa5ea65aee3fddcd5a14cfcc3224239b0")),
        inputs(cache+"/emb/inputs.bin",516505600), pool(p) {
        require(!posix_fadvise(inputs.fd,0,0,POSIX_FADV_RANDOM),"input fadvise");
        static const struct { const char *name; int offset,scale,rows,width; } desc[]={
#include "layout.inc"
        };
        for (auto v:desc) {
            p.gate.check();
            Matrix m{v.rows,v.width,nullptr,nullptr,nullptr,nullptr};
            if (v.scale) {
                m.q=shared.data()+v.offset;
                m.s=(const uint16_t *)(shared.data()+v.scale);
            } else if (strstr(v.name,"ple_embedding.")) {
                m.ids=(const int64_t *)(small.data()+v.offset);
            } else if (v.width>=128) {
                m.s=(const uint16_t *)(small.data()+v.offset);
            } else {
                // Expand only tiny norm, bias, and depthwise filter arrays.
                expanded.emplace_back(v.rows*v.width);
                auto w=(const uint16_t *)(small.data()+v.offset);
                auto &a=expanded.back();
                for (size_t j=0;j<a.size();j++) a[j]=as_float(uint32_t(w[j])<<16);
                m.f=a.data();
            }
            tensors.emplace(v.name,m);
        }
        tensors.emplace("head",Matrix{V,D,head.data()+7946240,(const uint16_t*)head.data(),nullptr,nullptr});
    }
    void embed(unsigned id,float *out) const {
        require(id<V,"input id");
        alignas(32) uint8_t buf[2080];
        require(!loyal_input_row(rows.get(),inputs.fd,hashes.data(),id,buf),"input row or checksum");
        unpack(buf+32,(const uint16_t*)buf,out,D);
        for (int i=1;i<4;i++) memcpy(out+i*D,out,D*sizeof(float));
    }
    const float *param(const string &name) const {
        auto f=tensors.at(name).f;
        require(f,"expected small parameter");
        return f;
    }
    const int64_t *ids(const string &name) const {
        auto ptr=tensors.at("layers.1.ple.ple_embedding."+name).ids;
        require(ptr,"expected ngram vector");
        return ptr;
    }
    Row project(const string &prefix,const Row &x,int n,int skip=0) {
        auto m=tensors.at(prefix+".weight");
        return project(m,x.data(),x.size(),n,skip);
    }
    Row project(Matrix m,const float *x,size_t length,int n,int skip=0) {
        require(n>=1 && n<=B && _MM_GET_ROUNDING_MODE()==_MM_ROUND_NEAREST
                && m.s && m.width%128==0 && m.width<=H && length==size_t(m.width*n)
                && skip>=0 && skip<m.rows,"matrix shape");
        Row out(n*m.rows);
        pool.run(m.rows-skip,n>8?8:32,[&](int a,int b) {
            alignas(64) float row[H];
            pups_simd::dense(m.q,m.s,x,out.data(),m.rows,m.width,a+skip,b+skip,n,row);
        });
        return out;
    }
};
