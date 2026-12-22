// SPDX-License-Identifier: GPL-3.0-only
// One trusted serial batch on compute. No CLI, service, sampler or dispatch.
#if !defined(PUPS_VERIFY_LAB) || !defined(PUPS_LAYER_LAB) || !defined(PUPS_LAB) || \
    defined(PUPS_RECYCLE_LAB) || defined(PUPS_LAYER_CANDIDATE)
#error isolated layer lab only
#endif
#if defined(PUPS_GROUP_LAB) && (!defined(PUPS_TILE_LAB) || !defined(PUPS_RELEASE_LAB))
#error grouped verification requires the paired cache and tile experiments
#endif
#if defined(PUPS_NEST_LAB) && !defined(PUPS_WAVE_LAB)
#error nested prefixes require independent suffix support
#endif
#define main unused_trial_entry
#include "trial.cpp"
#undef main
#include "branch_point.h"
#include "propose.h"

namespace {
using propose::Ids;

struct Evidence {
    bnr_sha256 chain;
    Ids emitted;
    Evidence() { bnr_sha256_init(&chain); }

    int accept(const float *row) {
        bnr_sha256 h;
        uint8_t digest[32];
        char hex[65];
        bnr_sha256_init(&h);
        bnr_sha256_update(&h,row,V*sizeof(float));
        bnr_sha256_final(&h,digest);
        bnr_sha256_hex(digest,hex);
        bnr_sha256_update(&chain,hex,64);
        // Same as the ordinary greedy path, including ties at the maximum.
        int winner=int(std::max_element(row,row+V)-row);
        emitted.push_back(winner);
        return winner;
    }
    void close() {
        uint8_t digest[32];
        char hex[65];
        bnr_sha256_final(&chain,digest);
        bnr_sha256_hex(digest,hex);
        printf("\"scores_sha256\":\"%s\",\"output\":%zu,\"stop\":%s",hex,emitted.size(),
               propose::stop(emitted.back())?"true":"false");
    }
};

struct Totals {
    uint64_t start,expert,pages,blocked,head,mlp,delta,attn;
    explicit Totals(Model &m):start(bnr_monotonic_ns()),expert(m.experts.storage.bytes()),
        pages(m.ple.pages.bytes()),blocked(m.experts.exposed),head(m.head_ns),mlp(m.mlp_ns),
        delta(m.delta_ns),attn(m.attention_ns) {}
    void print(Model &m) const {
        printf("\"ms\":%.3f,\"expert_bytes\":%llu,\"page_bytes\":%llu,\"blocked_ms\":%.3f,"
               "\"head_ms\":%.3f,\"mlp_ms\":%.3f,\"delta_ms\":%.3f,\"attention_ms\":%.3f",
               (bnr_monotonic_ns()-start)/1e6,(unsigned long long)(m.experts.storage.bytes()-expert),
               (unsigned long long)(m.ple.pages.bytes()-pages),(m.experts.exposed-blocked)/1e6,
               (m.head_ns-head)/1e6,(m.mlp_ns-mlp)/1e6,(m.delta_ns-delta)/1e6,(m.attention_ns-attn)/1e6);
    }
};

void generate(Model &m,const Ids &job,int cap,int mode,Row first) {
    auto &g=m.pool.gate;
    Evidence proof;
    proof.accept(first.data());
    Totals begin(m);
    m.verify_all=true;
    int passes=0,rejected=0,copied=0;
    printf("\"blocks\":[");
    while (int(proof.emitted.size())<cap && !propose::stop(proof.emitted.back())) {
        g.budget();
        auto guess=propose::offer(mode,job,proof.emitted,cap-int(proof.emitted.size()));
        Ids input{proof.emitted.back()};
        input.insert(input.end(),guess.begin(),guess.end());
        int before=m.position;
        require(before==int(job.size()+proof.emitted.size()-1) &&
                size_t(before)+input.size()<=(size_t)LOYAL_INDEX_CONTEXT-1,"block context");
        std::unique_ptr<BranchPoint> saved;
        if (!guess.empty()) saved=std::make_unique<BranchPoint>(m);
        Row scores=m.append(input,true);
        require(scores.size()==input.size()*V,"head shape");
        g.check();
        if (getenv("PUPS_VERIFY_TRIP") && saved) { pups_test_hot(); g.budget(); }
        // Position i is conditional on input[0..i]. Each match gives
        // permission to consume one further proposed input. A mismatch
        // is the new verified output and is not itself an input yet.
        int advance=0;
        for (size_t i=0;i<input.size();i++) {
            int id=proof.accept(scores.data()+i*V);
            ++advance;
            if (i==guess.size() || guess[i]!=id || propose::stop(id)) break;
        }
        int replay=0;
        if (advance<int(input.size())) {
            require(bool(saved),"missing rewind");
            g.budget();
            saved->reset(m);
            replay=advance;
            input.resize(advance);
            m.append(input,false);
            ++rejected;
        }
        copied+=advance-1;
        require(m.position==before+advance,"rewind position");
        g.check();
        printf("%s[%zu,%d,%d]",passes?",":"",guess.size()+1,advance,replay);
        ++passes;
    }
    m.verify_all=false;
    g.budget();
    printf("],\"proposed_matches\":%d,\"rejections\":%d,",copied,rejected);
    proof.close();
    printf(",\"decode\":{");
    begin.print(m);
    printf("}");
}
#ifdef PUPS_WAVE_LAB
#include "suffix_wave.h"
#endif
} // namespace

int main(int argc,char **argv) {
    if (argc<9 || argc>24 || strcmp(argv[3],"mock")) {
        fprintf(stderr,"usage: test-verify SOURCE CACHE mock PREFIX_COUNT CAP SLOTS MODE FILE.u32 ...\n");
        return 2;
    }
    Gate g(argv[3]);
    try {
        if (!g.start()) return 40;
        int prefix=bounded(argv[4],0,LOYAL_INDEX_CONTEXT-1);
        int cap=bounded(argv[5],1,64), mode=bounded(argv[7],0,4);
        require((prefix==0)==(argc==9),"prefix for related jobs only");
        std::vector<Ids> jobs;
        for (int j=8;j<argc;j++) {
            struct stat st{};
            require(!lstat(argv[j],&st) && S_ISREG(st.st_mode) && st.st_size>4*prefix &&
                    st.st_size%4==0 && st.st_size/4<=LOYAL_INDEX_CONTEXT-cap,"prompt budget");
            static_assert(sizeof(int)==4);
            File file(argv[j],st.st_size);
            jobs.emplace_back(st.st_size/4);
            auto &ids=jobs.back();
            file.read(ids.data(),st.st_size,0);
            for (int id:ids) require(id>=0 && id<V,"input id");
            require(std::equal(ids.begin(),ids.begin()+prefix,jobs[0].begin()),"prefix mismatch");
        }
        g.budget();
        int n=prefix?prefix:int(jobs[0].size());
        int chunks=(n+B-1)/B;
        // Layer prefill storage is gone before either branch point is
        // allocated. Charge a conservative sum, even for the serial arm.
        uint64_t extra=layer_prefill::extra(chunks)+(prefix?68:0)*MiB+84*MiB;
#ifdef PUPS_GROUP_LAB
        require(prefix>0,"grouped verification requires a shared prefix");
        layer_prefill::group_width=std::min(8,chunks);
#ifdef PUPS_WAVE_LAB
        layer_prefill::group_width=std::max(wave::width,layer_prefill::group_width);
#ifdef PUPS_NEST_LAB
        std::vector<int> cuts;
        require(jobs.size()%wave::width==0,"complete groups required");
        for (int j=0;j<int(jobs.size());j+=wave::width) {
            int cut=wave::common(jobs,j,prefix);
            for (int i=0;i<wave::width;i++)
                require(int(jobs[j+i].size())-cut<=B,"nested suffix length");
            cuts.push_back(cut);
        }
        extra+=68*MiB;
#else
        for (const auto &ids:jobs) require(int(ids.size())-prefix<=B,"wave suffix length");
#endif
        extra+=wave::extra;
#endif
        extra+=layer_prefill::allowance();
#endif
        uint64_t reserve=(432+3008)*MiB+extra;
        require(g.available>=reserve+512*LOYAL_SLOT_BYTES,"verify memory");
        int slots=bounded(argv[6],512,std::min<uint64_t>(4096,(g.available-reserve)/LOYAL_SLOT_BYTES));
        auto t=bnr_monotonic_ns();
        Model m(g,argv[1],argv[2],slots,2,4,LOYAL_IO_RANDOM,LOYAL_IO_POSIX);
#ifdef PUPS_WAVE_LAB
        bnr_sha256_init(&m.experts.ordered_reads);
#endif
        auto loaded=bnr_monotonic_ns();
        std::unique_ptr<BranchPoint> origin;
        if (prefix) {
            layer_prefill::run(m,{jobs[0].begin(),jobs[0].begin()+prefix},chunks);
#ifdef PUPS_RELEASE_LAB
            m.experts.cache.release_layer();
#endif
            origin=std::make_unique<BranchPoint>(m);
        }
        printf("{\"scope\":\"Strix mock greedy verification\",\"console_qualified\":false,"
               "\"mode\":%d,\"slots\":%d,\"cap\":%d,\"prefix\":%d,\"extra\":%llu,"
               "\"load_ms\":%.3f,\"prefix_ms\":%.3f,\"prefix_expert_bytes\":%llu}\n",
               mode,slots,cap,prefix,(unsigned long long)extra,(loaded-t)/1e6,
               (bnr_monotonic_ns()-loaded)/1e6,(unsigned long long)m.experts.storage.bytes());
#ifdef PUPS_WAVE_LAB
        require(bool(origin),"missing wave prefix");
#ifdef PUPS_NEST_LAB
        for (int j=0;j<int(jobs.size());j+=wave::width)
            wave::nested(m,*origin,jobs,j,cuts[j/wave::width],cap,mode);
#else
        for (int j=0;j<int(jobs.size());j+=wave::width) wave::run(m,*origin,jobs,j,cap,mode);
#endif
#else
        for (size_t j=0;j<jobs.size();j++) {
            g.budget();
            Totals job(m);
            if (j) origin->reset(m);
            m.prompt=true;
            auto &ids=jobs[j];
            Row first;
            if (prefix) {
                for (int i=prefix;i<int(ids.size());i+=B) {
                    int end=std::min(i+B,int(ids.size()));
                    first=m.append({ids.begin()+i,ids.begin()+end},end==int(ids.size()));
                }
            } else {
                first=layer_prefill::run(m,ids,chunks);
                m.prompt=false;
            }
            require(m.position==int(ids.size()) && first.size()==V,"initial readout");
            printf("{\"job\":%zu,\"prompt\":%zu,\"prefill\":{",j,ids.size());
            job.print(m);
            printf("},");
            generate(m,ids,cap,mode,std::move(first));
            struct rusage usage{};
            require(!getrusage(RUSAGE_SELF,&usage),"memory reading");
            printf(",\"peak_kib\":%ld,\"positions\":%d}\n",usage.ru_maxrss,m.position);
            fflush(stdout);
        }
#endif
        m.experts.storage.close();
        m.ple.pages.close();
        g.check();
#ifdef PUPS_WAVE_LAB
        uint8_t digest[32];
        char hex[65];
        bnr_sha256_final(&m.experts.ordered_reads,digest);
        bnr_sha256_hex(digest,hex);
        printf("{\"misses_sha256\":\"%s\"}\n",hex);
#endif
        return 0;
    } catch (const std::exception &e) {
        fprintf(stderr,"stopped: %s\n",e.what());
        return g.stop?40:3;
    }
}
