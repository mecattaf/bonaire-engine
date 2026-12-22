// SPDX-License-Identifier: GPL-3.0-only
// Experimental CPU scheduling. Known short suffixes share expert reads,
// never attention or generated tokens. Included by verify.cpp only.
#pragma once
#if !defined(PUPS_WAVE_LAB) || !defined(PUPS_GROUP_LAB) || !defined(PUPS_VERIFY_LAB)
#error independent suffixes need the grouped greedy verifier
#endif
namespace wave {
constexpr int width=4;
// Reuse the model's existing live recurrent state for the first job.
// Each additional job owns at most one copy of recurrent state, the
// changed KV rows and completed index groups, plus its convolution tail.
// Charge all four output heads and the first KV save separately. The
// routed workspace is shared in time with grouped prefix prefill.
constexpr uint64_t extra=(72*(width-1)+12)*MiB;

struct Tail {
    std::vector<uint16_t> kv;
    std::vector<float> keys;
    float pending[LOYAL_INDEX_GROUP-1][LOYAL_INDEX_WIDTH];
    void save(Attention &a,int prefix,int end) {
        auto &idx=a.index;
        require(end>prefix && end<=LOYAL_INDEX_CONTEXT && end-prefix<=B &&
                idx.count==uint32_t(end) && kv.empty(),"suffix KV bounds");
        kv.assign(a.kv.begin()+prefix*1024,a.kv.begin()+end*1024);
        const int start=prefix/LOYAL_INDEX_GROUP;
        const int complete=end/LOYAL_INDEX_GROUP-start;
        keys.resize(complete*LOYAL_INDEX_WIDTH);
        if (complete) memcpy(keys.data(),idx.keys+start,keys.size()*sizeof(float));
        static_assert(sizeof(pending)==sizeof(idx.tail));
        memcpy(pending,idx.tail,sizeof(pending));
    }
    void install(Attention &a,int prefix,int end) const {
        auto &idx=a.index;
        const int start=prefix/LOYAL_INDEX_GROUP;
        const int complete=end/LOYAL_INDEX_GROUP-start;
        require(end>prefix && end<=LOYAL_INDEX_CONTEXT && end-prefix<=B &&
                kv.size()==size_t(end-prefix)*1024 && keys.size()==size_t(complete)*LOYAL_INDEX_WIDTH,
                "suffix KV restore");
        std::copy(kv.begin(),kv.end(),a.kv.begin()+prefix*1024);
        if (complete) memcpy(idx.keys+start,keys.data(),keys.size()*sizeof(float));
        memcpy(idx.tail,pending,sizeof(pending));
        idx.count=end;
    }
};

struct Job {
    std::vector<Delta> delta;
    Conv conv{3};
    loyal_history history=LOYAL_HISTORY_INIT;
    Tail tails[10];
    Row scores;
    int end=0;
    void install(Model &m,const BranchPoint &origin,bool first) {
        require(end>origin.pos && scores.size()==V && m.attention.size()==10 &&
                (first ? delta.empty() : delta.size()==m.delta.size()),"job state");
        if (!first) m.delta.swap(delta);
        m.ple.conv=conv;
        m.ple.history=history;
        for (int i=0;i<10;i++) tails[i].install(m.attention[i],origin.pos,end);
        m.position=end;
    }
};

static void run(Model &m,const BranchPoint &origin,const std::vector<Ids> &jobs,int start,int cap,int mode) {
    auto &g=m.pool.gate;
    g.budget();
    Totals begin(m);
#ifndef PUPS_NEST_LAB
    if (start) origin.reset(m);
#endif
    require(m.position==origin.pos && origin.pos>0 && m.experts.cache.suffix_only &&
            !m.experts.cache.hold_layer && !m.verify_all,"wave start");
    m.prompt=true;
    const int count=std::min(width,int(jobs.size())-start);
    require(count>0 && count<=layer_prefill::group_width,"suffix group capacity");
    std::vector<Job> pending(count);
    std::vector<Row> states(count);
    for (int i=0;i<count;i++) {
        const auto &ids=jobs[start+i];
        auto &job=pending[i];
        job.end=int(ids.size());
        require(job.end>origin.pos && job.end-origin.pos<=B && job.end+cap<=LOYAL_INDEX_CONTEXT,
                "one short suffix per job");
        if (i) {
            job.delta.reserve(origin.delta.size());
            for (const auto &d:origin.delta) {
                g.check();
                job.delta.push_back(d);
            }
        }
        m.embed({ids.begin()+origin.pos,ids.end()},states[i]);
    }
    for (int l=0;l<40;l++) {
        g.budget();
        string p="layers."+std::to_string(l)+".";
        RoutedGroup group;
        std::vector<Mix> mixes;
        mixes.reserve(count);
        for (int i=0;i<count;i++) {
            g.check();
            auto &job=pending[i];
            auto &x=states[i];
            int n=job.end-origin.pos;
            if (l==1) {
                const auto &ids=jobs[start+i];
                m.ple.conv=origin.conv;
                m.ple.history=origin.history;
                auto rows=m.ple.fetch({ids.begin()+origin.pos,ids.end()});
                m.ple.add(m.w,x,rows,n);
                job.conv=m.ple.conv;
                job.history=m.ple.history;
            }
            auto before=bnr_monotonic_ns();
            Mix a(m.w,p+"attn_hyper_connection.",x.data(),n);
            if (l%4==3) {
                auto &att=m.attention[l/4];
                att.index.count=origin.pos;
                memcpy(att.index.tail,origin.tails[l/4],sizeof(att.index.tail));
                a.add(x,att.run(m.w,p+"self_attn.",a.blend,n,origin.pos));
                job.tails[l/4].save(att,origin.pos,job.end);
                m.attention_ns+=bnr_monotonic_ns()-before;
            } else {
                auto &delta=i?job.delta:m.delta;
                a.add(x,delta[l-l/4].run(m.w,p+"linear_attn.",a.blend,n));
                m.delta_ns+=bnr_monotonic_ns()-before;
            }
            before=bnr_monotonic_ns();
            mixes.emplace_back(m.w,p+"mlp_hyper_connection.",x.data(),n);
            m.experts.gather=&group;
            m.mlp(p+"mlp.",mixes.back().blend,n,l);
            m.experts.gather=nullptr;
            m.mlp_ns+=bnr_monotonic_ns()-before;
        }
        auto before=bnr_monotonic_ns();
        layer_prefill::finish_group(m,l,count,states,group,mixes);
        m.mlp_ns+=bnr_monotonic_ns()-before;
        if (!l && getenv("PUPS_WAVE_TRIP")) pups_test_hot();
        g.check();
    }
    for (int i=0;i<count;i++) {
        auto &x=states[i];
        auto before=bnr_monotonic_ns();
        Mix mix(m.w,"hyper_connection_mixer.",x.data()+x.size()-H,1,true);
        pending[i].scores=m.w.project(m.w.tensors.at("head"),mix.blend.data(),D,1);
        finite(pending[i].scores);
        m.head_ns+=bnr_monotonic_ns()-before;
    }
    g.budget();
    printf("{\"start\":%d,\"count\":%d,\"suffixes\":{",start,count);
    begin.print(m);
    printf("}}\n");
    for (int i=0;i<count;i++) {
        g.budget();
        auto before=bnr_monotonic_ns();
        auto &job=pending[i];
        job.install(m,origin,i==0);
        printf("{\"job\":%d,\"prompt\":%d,\"restore_ms\":%.3f,",start+i,job.end,
               (bnr_monotonic_ns()-before)/1e6);
        generate(m,jobs[start+i],cap,mode,std::move(job.scores));
        struct rusage usage{};
        require(!getrusage(RUSAGE_SELF,&usage),"memory reading");
        printf(",\"peak_kib\":%ld,\"positions\":%d}\n",usage.ru_maxrss,m.position);
        fflush(stdout);
    }
}
#ifdef PUPS_NEST_LAB
// Compare the actual rendered IDs. Never reconstruct a shared prefix
// from matching strings, file names, a request type or a case label.
static int common(const std::vector<Ids> &jobs,int start,int pos) {
    const auto &base=jobs.at(start);
    int cut=int(base.size())-1;
    for (int j=1;j<width;j++) {
        const auto &other=jobs.at(start+j);
        cut=std::min(cut,int(other.size())-1);
        const auto a=base.begin()+pos;
        cut=int(std::mismatch(a,base.begin()+cut,other.begin()+pos).first-base.begin());
    }
    require(cut>pos && cut-pos<=2*B,"project prefix length");
    return cut;
}

static void nested(Model &m,const BranchPoint &base,const std::vector<Ids> &jobs,
                   int start,int cut,int cap,int mode) {
    m.pool.gate.budget();
    Totals prep(m);
    if (start) base.reset(m);
    m.prompt=true;
    const auto &ids=jobs.at(start);
    require(m.position==base.pos && !m.verify_all,"nested start");
    for (int i=base.pos;i<cut;i+=B)
        m.append({ids.begin()+i,ids.begin()+std::min(cut,i+B)},false);
    m.pool.gate.budget();
    require(m.position==cut,"project position");
    BranchPoint project(m);
    printf("{\"start\":%d,\"cut\":%d,\"project\":{",start,cut);
    prep.print(m);
    printf("}}\n");
    run(m,project,jobs,start,cap,mode);
}
#endif
} // namespace wave
