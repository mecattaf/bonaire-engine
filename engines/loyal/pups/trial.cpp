// SPDX-License-Identifier: GPL-3.0-only
// Guarded native Pack of Pups v2 single-sequence experiment. The separate
// lab executable supplies mock telemetry and prints routes for comparison.
#include "graph.h"
#include "linux_cpu.h"

#ifdef PUPS_LAB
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
    int position=0;
    bool prompt=true;
    uint64_t delta_ns=0, attention_ns=0, mlp_ns=0, head_ns=0;

    Model(Gate &g,const string &source,const string &cache,int slots,int mode_id,int depth,loyal_io_mode mode,
          loyal_io_backend backend):
        pool(g),w(pool,source,cache),ple(g,cache+"/pages",depth,backend==LOYAL_IO_POSIX?mode:LOYAL_IO_RANDOM),
        experts(pool,cache+"/bank",slots,mode_id,depth,mode,backend),attention(10),delta(30) {}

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

    Row append(const std::vector<int> &tokens,bool final) {
        int n=tokens.size();
        require(n>0 && n<=B && position+n<=LOYAL_INDEX_CONTEXT,"token budget");
        pool.gate.check();
        Row rows;
        FetchLane::Scope scope{records};
        records.submit([&]{rows=ple.fetch(tokens);});
        Row x(n*H);
        for (int t=0;t<n;t++) {
            pool.gate.check();
            w.embed(tokens[t],x.data()+t*H);
        }
        for (int l=0;l<40;l++) {
            pool.gate.check();
            string p="layers."+std::to_string(l)+".";
            if (l==1) {
                records.finish();
                pool.gate.check();
                ple.add(w,x,rows,n);
            }
            auto before=bnr_monotonic_ns();
            Mix a(w,p+"attn_hyper_connection.",x.data(),n);
            if (l%4==3) {
                a.add(x,attention[l/4].run(w,p+"self_attn.",a.blend,n,position));
                attention_ns+=bnr_monotonic_ns()-before;
            } else {
                a.add(x,delta[l-l/4].run(w,p+"linear_attn.",a.blend,n));
                delta_ns+=bnr_monotonic_ns()-before;
            }
            before=bnr_monotonic_ns();
            Mix m(w,p+"mlp_hyper_connection.",x.data(),n);
            m.add(x,mlp(p+"mlp.",m.blend,n,l));
            finite(x);
            mlp_ns+=bnr_monotonic_ns()-before;
        }
        position+=n;
        if (!final) return {};
        auto before=bnr_monotonic_ns();
        Mix m(w,"hyper_connection_mixer.",x.data()+(n-1)*H,1,true);
        Row scores=w.project(w.tensors.at("head"),m.blend.data(),D,1);
        finite(scores);
        head_ns+=bnr_monotonic_ns()-before;
        return scores;
    }

    int report(const Row &scores,uint64_t started) {
        std::vector<int> ids(V);
        std::iota(ids.begin(),ids.end(),0);
        std::partial_sort(ids.begin(),ids.begin()+5,ids.end(),[&](int a,int b) {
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

int main(int argc,char **argv) {
    if (argc<6 || argc>8) {
        fprintf(stderr,"usage: pups-trial SOURCE CACHE EXISTING_LEASE PROMPT.u32 STEPS [avoid-softirq] [aio-overlap]\n");
        return 2;
    }
    Gate g(argv[3]);
    try {
        if (!g.start()) {
            fprintf(stderr,"refused: need a fresh level-0 lease, cold sensors, 80 C target and free memory\n");
            return 40;
        }
        int steps=bounded(argv[5],1,64);
        struct stat st{};
        require(!lstat(argv[4],&st) && S_ISREG(st.st_mode) && st.st_size>0 &&
                !(st.st_size%4) && st.st_size/4+steps-1<=LOYAL_INDEX_CONTEXT,"invalid prompt length");
        File prompt(argv[4],st.st_size);
        static_assert(sizeof(int)==4);
        std::vector<int> tokens(st.st_size/4);
        prompt.read(tokens.data(),st.st_size,0);
        g.budget();
        for (int id:tokens) require(id>=0 && id<V,"invalid token");
        // Reserve OS headroom, fixed assets, auxiliary tables, full sequence
        // state, both read buffers and maximum prompt workspace before slots.
        constexpr uint64_t reserve=(432+3008)*MiB;
        require(g.available>=reserve+256*LOYAL_SLOT_BYTES,"insufficient available memory");
        int slots=std::min<uint64_t>(4096,(g.available-reserve)/LOYAL_SLOT_BYTES);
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
        if (auto v=getenv("PUPS_DEPTH")) depth=bounded(v,1,4);
        if (auto v=getenv("PUPS_POLICY")) mode_id=bounded(v,0,2);
        if (getenv("PUPS_DIRECT")) mode=LOYAL_IO_DIRECT;
        const char *scope="Strix lab, synthetic telemetry";
#else
        const char *scope="attended, unqualified";
#endif
        uint64_t start=bnr_monotonic_ns();
        CpuSample before;
        before.read();
        Model m(g,argv[1],argv[2],slots,mode_id,depth,mode,backend);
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
#ifdef PUPS_LAB
            if (step==0 && getenv("PUPS_LAB_TRIP")) pups_test_hot();
#endif
            start=bnr_monotonic_ns();
            Row scores;
            int len=tokens.size();
            for (int i=0;i<len;i+=chunk) {
                int end=std::min(i+chunk,len);
                scores=m.append({tokens.begin()+i,tokens.begin()+end},end==len);
            }
            int next=m.report(scores,start);
            if (next==Engram::eos || next==248046) break;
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
