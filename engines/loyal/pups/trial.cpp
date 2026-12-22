// SPDX-License-Identifier: GPL-3.0-only
// Guarded native Pack of Pups v2 single-sequence experiment. The separate
// lab executable supplies mock telemetry and prints routes for comparison.
#include "graph.h"
#include "linux_cpu.h"

#ifdef PUPS_LAB
#include "snapshot.h"
#include "sample.h"
extern "C" void pups_test_hot(void);
#endif
static void finite(const Row &x) {
    for (float f:x) require(std::isfinite(f),"non-finite activation");
}

struct Model {
    Workers pool;
    Weights w;
    Engram ple;
    FetchLane records;
    Experts experts;
    std::vector<Attention> attention;
    std::vector<Delta> delta;
#ifdef PUPS_LAB
    std::unique_ptr<Nucleus> sampler;
#endif
    int position=0;
    bool prompt=true;
    uint64_t delta_ns=0, attention_ns=0, mlp_ns=0, head_ns=0;

    Model(Gate &g,const string &source,const string &cache,int slots,int mode_id,int depth,loyal_io_mode mode,
          loyal_io_backend backend):
        pool(g),w(pool,source,cache),ple(g,cache+"/pages",depth,backend==LOYAL_IO_POSIX?mode:LOYAL_IO_RANDOM),
        experts(pool,cache+"/bank",slots,mode_id,depth,mode,backend),
#if defined(PUPS_LAB) && defined(PUPS_LOOP_PROBE)
        attention(recurrence::blocks()/4),delta(3*recurrence::blocks()/4) {}
#else
        attention(10),delta(30) {}
#endif

    Row mlp(const string &p,Row &h,int n,int layer) {
        Row logits=w.project(p+"gate",h,n);
        finite(logits);
        std::vector<int> ids(n*8);
        Row prob(n*8);
        for (int t=0;t<n;t++) {
            int order[256];
            std::iota(order,order+256,0);
            const float *row=logits.data()+t*256;
            std::partial_sort(order,order+8,order+256,[&](int a,int b) {
                return row[a]>row[b] || (row[a]==row[b] && a<b);
            });
#ifdef PUPS_LAB
            if (getenv("PUPS_RANKS")) {
                uint8_t ranks[256];
                std::sort(order,order+256,[&](int a,int b) {
                    return row[a]>row[b] || (row[a]==row[b] && a<b);
                });
                for (int j=0;j<256;j++) ranks[j]=order[j];
                require(fwrite(ranks,1,256,stderr)==256,"rank trace");
            }
#endif
            for (int j=0;j<8;j++) {
                ids[t*8+j]=order[j];
                prob[t*8+j]=row[order[j]];
            }
            softmax(prob.data()+8*t,8);
        }
#ifdef PUPS_LAB
        if (getenv("PUPS_ROUTES")) {
            for (int t=0;t<n;t++) {
                fprintf(stderr,"%d %d",position+t,layer);
                for (int j=0;j<8;j++) fprintf(stderr," %d",ids[t*8+j]);
                fprintf(stderr,"\n");
            }
        }
#endif
        return experts.run(layer,h,ids,prob,prompt,[&]{
            Row x=w.project(p+"shared_expert.gate_proj",h,n);
            Row up=w.project(p+"shared_expert.up_proj",h,n);
            for (int i=0;i<n*512;i++) x[i]=silu(x[i])*up[i];
            Row out=w.project(p+"shared_expert.down_proj",x,n);
            Row gate=w.project(p+"shared_expert_gate",h,n);
            for (int t=0;t<n;t++) {
                float s=sigmoid(gate[t]);
                for (int j=0;j<D;j++) out[t*D+j]*=s;
            }
            return out;
        });
    }

    struct Ahead {
        std::vector<int> ids;
        Row embeddings,lexical;
    };
    uint64_t input_wait_ns=0;
    int staged=0;

    void embed(const std::vector<int> &tokens,Row &x) {
        x.resize(tokens.size()*H);
        for (size_t t=0;t<tokens.size();t++) {
            pool.gate.check();
            w.embed(tokens[t],x.data()+t*H);
        }
    }

    Row append(const std::vector<int> &tokens,bool final,Ahead *ahead=nullptr,
               std::vector<int> following={}) {
        int n=tokens.size();
        require(n>0 && n<=B && position+n<=LOYAL_INDEX_CONTEXT,"token budget");
        pool.gate.check();
        Row rows,x;
        FetchLane::Scope scope{records};
        // The enclosing segment owns ahead until this lane drains. A
        // checkpoint or the first sampled token always ends a segment.
        uint64_t wait=bnr_monotonic_ns();
        bool staged_now=ahead && !ahead->ids.empty();
        if (staged_now) {
            require(ahead->ids==tokens,"prefetch identity");
            rows.swap(ahead->lexical);
            x.swap(ahead->embeddings);
            ahead->ids.clear();
            ++staged;
        } else {
            records.submit([&]{rows=ple.fetch(tokens);});
            embed(tokens,x);
        }
        input_wait_ns+=bnr_monotonic_ns()-wait;
#if defined(PUPS_LAB) && defined(PUPS_LOOP_PROBE)
        recurrence::Session loop;
        for (int state=0;state<recurrence::blocks();state++) {
            const int l=recurrence::layer(state);
            loop.before(pool,x,state);
#else
        for (int l=0;l<40;l++) {
            const int state=l;
#endif
            pool.gate.check();
            string p="layers."+std::to_string(l)+".";
            if (l==1) {
                wait=bnr_monotonic_ns();
                if (!staged_now) records.finish();
                input_wait_ns+=bnr_monotonic_ns()-wait;
                pool.gate.check();
                ple.add(w,x,rows,n);
                if (!following.empty()) {
                    require(ahead && !final && following.size()<=B &&
                            position+n+following.size()<=LOYAL_INDEX_CONTEXT,"prefetch budget");
                    ahead->ids.swap(following);
                    // Token IDs are known for prefill. The next router
                    // choices and the first generated ID are still unknown.
                    records.submit([this,ahead]{
                        ahead->lexical=ple.fetch(ahead->ids);
                        embed(ahead->ids,ahead->embeddings);
                    });
                }
            }
            auto before=bnr_monotonic_ns();
            Mix a(w,p+"attn_hyper_connection.",x.data(),n);
            if (l%4==3) {
                a.add(x,attention[state/4].run(w,p+"self_attn.",a.blend,n,position));
                attention_ns+=bnr_monotonic_ns()-before;
            } else {
                a.add(x,delta[state-state/4].run(w,p+"linear_attn.",a.blend,n));
                delta_ns+=bnr_monotonic_ns()-before;
            }
            before=bnr_monotonic_ns();
            Mix m(w,p+"mlp_hyper_connection.",x.data(),n);
            m.add(x,mlp(p+"mlp.",m.blend,n,l));
            finite(x);
            mlp_ns+=bnr_monotonic_ns()-before;
        }
        if (ahead && !ahead->ids.empty()) {
            wait=bnr_monotonic_ns();
            records.finish();
            input_wait_ns+=bnr_monotonic_ns()-wait;
            pool.gate.check();
        }
        position+=n;
        if (!final) return {};
#ifdef PUPS_VERIFY_LAB
#if !defined(PUPS_LAYER_LAB) || !defined(PUPS_LAB) || defined(PUPS_LAYER_CANDIDATE)
#error block verification requires the separate mock executable
#endif
        // Only the private greedy verifier requests all rows of an appended
        // block. Keep prefill readouts on their original last-position path.
        if (verify_all) {
            require(n<=9 && !sampler,"verification width");
            auto begin=bnr_monotonic_ns();
            Mix mix(w,"hyper_connection_mixer.",x.data(),n,true);
            Row logits=w.project(w.tensors.at("head"),mix.blend.data(),n*D,n);
            finite(logits);
            head_ns+=bnr_monotonic_ns()-begin;
            return logits;
        }
#endif
#if defined(PUPS_LAB) && defined(PUPS_MIXER_PROBE)
        capture_mixer_input(x.data()+(n-1)*H);
#endif
        auto before=bnr_monotonic_ns();
        Mix m(w,"hyper_connection_mixer.",x.data()+(n-1)*H,1,true);
        Row scores=w.project(w.tensors.at("head"),m.blend.data(),D,1);
        finite(scores);
        head_ns+=bnr_monotonic_ns()-before;
        return scores;
    }

#ifdef PUPS_VERIFY_LAB
    bool verify_all=false;
#endif
    int report(const Row &scores,uint64_t started) {
        std::vector<int> ids(V);
        std::iota(ids.begin(),ids.end(),0);
        int top=5;
#ifdef PUPS_LAB
        if (sampler) top=20;
#endif
        std::partial_sort(ids.begin(),ids.begin()+top,ids.end(),[&](int a,int b) {
            return scores[a]>scores[b] || (scores[a]==scores[b] && a<b);
        });
        struct rusage usage{};
        getrusage(RUSAGE_SELF,&usage);
        pool.gate.budget();
        printf("{\"positions\":%d,\"top5\":[%d,%d,%d,%d,%d],\"logits\":[%.8g,%.8g,%.8g,%.8g,%.8g],"
               "\"step_ms\":%.3f,\"peak_kib\":%ld,\"expert_bytes_total\":%llu,"
               "\"engram_bytes_total\":%llu,\"hits_total\":%llu,\"unique_total\":%llu,"
               "\"blocked_ms_total\":%.3f,\"delta_ms_total\":%.3f,\"attention_ms_total\":%.3f,"
               "\"mlp_ms_total\":%.3f,\"head_ms_total\":%.3f,\"input_reads\":%llu,\"major_faults\":%ld,"
               "\"minor_faults\":%ld,\"voluntary\":%ld,\"involuntary\":%ld,\"console_qualified\":false}\n",
               position,ids[0],ids[1],ids[2],ids[3],ids[4],
               scores[ids[0]],scores[ids[1]],scores[ids[2]],scores[ids[3]],scores[ids[4]],
               (bnr_monotonic_ns()-started)/1.e6,usage.ru_maxrss,
               (unsigned long long)experts.storage.bytes(),(unsigned long long)ple.pages.bytes(),
               (unsigned long long)experts.hits,(unsigned long long)experts.unique,
               experts.exposed/1.e6,delta_ns/1.e6,attention_ns/1.e6,mlp_ns/1.e6,head_ns/1.e6,
               (unsigned long long)w.rows->reads,usage.ru_majflt,usage.ru_minflt,usage.ru_nvcsw,usage.ru_nivcsw);
#ifdef PUPS_LAB
        if (sampler) {
            int chosen=sampler->next(scores.data(),ids.data());
            printf("{\"sampled_id\":%d}\n",chosen);
            fflush(stdout);
            return chosen;
        }
#endif
        fflush(stdout);
        return ids[0];
    }
};

static int bounded(const char *arg,int lo,int hi) {
    char *end=nullptr;
    long n=strtol(arg,&end,10);
    require(arg!=end && !*end && n>=lo && n<=hi,"invalid run limit");
    return n;
}

#if defined(PUPS_LAYER_LAB) || defined(PUPS_LAYER_CANDIDATE)
#include "layer_prefill.h"
#endif

int main(int argc,char **argv) {
#ifdef PUPS_LAYER_CANDIDATE
    if (argc!=6) {
#ifdef PUPS_GROUP_CANDIDATE
        fprintf(stderr,"usage: pups-group-trial SOURCE CACHE EXISTING_LEASE PROMPT.u32 STEPS\n");
#else
        fprintf(stderr,"usage: pups-layer-trial SOURCE CACHE EXISTING_LEASE PROMPT.u32 STEPS\n");
#endif
        return 2;
    }
    if (argv[3][0]!='/') return 40;
#else
    if (argc<6 || argc>8) {
        fprintf(stderr,"usage: pups-trial SOURCE CACHE EXISTING_LEASE PROMPT.u32 STEPS [avoid-softirq] [aio-overlap]\n");
        return 2;
    }
#endif
    Gate g(argv[3]);
    try {
        if (!g.start()) {
            fprintf(stderr,"refused: need a fresh level-0 lease, cold sensors, 80 C target and free memory\n");
            return 40;
        }
#if defined(PUPS_LAB) && defined(PUPS_EFFORT_PROBE)
        require(!strcmp(argv[3],"mock") && !getenv("PUPS_RESTORE") && !getenv("PUPS_SAVE")
                && !getenv("PUPS_SAVE_TURN"),"isolated effort probe");
        int steps=bounded(argv[5],1,1024);
#else
        int steps=bounded(argv[5],1,64);
#endif
        struct stat st{};
        require(!lstat(argv[4],&st) && S_ISREG(st.st_mode) && st.st_size>0 &&
                !(st.st_size%4) && st.st_size/4+steps-1<=LOYAL_INDEX_CONTEXT,"invalid prompt length");
        File prompt(argv[4],st.st_size);
#if defined(PUPS_GROUP_CANDIDATE) || defined(PUPS_RECLAIM_LAB) || defined(PUPS_SWEEP_LAB)
        require(st.st_size/4+steps<=LOYAL_INDEX_CONTEXT,"reply budget");
#endif
        static_assert(sizeof(int)==4);
        std::vector<int> tokens(st.st_size/4);
        prompt.read(tokens.data(),st.st_size,0);
        g.budget();
        for (int id:tokens) require(id>=0 && id<V,"invalid token");
        // Reserve OS headroom, fixed assets, auxiliary tables, full sequence
        // state, both read buffers and maximum prompt workspace before slots.
#if defined(PUPS_LAYER_LAB) || defined(PUPS_LAYER_CANDIDATE)
#ifdef PUPS_LAYER_LAB
        require(argc==6 && !strcmp(argv[3],"mock") && getenv("PUPS_LAYER_CHUNKS") &&
                !getenv("PUPS_PREFIX") && !getenv("PUPS_SAVE") && !getenv("PUPS_RESTORE") &&
                !getenv("PUPS_SAVE_TURN") && !getenv("PUPS_CHUNK") && !getenv("PUPS_POLICY") &&
                !getenv("PUPS_SEED") && !getenv("PUPS_AHEAD"),"isolated layer probe");
        int width=bounded(getenv("PUPS_LAYER_CHUNKS"),1,LOYAL_INDEX_CONTEXT/B);
#ifdef PUPS_RECYCLE_LAB
        require(width==(int(tokens.size())+B-1)/B,"recycle requires full-width prefill");
#endif
#ifdef PUPS_GROUP_LAB
        require(getenv("PUPS_GROUP") && !getenv("PUPS_DIRECT") && !getenv("PUPS_DEPTH")
                && !getenv("PUPS_FUSED"),"isolated group probe");
        layer_prefill::group_width=bounded(getenv("PUPS_GROUP"),1,8);
#endif
#else
        // Fixed policy. No caller-supplied width, slot override or mock hooks.
        const int width=(int(tokens.size())+B-1)/B;
#ifdef PUPS_GROUP_CANDIDATE
        layer_prefill::group_width=std::min(width,8);
#endif
#endif
        const uint64_t reserve=(432+3008)*MiB+layer_prefill::extra(width)
#if defined(PUPS_GROUP_LAB) || defined(PUPS_GROUP_CANDIDATE)
            +layer_prefill::allowance()
#endif
            ;
        require(g.available>=reserve+512*LOYAL_SLOT_BYTES,"layer free memory");
#else
        constexpr uint64_t reserve=(432+3008)*MiB;
#endif
        require(g.available>=reserve+256*LOYAL_SLOT_BYTES,"insufficient available memory");
        int slots=std::min<uint64_t>(4096,(g.available-reserve)/LOYAL_SLOT_BYTES);
#ifdef PUPS_RECLAIM_LAB
        require(width==(int(tokens.size())+B-1)/B &&
                layer_prefill::group_width==std::min(width,8) && !getenv("PUPS_SLOTS"),
                "growth requires full fixed geometry");
        const int recovered=std::min<uint64_t>(4096,(g.available-3440*MiB)/LOYAL_SLOT_BYTES);
#endif
        int chunk=B,depth=4;
        int mode_id=2;
        auto mode=LOYAL_IO_RANDOM;
        bool place=false;
        auto backend=LOYAL_IO_POSIX;
        for (int i=6;i<argc;i++) {
            if (!strcmp(argv[i],"avoid-softirq") && !place) place=true;
            else if (!strcmp(argv[i],"aio-overlap") && backend==LOYAL_IO_POSIX) {
                backend=LOYAL_IO_AIO_OVERLAP;
                mode=LOYAL_IO_DIRECT;
            } else throw std::runtime_error("invalid trial option");
        }
#ifdef PUPS_LAB
        if (auto v=getenv("PUPS_CHUNK")) chunk=bounded(v,1,B);
        if (auto v=getenv("PUPS_SLOTS")) slots=bounded(v,256,slots);
#ifdef PUPS_LAYER_LAB
        require(slots>=512,"layer slot budget");
#ifdef PUPS_GROUP_LAB
        printf("{\"group\":%d,\"group_bytes\":%llu}\n",layer_prefill::group_width,
               (unsigned long long)layer_prefill::allowance());
#endif
        printf("{\"layer_chunks\":%d,\"extra_bytes\":%llu,\"console_qualified\":false}\n",
               width,(unsigned long long)layer_prefill::extra(width));
#endif
        if (auto v=getenv("PUPS_DEPTH")) depth=bounded(v,1,4);
        if (auto v=getenv("PUPS_POLICY")) mode_id=bounded(v,0,2);
        if (getenv("PUPS_DIRECT")) mode=LOYAL_IO_DIRECT;
        // Save the state *before* feeding back the final stop token.
        // On the next call the rendered template must prove prefix identity.
        const char *turn=getenv("PUPS_SAVE_TURN");
        std::vector<int> history;
        if (turn) {
            require(!getenv("PUPS_PREFIX") && !getenv("PUPS_RESTORE") &&
                    !getenv("PUPS_SAVE") && !getenv("PUPS_TRUSTED_DIGEST"),"nested turn");
            history=tokens;
        }
        const char *scope="Strix lab, synthetic telemetry";
#else
#ifdef PUPS_GROUP_CANDIDATE
        const char *scope="attended grouped prefill, unqualified";
#elif defined(PUPS_LAYER_CANDIDATE)
        const char *scope="attended layer prefill, unqualified";
#else
        const char *scope="attended, unqualified";
#endif
#endif
        uint64_t start=bnr_monotonic_ns();
        CpuSample before;
        before.read();
        Model m(g,argv[1],argv[2],slots,mode_id,depth,mode,backend);
#ifdef PUPS_LAB
        if (getenv("PUPS_FUSED")) {
            require(!loyal_storage_enable_fused(m.experts.storage.ptr.get()) &&
                    !loyal_storage_enable_fused(m.ple.pages.ptr.get()),"fused buffered storage");
        }
        if (auto v=getenv("PUPS_SEED"))
            m.sampler=std::make_unique<Nucleus>(bounded(v,0,INT_MAX));
#endif
        Pressure pressure;
        pressure.sample(before,m.pool,place);
        g.check();
        printf("{\"scope\":\"%s\",\"load_ms\":%.3f,\"slots\":%d,\"chunk\":%d,"
               "\"depth\":%d,\"policy\":%d,\"direct\":%s,\"context\":16384,"
               "\"aio_overlap\":%s,\"softirq_cpu\":%d,\"softirq_pct\":%.2f,\"excluded\":%s}\n",
               scope,(bnr_monotonic_ns()-start)/1.e6,slots,chunk,depth,
               mode_id,mode==LOYAL_IO_DIRECT?"true":"false",
               backend==LOYAL_IO_AIO_OVERLAP?"true":"false",
               pressure.cpu,pressure.percent,pressure.excluded?"true":"false");
        fflush(stdout);
        for (int step=0;step<steps;step++) {
            m.prompt=step==0;
#ifdef PUPS_RECLAIM_LAB
            // Layer-major states, mixers and gather have all left scope.
            if (step==1) {
                if (getenv("PUPS_RECLAIM_TRIP")) pups_test_hot();
                m.experts.cache.resume(g,recovered);
            }
#endif
#ifdef PUPS_LAB
            if (step==0 && getenv("PUPS_LAB_TRIP")) pups_test_hot();
#endif
            start=bnr_monotonic_ns();
            Row scores;
            int len=tokens.size();
            int from=0;
#ifdef PUPS_LAB
            if (step==0 && getenv("PUPS_PREFIX")) {
                int n=bounded(getenv("PUPS_PREFIX"),1,len-1);
                const char *save=getenv("PUPS_SAVE"), *restore=getenv("PUPS_RESTORE");
                auto digest=getenv("PUPS_TRUSTED_DIGEST");
                require(!(save && restore) && (!!digest==!!restore),"snapshot arguments");
                if (!restore) {
                    for (int i=0;i<n;i+=chunk) {
                        int end=std::min(i+chunk,n);
                        m.append({tokens.begin()+i,tokens.begin()+end},false);
                    }
                }
                if (save || restore)
                    prefix::snapshot(m,tokens,n,chunk,save?save:restore,save!=nullptr,digest);
                from=n;
            }
#endif
            Model::Ahead ahead;
            bool stage=false;
#ifdef PUPS_LAB
            stage=getenv("PUPS_AHEAD")!=nullptr;
#endif
#if defined(PUPS_LAYER_LAB) || defined(PUPS_LAYER_CANDIDATE)
            if (!step) scores=layer_prefill::run(m,tokens,width);
            else
#endif
            for (int i=from;i<len;i+=chunk) {
                int end=std::min(i+chunk,len);
                int tail=stage?std::min(end+chunk,len):end;
                scores=m.append({tokens.begin()+i,tokens.begin()+end},end==len,stage?&ahead:nullptr,
                                {tokens.begin()+end,tokens.begin()+tail});
            }
#ifdef PUPS_LAB
            if (getenv("PUPS_INPUT_STATS")) {
                auto ns=[](Storage &storage) {
                    return (unsigned long long)loyal_storage_stats(storage.ptr.get())->fused_ns;
                };
                printf("{\"ahead_chunks\":%d,\"input_wait_ns\":%llu,\"bank_fused_ns\":%llu,"
                       "\"pages_fused_ns\":%llu}\n",m.staged,(unsigned long long)m.input_wait_ns,
                       ns(m.experts.storage),ns(m.ple.pages));
            }
            if (getenv("PUPS_LETTERS")) {
                // A..D in the pinned Loyal tokenizer, verified in the harness.
                printf("{\"letter_logits\":[%.9g,%.9g,%.9g,%.9g]}\n",
                       scores[32],scores[33],scores[34],scores[35]);
            }
            if (getenv("PUPS_SCORES")) {
                bnr_sha256 hash;
                unsigned char digest[32];
                char hex[65];
                bnr_sha256_init(&hash);
                bnr_sha256_update(&hash,scores.data(),scores.size()*sizeof(float));
                bnr_sha256_final(&hash,digest);
                bnr_sha256_hex(digest,hex);
                printf("{\"scores_sha256\":\"%s\"}\n",hex);
            }
#endif
            int next=m.report(scores,start);
#ifdef PUPS_GROUP_LAB
            if (!step) printf("{\"batches\":%llu,\"split_records\":%llu}\n",
                (unsigned long long)m.experts.batches,(unsigned long long)m.experts.fragments);
#endif
            bool stop=next==Engram::eos || next==248046;
#ifdef PUPS_LAB
            if (turn) {
                history.push_back(next);
                if (stop) {
                    require(m.position+1==int(history.size()),"turn position");
                    prefix::snapshot(m,history,m.position,chunk,turn,true,nullptr);
                }
            }
#endif
            if (stop) break;
            tokens.assign(1,next);
        }
        m.experts.storage.close();
        m.ple.pages.close();
        g.check();
        return 0;
    } catch (const std::exception &e) {
        fprintf(stderr,"stopped: %s\n",e.what());
        return g.stop?40:3;
    }
}
