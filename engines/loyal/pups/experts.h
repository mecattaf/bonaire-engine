// SPDX-License-Identifier: GPL-3.0-only
#pragma once
#include "weights.h"
#include "simd/project.h"
#ifdef PUPS_GROUP_CANDIDATE
#if !defined(PUPS_LAYER_CANDIDATE) || defined(PUPS_LAB) || defined(PUPS_GROUP_LAB) || \
    defined(PUPS_TILE_LAB) || defined(PUPS_RECYCLE_LAB) || defined(PUPS_LAYER_LAB)
#error fixed grouped candidate requires the guarded layer build alone
#endif
#endif
#ifdef PUPS_TILE_LAB
#if !defined(PUPS_LAYER_LAB) || !defined(PUPS_LAB) || defined(PUPS_RECYCLE_LAB) || defined(PUPS_LAYER_CANDIDATE)
#error four-row tiles are for the isolated CPU lab only
#endif
#endif
#if defined(PUPS_TILE_LAB) || defined(PUPS_GROUP_CANDIDATE)
#include "simd/tile.h"
#endif
#include <list>
#ifdef PUPS_EXCHANGE_LAB
#if !defined(PUPS_STAGE_LAB) || defined(PUPS_RECYCLE_LAB) || defined(PUPS_LEGACY_IO)
#error exchanging verified slots requires the separate staging build
#endif
#endif
#ifdef PUPS_GROUP_LAB
#if !defined(PUPS_LAYER_LAB) || !defined(PUPS_LAB) || defined(PUPS_LAYER_CANDIDATE)
#error grouped expert trial needs the isolated layer lab
#endif
#endif
#if defined(PUPS_GROUP_LAB) || defined(PUPS_GROUP_CANDIDATE)
// Stage only the routed sublayer. All recurrent operations, dense products
// and routing decisions remain chronological and at most B positions each.
struct RoutedGroup {
    Row input,prob,shared;
    std::vector<int> ids;
    void append(const Row &x,const std::vector<int> &id,const Row &p,const Row &y) {
        require(x.size()==y.size() && id.size()==p.size() && id.size()*D==x.size()*8 &&
                input.size()+x.size()<=8*B*D,"routed group shape");
        input.insert(input.end(),x.begin(),x.end());
        ids.insert(ids.end(),id.begin(),id.end());
        prob.insert(prob.end(),p.begin(),p.end());
        shared.insert(shared.end(),y.begin(),y.end());
    }
};
#endif

// Host-only. One cache slot owns a complete verified expert. Observe the
// multiplicity of each batched request before admitting it. Keep up to 75%
// for reused slots. The remaining queue absorbs single-use prompt traffic.
class ExpertCache {
    struct Entry {
        int slot=-1;
        bool hot=false;
        std::list<int>::iterator it;
    };
    int limit, protected_limit, used=0;
    std::list<int> recent, hot;
    std::vector<int> free_slots;
    std::array<double,10240> scores{};
    std::array<bool,10240> keep{};
    bool admitting;
    std::vector<Entry> index;
    std::unique_ptr<uint8_t[]> data;
#ifdef PUPS_RECLAIM_LAB
#if !defined(PUPS_TILE_LAB) || !defined(PUPS_GROUP_LAB) || !defined(PUPS_LAB) || \
    defined(PUPS_EXCHANGE_LAB) || defined(PUPS_RECYCLE_LAB) || defined(PUPS_VERIFY_LAB)
#error two-phase capacity requires the single-request tiled CPU test
#endif
    // The original allocation never moves. No prefill record is copied.
    int prompt_limit=0;
    std::unique_ptr<uint8_t[]> supplemental;
    uint8_t *phase_address(int slot) {
        require(slot>=0 && slot<limit,"two-phase index");
        if (prompt_limit && slot>=prompt_limit)
            return supplemental.get()+size_t(slot-prompt_limit)*LOYAL_SLOT_BYTES;
        return data.get()+size_t(slot)*LOYAL_SLOT_BYTES;
    }
#endif
#ifdef PUPS_EXCHANGE_LAB
    // Only the owner thread exchanges pointers. Ownership of the
    // underlying allocations never moves. No cache index can name a
    // buffer still leased by the reader.
    std::vector<uint8_t*> slots_by_address;
#endif
#ifdef PUPS_RECYCLE_LAB
#if !defined(PUPS_LAYER_LAB) || !defined(PUPS_LAB) || defined(PUPS_GROUP_LAB) || defined(PUPS_LAYER_CANDIDATE)
#error recycling experiment requires the private ungrouped layer build
#endif
    // After prefill, these residuals have no surviving FP32 readers.
    // Raw byte access only. The owner is moved once and held to model teardown.
    std::vector<Row> retired;
    std::array<uint8_t*,512> extra{};
    int initial=0;
    uint8_t *address(int slot) {
        require(slot>=0 && slot<limit,"recycled slot range");
        return initial && slot>=initial ? extra.at(slot-initial) : data.get()+size_t(slot)*LOYAL_SLOT_BYTES;
    }
#endif

    void touch(int key,bool reused) {
        Entry &e=index[key];
        auto &src=e.hot?hot:recent;
        e.hot|=reused && protected_limit;
        auto &dst=e.hot?hot:recent;
        dst.splice(dst.end(),src,e.it);
        if (int(hot.size())>protected_limit) {
            index[hot.front()].hot=false;
            recent.splice(recent.end(),hot,hot.begin());
        }
    }
public:
#ifdef PUPS_RECYCLE_LAB
    void recycle(std::vector<Row> &states) {
        require(admitting && !hold_layer && !initial && !states.empty() &&
                states.size()<=256 && limit<=4096,"recycle once after layer prefill");
        initial=limit;
        retired.swap(states);
        for (Row &x:retired) {
            size_t bytes=x.size()*sizeof(float);
            require(bytes>0 && bytes<=B*H*sizeof(float),"retired residual size");
            auto *base=reinterpret_cast<uint8_t*>(x.data());
            for (size_t off=0;limit<4096 && off+LOYAL_SLOT_BYTES<=bytes;off+=LOYAL_SLOT_BYTES) {
                extra.at(limit-initial)=base+off;
                ++limit;
            }
        }
        printf("{\"retired_chunks\":%zu,\"decode_slots\":%d}\n",retired.size(),limit);
    }
#endif
#if defined(PUPS_LAYER_LAB) || defined(PUPS_LAYER_CANDIDATE)
#if defined(PUPS_LAYER_LAB) != defined(PUPS_LAB) || (defined(PUPS_LAYER_CANDIDATE) && defined(PUPS_LAB))
#error keep mock and guarded layer builds separate
#endif
    // Keep active-layer records until the last chronological chunk. Its
    // normal score trim must run before the next layer uses the same slack.
    bool hold_layer=false;
#ifdef PUPS_RECLAIM_LAB
    void resume(Gate &g,int target) {
        require(admitting && !hold_layer && !prompt_limit && limit<=target && target<=4096,
                "two-phase transition");
        g.budget();
        const uint64_t bytes=uint64_t(target-limit)*LOYAL_SLOT_BYTES;
        require(g.available>=432*MiB+bytes,"growth budget");
        std::unique_ptr<uint8_t[]> next(bytes ? new uint8_t[bytes] : nullptr);
        g.budget();
        // The separate slab is lazy. Reserve its untouched pages again
        // against the lowest observed budget before exposing any slot.
        if (getenv("PUPS_RECLAIM_PRESSURE")) g.available=432*MiB+bytes-1;
        if (g.available<432*MiB+bytes) g.stop=true;
        g.check();
        supplemental=std::move(next);
        prompt_limit=limit;
        limit=target;
        printf("{\"prefill_slots\":%d,\"feedback_slots\":%d,\"new_bytes\":%llu}\n",
               prompt_limit,limit,(unsigned long long)bytes);
    }
#endif
#ifdef PUPS_RELEASE_LAB
#if !defined(PUPS_LAYER_LAB) || !defined(PUPS_VERIFY_LAB)
#error reserve release needs the isolated serial suffix driver
#endif
    // Future jobs may append at most one chronological chunk at a time.
    // No new layer sweep is legal after this transition.
    bool suffix_only=false;
    void release_layer() {
        require(!suffix_only && admitting && !hold_layer,"layer transition");
        suffix_only=true;
    }
#endif
#endif
    ExpertCache(int slots,int mode):limit(slots),protected_limit(mode==1?slots*3/4:0),admitting(mode==2),
        index(40*256),data(new uint8_t[size_t(slots)*LOYAL_SLOT_BYTES]) {
#ifdef PUPS_EXCHANGE_LAB
        slots_by_address.reserve(slots);
        for (int i=0;i<slots;i++) slots_by_address.push_back(data.get()+size_t(i)*LOYAL_SLOT_BYTES);
#endif
    }
#ifdef PUPS_PROFILE_LAB
    // At most 15 completed branches of 63 feedback positions each.
    std::array<uint16_t,10240> prior{};
    unsigned observed=0;
    bool collecting=false;
    void seed_feedback() {
        require(admitting && !collecting,"cache profile phase");
        if (!observed) return;
        double half=std::min(32.,std::max(4.,1.5*limit/320.));
        double denom=observed*(1.-std::pow(.5,1./half));
        for (size_t i=0;i<prior.size();++i) scores[i]+=prior[i]/denom;
    }
#endif
    // Bound a cold scan to one layer's fair share. Use only observed
    // top-eight counts. Weak arrivals can run directly from verified
    // scratch instead of displacing useful slots. No speculative I/O.
    void prepare(int layer,const std::vector<int> &ids,bool prompt) {
#ifdef PUPS_PROFILE_LAB
        if (collecting) {
            require(ids.size()==8 && admitting,"cache profile needs single-token feedback");
            for (int id:ids) ++prior[layer*256+id];
            if (layer==39) ++observed;
        }
#endif
        if (!admitting) return;
        if (!prompt) {
            // Transfer to one global LRU so decode traffic can use the
            // entire budget. Populate from least to most valuable.
            for (int k=0;k<10240;k++) if (index[k].slot>=0) recent.push_back(k);
            recent.sort([&](int a,int b){return scores[a]<scores[b];});
            for (auto it=recent.begin();it!=recent.end();++it) index[*it].it=it;
            admitting=false;
            return;
        }
        int first=layer*256, count=ids.size()/8;
        double half=std::min(32.,std::max(4.,1.5*limit/320.));
        double decay=std::pow(.5,1./half);
        std::vector<int> eligible;
#if defined(PUPS_GROUP_LAB) || defined(PUPS_GROUP_CANDIDATE)
        // Preserve the per-chunk powers and update order. All records from
        // preceding subchunks would be held until the final trim.
        for (int k=first;k<first+256;k++) keep[k]=index[k].slot>=0;
        int total=count;
        for (int begin=0;begin<total;begin+=B) {
            count=std::min(total-begin,B);
            for (int k=first;k<first+256;k++) scores[k]*=std::pow(decay,count);
            for (int t=0;t<count;t++) {
                double weight=std::pow(decay,count-1-t);
                for (int j=0;j<8;j++) {
                    int k=first+ids[(begin+t)*8+j];
                    scores[k]+=weight;
                    keep[k]=true;
                }
            }
        }
#else
        for (int k=first;k<first+256;k++) {
            scores[k]*=std::pow(decay,count);
            keep[k]=index[k].slot>=0;
        }
        for (int t=0;t<count;t++) {
            double weight=std::pow(decay,count-1-t);
            for (int j=0;j<8;j++) {
                int k=first+ids[t*8+j];
                scores[k]+=weight;
                keep[k]=true;
            }
        }
#endif
        for (int k=first;k<first+256;k++) if (keep[k]) eligible.push_back(k);
        std::stable_sort(eligible.begin(),eligible.end(),[&](int a,int b){return scores[a]>scores[b];});
        int cap=limit/40+(layer<limit%40);
#if defined(PUPS_LAYER_LAB) || defined(PUPS_LAYER_CANDIDATE)
        require(limit>=512,"active-layer reserve");
        int base=limit-256;
#ifdef PUPS_RELEASE_LAB
        if (suffix_only) {
#ifdef PUPS_WAVE_LAB
            require(!hold_layer && ids.size()<=4*8*B,"suffix group cannot pin a layer");
#else
            require(!hold_layer && ids.size()<=8*B,"suffix cannot pin a layer");
#endif
            base=limit;
        }
#endif
        cap=hold_layer?256:base/40+(layer<base%40);
#endif
        for (int i=cap;i<int(eligible.size());i++) keep[eligible[i]]=false;
    }
    void retire(int layer) {
        if (!admitting) return;
        for (int k=layer*256;k<layer*256+256;k++) if (!keep[k] && index[k].slot>=0) {
            free_slots.push_back(index[k].slot);
            index[k].slot=-1;
        }
    }
    const uint8_t *find(int key) {
        Entry &e=index[key];
        if (e.slot<0) return nullptr;
        if (!admitting) touch(key,true);
#ifdef PUPS_RECYCLE_LAB
        return address(e.slot);
#elif defined(PUPS_RECLAIM_LAB)
        return phase_address(e.slot);
#elif defined(PUPS_EXCHANGE_LAB)
        return slots_by_address.at(e.slot);
#else
        return data.get()+size_t(e.slot)*LOYAL_SLOT_BYTES;
#endif
    }
#ifdef PUPS_EXCHANGE_LAB
    const uint8_t *put(int key,int count,uint8_t *&verified) {
#else
    const uint8_t *put(int key,int count,const uint8_t *verified) {
#endif
        Entry &e=index[key];
        require(e.slot<0,"duplicate slot");
        if (admitting && !keep[key]) return verified;
        if (!free_slots.empty()) {
            e.slot=free_slots.back();
            free_slots.pop_back();
        } else if (used==limit) {
            require(!admitting && !recent.empty(),"cache admission overflow");
            Entry &victim=index[recent.front()];
            e.slot=victim.slot;
            victim.slot=-1;
            recent.pop_front();
        } else e.slot=used++;
#ifdef PUPS_EXCHANGE_LAB
        auto &slot=slots_by_address.at(e.slot);
        std::swap(slot,verified);
        uint8_t *dst=slot;
#else
#ifdef PUPS_RECYCLE_LAB
        uint8_t *dst=address(e.slot);
#elif defined(PUPS_RECLAIM_LAB)
        uint8_t *dst=phase_address(e.slot);
#else
        uint8_t *dst=data.get()+size_t(e.slot)*LOYAL_SLOT_BYTES;
#endif
        memcpy(dst,verified,LOYAL_SLOT_BYTES);
#endif
        if (admitting) return dst;
        recent.push_back(key);
        e.it=std::prev(recent.end());
        e.hot=false;
        touch(key,count>1);
        return dst;
    }
};

struct Experts {
#ifdef PUPS_WAVE_LAB
    bnr_sha256 ordered_reads{};
#endif
    Workers &pool;
    Storage storage;
    ExpertCache cache;
    Bytes lut,signs512,signs2048;
    uint8_t parts[5][512]{};
    Bytes scratch[2];
#ifdef PUPS_EXCHANGE_LAB
    uint8_t *targets[2][8]{};
#endif
#ifndef PUPS_LEGACY_IO
    FetchLane lane;
#endif
    uint64_t hits=0, unique=0, exposed=0;
#if defined(PUPS_GROUP_LAB) || defined(PUPS_GROUP_CANDIDATE)
    RoutedGroup *gather=nullptr;
    uint64_t batches=0,fragments=0;
#endif

    Experts(Workers &p,const string &dir,int slots,int policy,int depth,loyal_io_mode mode,
            loyal_io_backend backend):
        pool(p),storage(p.gate,dir,false,depth,mode,backend),cache(slots,policy),
        lut(verified(p.gate,dir+"/steps.f32",5184,
            "1d72f89d78fc7a0899c9bc90fbc276cd28bb0478f761641f866eea76db6e25a2")),
        signs512(verified(p.gate,dir+"/signs-512.f32",2048,
            "da1e1126b36ce3d9b5cace27bf0e2e229cc2b2636020d848fb7176f75988a0ca")),
        signs2048(verified(p.gate,dir+"/signs-2048.f32",8192,
            "654accd4e5a95f8fedbf82e1acad39645d867e2ffdbbeb492ad79bd12d4ebc0d")) {
        for (int j=0,pow=1;j<5;j++,pow*=3) for (int b=0;b<243;b++) {
            parts[j][b]=b/pow%81;
            parts[j][256+b]=b*(243/pow)%81;
        }
        for (auto &s:scratch) s.resize(8*LOYAL_SLOT_BYTES);
#ifdef PUPS_EXCHANGE_LAB
        for (int i=0;i<2;i++) for (int j=0;j<8;j++)
            targets[i][j]=scratch[i].data()+size_t(j)*LOYAL_SLOT_BYTES;
#endif
    }

    struct Group {
        int key;
        const uint8_t *base;
        const std::vector<int> *uses;
    };
    void evaluate(const Group *groups,int ng,const Row &rot,Row &out) {
        if (!ng) return;
        int offset[9]{};
        for (int j=0;j<ng;j++) offset[j+1]=offset[j]+groups[j].uses->size();
#if defined(PUPS_GROUP_LAB) || defined(PUPS_GROUP_CANDIDATE)
        for (int j=0;j<ng;j++) {
            auto n=groups[j].uses->size();
            require(n>0 && n<=8*B,"group projection shape");
            batches+=(n+B-1)/B;
            fragments+=n>B;
        }
#endif
        Row middle(offset[ng]*1024);
        auto multiply=[&](auto width) {
            constexpr bool down=decltype(width)::value==512;
            constexpr int rows=down?2048:1024;
            int tile=ng==1?32:128;
            pool.run(ng*rows,tile,[&](int a,int b) {
                int g=a/rows;
                const Group &group=groups[g];
                const float *src[B]; float *dst[B];
#if defined(PUPS_GROUP_LAB) || defined(PUPS_GROUP_CANDIDATE)
                for (int start=0;start<int(group.uses->size());start+=B) {
                    if (pool.gate.revoked()) return;
                    int n=std::min(B,int(group.uses->size())-start);
                    for (int i=0;i<n;++i) {
                        int idx=(*group.uses)[start+i];
                        float *buf=middle.data()+(offset[g]+start+i)*1024;
                        src[i]=down?buf:rot.data()+(idx/8)*D;
                        dst[i]=down?out.data()+idx*D:buf;
                    }
#if defined(PUPS_TILE_LAB) || defined(PUPS_GROUP_CANDIDATE)
                    pups_simd::pair_project<decltype(width)::value,4>(group.base,group.key,a-g*rows,b-g*rows,
                                                                       src,dst,n,parts,(const float*)lut.data());
#else
                    pups_simd::project<decltype(width)::value>(group.base,group.key,a-g*rows,b-g*rows,
                                                                src,dst,n,parts,(const float*)lut.data());
#endif
                }
#else
                int n=group.uses->size();
                for (int i=0;i<n;++i) {
                    int idx=(*group.uses)[i];
                    float *buf=middle.data()+(offset[g]+i)*1024;
                    src[i]=down?buf:rot.data()+(idx/8)*D;
                    dst[i]=down?out.data()+idx*D:buf;
                }
#if defined(PUPS_TILE_LAB) || defined(PUPS_GROUP_CANDIDATE)
                pups_simd::pair_project<decltype(width)::value,4>(group.base,group.key,a-g*rows,b-g*rows,
                                                                   src,dst,n,parts,(const float*)lut.data());
#else
                pups_simd::project<decltype(width)::value>(group.base,group.key,a-g*rows,b-g*rows,
                                                            src,dst,n,parts,(const float*)lut.data());
#endif
#endif
            });
        };
        multiply(std::integral_constant<int,2048>{});
        pool.run(offset[ng],1,[&](int a,int b) {
            for (int i=a;i<b;++i) {
                auto *x=middle.data()+i*1024;
                for (int j=0;j<512;j++) x[j]=silu(x[j])*x[512+j];
                rotate(x,512,(const float*)signs512.data());
            }
        });
        multiply(std::integral_constant<int,512>{});
    }

    template<class Shared>
    Row run(int layer,Row &x,const std::vector<int> &ids,const Row &prob,bool prompt,Shared shared) {
#if defined(PUPS_GROUP_LAB) || defined(PUPS_GROUP_CANDIDATE)
        if (gather) {
            require(prompt,"grouped decode");
            gather->append(x,ids,prob,shared());
            return {};
        }
#endif
        int n=x.size()/D;
        std::array<std::vector<int>,256> by_id;
        for (int i=0;i<8*n;i++) by_id[ids[i]].push_back(i);
        cache.prepare(layer,ids,prompt);
        Group ready[256];
        uint32_t missing[256];
        int nr=0,nm=0;
        for (int id=0;id<256;id++) if (!by_id[id].empty()) {
            int k=layer*256+id;
            if (const auto *ptr=cache.find(k)) ready[nr++]={k,ptr,&by_id[id]};
            else missing[nm++]=k;
        }
        hits+=nr;
        unique+=nr+nm;
        // Submit only real misses. Hit pointers stay valid through their
        // final multiply. Never evict or admit a slot while it is in use.
#ifdef PUPS_LEGACY_IO
        std::future<void> inflight;
#else
        FetchLane::Scope scope{lane};
#endif
        auto submit=[&](int i,int dest) {
            if (i>=nm) return;
#ifdef PUPS_WAVE_LAB
            // Host-order uint32 on the pinned little-endian test system.
            bnr_sha256_update(&ordered_reads,missing+i,std::min(nm-i,8)*sizeof(uint32_t));
#endif
            auto fn=[&,i,dest]{
#ifdef PUPS_EXCHANGE_LAB
                require(!loyal_stage_readv(storage.stage.get(),missing+i,std::min(nm-i,8),targets[dest]),
                        "scatter read or checksum");
#else
                storage.read(missing+i,std::min(nm-i,8),scratch[dest].data());
#endif
            };
#ifdef PUPS_LEGACY_IO
            inflight=std::async(std::launch::async,fn);
#else
            lane.submit(fn);
#endif
        };
        submit(0,0);
        Row result=shared();
        for (int t=0;t<n;t++) rotate(x.data()+t*D,D,(const float*)signs2048.data());
        Row out(n*8*D);
        for (int i=0;i<nr;i+=8) evaluate(ready+i,std::min(8,nr-i),x,out);
        cache.retire(layer);
        for (int i=0,buf=0;i<nm;i+=8,buf^=1) {
            uint64_t before=bnr_monotonic_ns();
#ifdef PUPS_LEGACY_IO
            inflight.get();
#else
            lane.finish();
#endif
            exposed+=bnr_monotonic_ns()-before;
            pool.gate.check();
            submit(i+8,buf^1);
            Group batch[8];
            int count=std::min(nm-i,8);
            for (int j=0;j<count;++j) {
                int key=missing[i+j];
                auto &group=by_id[key%256];
#ifdef PUPS_EXCHANGE_LAB
                auto *ptr=cache.put(key,group.size(),targets[buf][j]);
#else
                auto *ptr=cache.put(key,group.size(),scratch[buf].data()+j*LOYAL_SLOT_BYTES);
#endif
                batch[j]={key,ptr,&group};
            }
            evaluate(batch,count,x,out);
        }
        for (int t=0;t<n;t++) for (int j=0;j<D;j++) {
            float sum=0;
            for (int k=t*8;k<t*8+8;k++) sum+=prob[k]*out[k*D+j];
            result[t*D+j]+=sum;
        }
        return result;
    }
};
