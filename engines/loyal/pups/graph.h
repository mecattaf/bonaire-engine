// SPDX-License-Identifier: GPL-3.0-only
// Pinned LoyalAI v2 text graph. Equations follow the Qwen4-MoE Transformers
// donor cited by references/loyal_trace.py. One unpadded sequence per run.
#pragma once
#include "experts.h"
#include "engines/loyal/storage/records.h"

struct Conv {
    int dilation, next=0;
    Row history;
    explicit Conv(int d=1):dilation(d),history(3*d*H) {}
    void apply(Row &data,const float *filter) {
        // The oldest tap expires immediately after this channel uses it.
        // Store unfiltered inputs in a ring. No chunk-sized tail allocation.
        const int length=3*dilation;
        for (size_t t=0;t<data.size();t+=H) {
            float *old=history.data()+next*H;
            const float *prev=history.data()+((next+2*dilation)%length)*H;
            const float *mid=history.data()+((next+dilation)%length)*H;
            for (int j=0;j<H;j++) {
                float x=data[t+j], sum=0;
                sum+=x*filter[j*4+3];
                sum+=prev[j]*filter[j*4+2];
                sum+=mid[j]*filter[j*4+1];
                sum+=old[j]*filter[j*4];
                old[j]=x;
                data[t+j]=silu(sum);
            }
            next=(next+1)%length;
        }
    }
};

struct Engram {
    Storage pages;
    Conv conv{3};
    static constexpr int eos=248044;
    loyal_history history=LOYAL_HISTORY_INIT;
    explicit Engram(Gate &g,const string &dir,int depth,loyal_io_mode mode):
        pages(g,dir,true,depth,mode) {
        require(!loyal_storage_enable_row_cache(pages.ptr.get()),"Engram row cache");
    }

#ifdef PUPS_SWEEP_LAB
#if !defined(PUPS_LAYER_LAB) || !defined(PUPS_LAB) || !defined(PUPS_TILE_LAB) || \
    !defined(PUPS_GROUP_LAB) || defined(PUPS_VERIFY_LAB)
#error known-prompt sweep requires its own CPU test link
#endif
    Bytes gather(const int *ids,int count) {
        require(count>0 && count<=LOYAL_INDEX_CONTEXT,"known prompt sweep");
        std::vector<uint32_t> input(ids,ids+count);
        Bytes packets(input.size()*LOYAL_PACKET_BYTES);
        require(!loyal_sweep(pages.ptr.get(),&history,input.data(),input.size(),packets.data()),
                "prompt packet sweep");
        return packets;
    }
#endif
    Row fetch(const std::vector<int> &tokens) {
        std::vector<uint32_t> ids(tokens.begin(),tokens.end());
        Bytes packets(ids.size()*LOYAL_PACKET_BYTES);
        require(!loyal_records(pages.ptr.get(),&history,ids.data(),ids.size(),packets.data()),
                "engram history or page read");
#ifdef PUPS_SWEEP_LAB
        return unpack(packets.data(),tokens.size());
    }
    static Row unpack(const uint8_t *packets,size_t count) {
        require(count && count<=B,"sweep packet count");
        Row out(count*D);
        for (size_t i=0;i<count*16;i++) {
            auto p=packets+32*i;
#else
        Row out(tokens.size()*D);
        for (size_t i=0;i<tokens.size()*16;i++) {
            auto p=packets.data()+32*i;
#endif
            float scale=std::max(_cvtsh_ss(((const uint16_t*)p)[14]),1e-8f);
            constexpr int div[5]={1,3,9,27,81};
            for (int j=0;j<128;j++) {
                int at=p[27]+j;
                int digit=p[at/5]/div[at%5]%3;
                out[i*128+j]=bf((digit-1)*scale);
            }
        }
        return out;
    }
    void add(Weights &w,Row &x,const Row &emb,int n) {
        const string p="layers.1.ple.";
        Row key=w.project(p+"key_proj",emb,n),value=w.project(p+"value_proj",emb,n);
        auto *wk=w.param(p+"norm_key.weight"), *wq=w.param(p+"norm_query.weight"),
             *wc=w.param(p+"norm_conv.weight");
        Row z(n*H);
        for (int t=0;t<n;t++) for (int h=0;h<4;h++) {
            int off=t*H+h*D;
            float q[D];
            float *k=key.data()+off;
            norm(k,wk+h*D,k,D);
            norm(x.data()+off,wq+h*D,q,D);
            float a=dot(k,q,D)/std::sqrt(float(D));
            float gate=sigmoid(a==0?0:std::copysign(std::sqrt(std::max(std::abs(a),1e-6f)),a));
            for (int j=0;j<D;j++) k[j]=gate*value[t*D+j];
            norm(k,wc+h*D,z.data()+off,D);
        }
        conv.apply(z,w.param(p+"conv1d.weight"));
        for (size_t i=0;i<x.size();i++) x[i]+=key[i]+z[i];
    }
};

struct Mix {
    Row blend, inject;
    Mix(Weights &w,const string &p,const float *x,int n,bool last=false):blend(n*D) {
        auto *weight=w.param(p+"hc_norm.weight");
        Row h(n*H);
        for (int t=0;t<n*4;t++) norm(x+t*D,weight+(t%4)*D,h.data()+t*D,D);
        Row down=w.project(p+"input_mix_weight_down",h,n);
#if defined(PUPS_LAB) && defined(PUPS_MIXER_LAB)
        if (last) mixer_lab::project(true,h,down);
#endif
        for (auto &v:down) v=silu(v*.25f);
        Row up=w.project(p+"input_mix_weight_up",down,n);
#if defined(PUPS_LAB) && defined(PUPS_MIXER_LAB)
        if (last) mixer_lab::project(false,down,up);
#endif
        for (int i=0;i<n*H;i++) blend[(i/H)*D+i%D]+=sigmoid(up[i])*h[i]*.25f;
        if (!last) {
            inject=w.project(p+"block_inject_weight",h,n);
            for (auto &v:inject) v=2*sigmoid(v*.25f);
        }
    }
    void add(Row &x,const Row &y) const {
        for (size_t i=0;i<x.size();i++) x[i]+=inject[i/D]*y[(i/H)*D+i%D];
    }
};

struct Delta {
    Conv conv;
    Row state=Row(32*128*128);
    Row run(Weights &w,const string &p,const Row &h,int n) {
        Row qkv=w.project(p+"in_proj_qkv",h,n);
        conv.apply(qkv,w.param(p+"conv1d.weight"));
        Row a=w.project(p+"in_proj_a",h,n),b=w.project(p+"in_proj_b",h,n),
            z=w.project(p+"in_proj_z",h,n);
        auto *bias=w.param(p+"dt_bias"), *log=w.param(p+"A_log"), *wn=w.param(p+"norm.weight");
        w.pool.run(32,1,[&](int from,int to) {
            for (int head=from;head<to;head++) {
                auto *s=state.data()+head*128*128;
                for (int t=0;t<n;t++) {
                    int i=t*32+head;
                    const float *q0=qkv.data()+t*H+(head/2)*128,*k0=q0+2048,
                                *v=qkv.data()+t*H+4096+head*128;
                    float q[128],k[128],diff[128]{},y[128]{};
                    float qn=std::sqrt(dot(q0,q0,128)+1e-6f),kn=std::sqrt(dot(k0,k0,128)+1e-6f);
                    for (int j=0;j<128;j++) {
                        q[j]=q0[j]/qn/std::sqrt(128.f);
                        k[j]=k0[j]/kn;
                    }
                    float x=a[i]+bias[head];
                    float soft=std::max(x,0.f)+std::log1p(std::exp(-std::abs(x)));
                    float decay=std::exp(-std::exp(log[head])*soft), beta=sigmoid(b[i]);
                    for (int row=0;row<128;row++) {
                        auto *r=s+row*128;
                        for (int j=0;j<128;j++) {
                            r[j]*=decay;
                            diff[j]+=r[j]*k[row];
                        }
                    }
                    for (int j=0;j<128;j++) diff[j]=(v[j]-diff[j])*beta;
                    for (int row=0;row<128;row++) {
                        auto *r=s+row*128;
                        for (int j=0;j<128;j++) {
                            r[j]+=k[row]*diff[j];
                            y[j]+=r[j]*q[row];
                        }
                    }
                    norm(y,wn,y,128,0);
                    for (int j=0;j<128;j++) z[i*128+j]=y[j]*sigmoid(z[i*128+j]);
                }
            }
        });
        return w.project(p+"out_proj",z,n);
    }
};

struct Attention {
    loyal_index index{};
    std::vector<uint16_t> kv=std::vector<uint16_t>(LOYAL_INDEX_CONTEXT*1024);

    static void rope(float *x,const float *c,const float *s) {
        for (int j=0;j<32;j++) {
            float a=x[j], b=x[j+32];
            x[j]=a*c[j]-b*s[j];
            x[j+32]=a*s[j]+b*c[j];
        }
    }
    Row run(Weights &w,const string &p,const Row &h,int n,int start) {
        Row q=w.project(p+"q_proj",h,n),k=w.project(p+"k_proj",h,n),
            v=w.project(p+"v_proj",h,n);
#if defined(PUPS_LAB) && defined(PUPS_DSH_LORA)
        dsh_project(w.pool,p+"q_proj",h,q,n);
        dsh_project(w.pool,p+"k_proj",h,k,n);
        dsh_project(w.pool,p+"v_proj",h,v,n);
#endif
        Row index_qk=w.project(p+"indexer.index_qk_proj",h,n,
                               start+n<=LOYAL_INDEX_MAX_IDS?512:0);
        const float *qn=w.param(p+"q_norm.weight"), *kn=w.param(p+"k_norm.weight"),
                    *iq=w.param(p+"indexer.q_layernorm.weight"),*ik=w.param(p+"indexer.k_layernorm.weight");
        std::vector<uint16_t> selected(n*LOYAL_INDEX_MAX_IDS);
        int counts[B];
        for (int t=0;t<n;t++) {
            w.pool.gate.check();
            int pos=start+t;
            counts[t]=loyal_index_append(&index,pos,index_qk.data()+t*640,iq,ik,
                                         selected.data()+t*LOYAL_INDEX_MAX_IDS);
            require(counts[t]>0,"index selection");
            float c[32],s[32];
            for (int j=0;j<32;j++) {
                float angle=pos*std::pow(1e7f,-j/32.f);
                c[j]=std::cos(angle); s[j]=std::sin(angle);
            }
            for (int j=0;j<16;j++) {
                auto *r=q.data()+t*H+j*512;
                norm(r,qn,r,256);
                rope(r,c,s);
            }
            for (int j=0;j<2;j++) {
                auto *r=k.data()+t*512+j*256;
                norm(r,kn,r,256);
                rope(r,c,s);
            }
            for (int j=0;j<512;j++) {
                kv[pos*1024+j]=_cvtss_sh(k[t*512+j],0);
                kv[pos*1024+512+j]=_cvtss_sh(v[t*512+j],0);
            }
        }
        Row out(n*4096);
        w.pool.run(n*16,1,[&](int a,int b) {
            for (int i=a;i<b;i++) {
                int t=i/16, offset=(i%16)/8*256;
                const auto *ids=selected.data()+t*LOYAL_INDEX_MAX_IDS;
                int count=counts[t];
                auto *query=q.data()+i*512;
                auto *y=out.data()+i*256;
                float scores[LOYAL_INDEX_MAX_IDS];
                for (int j=0;j<count;j++) {
                    auto *key=kv.data()+ids[j]*1024+offset;
                    __m256 sum=_mm256_setzero_ps();
                    for (int u=0;u<256;u+=8) {
                        auto d=_mm256_cvtph_ps(_mm_loadu_si128((const __m128i*)(key+u)));
                        sum=_mm256_add_ps(sum,_mm256_mul_ps(d,_mm256_loadu_ps(query+u)));
                    }
                    scores[j]=sum8(sum)/16;
                }
                softmax(scores,count);
                for (int j=0;j<count;j++) {
                    auto *value=kv.data()+ids[j]*1024+offset+512;
                    auto scale=_mm256_set1_ps(scores[j]);
                    for (int u=0;u<256;u+=8) {
                        auto d=_mm256_cvtph_ps(_mm_loadu_si128((const __m128i*)(value+u)));
                        _mm256_storeu_ps(y+u,_mm256_add_ps(_mm256_loadu_ps(y+u),_mm256_mul_ps(d,scale)));
                    }
                }
                for (int u=0;u<256;u++) y[u]*=sigmoid(query[256+u]);
            }
        });
#if defined(PUPS_LAB) && defined(PUPS_DSH_LORA)
        Row projected=w.project(p+"o_proj",out,n);
        dsh_project(w.pool,p+"o_proj",out,projected,n);
        return projected;
#else
        return w.project(p+"o_proj",out,n);
#endif
    }
};
