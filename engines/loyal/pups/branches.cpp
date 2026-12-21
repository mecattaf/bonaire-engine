// SPDX-License-Identifier: GPL-3.0-only
// Strix-only, bounded serial alternatives within one trusted request.
// Reuse the exact trial implementation. No sampler, disk state or listener.
#ifndef PUPS_LAB
#error mock telemetry required
#endif
#define main unused_trial_entry
#include "trial.cpp"
#undef main

#include "branch_point.h"

int main(int argc,char **argv) {
    if (argc<8 || argc>22 || strcmp(argv[3],"mock")) {
        fprintf(stderr,"usage: test-branches SOURCE CACHE mock PREFIX_COUNT STEPS FIRST.u32 SECOND.u32 ...\n");
        return 2;
    }
    Gate g(argv[3]);
    try {
        if (!g.start()) return 40;
        int n=bounded(argv[4],0,LOYAL_INDEX_CONTEXT-1), steps=bounded(argv[5],1,64);
        std::vector<std::vector<int>> jobs;
        for (int i=6;i<argc;i++) {
            struct stat st{};
            static_assert(sizeof(int)==4);
            require(!lstat(argv[i],&st) && S_ISREG(st.st_mode) && st.st_size>4*n &&
                    !(st.st_size%4) && st.st_size/4<=LOYAL_INDEX_CONTEXT-steps+1,"branch length");
            File input(argv[i],st.st_size);
            jobs.emplace_back(st.st_size/4);
            auto &ids=jobs.back();
            input.read(ids.data(),st.st_size,0);
            for (int id:ids) require(id>=0 && id<V,"branch token");
            require(std::equal(ids.begin(),ids.begin()+n,jobs[0].begin()),"branch prefix identity");
        }
        g.budget();
        // Keep the entire ordinary allowance. Add 68 MiB for snapshot, prompts and metadata.
        constexpr uint64_t reserve=(432+3008+68)*MiB;
        require(g.available>=reserve+256*LOYAL_SLOT_BYTES,"branch free memory");
        int slots=std::min<uint64_t>(4096,(g.available-reserve)/LOYAL_SLOT_BYTES);
        // Preserve the prompt admission policy throughout short repeated
        // jobs when requested. Default still switches to decode LRU once.
#ifdef PUPS_PROFILE_LAB
        const int seed=bounded(getenv("PUPS_PROFILE")?getenv("PUPS_PROFILE"):"0",0,1);
#else
        const bool continuous=getenv("PUPS_BRANCH_SCORE")!=nullptr;
#endif
        auto start=bnr_monotonic_ns();
        Model m(g,argv[1],argv[2],slots,2,4,LOYAL_IO_RANDOM,LOYAL_IO_POSIX);
        auto loaded=bnr_monotonic_ns();
        for (int i=0;i<n;i+=B) {
            auto p=jobs[0].begin();
            m.append({p+i,p+std::min(n,i+B)},false);
        }
        BranchPoint point(m);
        g.budget();
        printf("{\"console_qualified\":false,\"slots\":%d,\"state_bytes\":%zu,\"load_ms\":%.3f,"
               "\"prefix_ms\":%.3f,\"prefix_expert_bytes\":%llu}\n",slots,point.bytes,
               (loaded-start)/1.e6,(bnr_monotonic_ns()-loaded)/1.e6,
               (unsigned long long)m.experts.storage.bytes());
        for (size_t j=0;j<jobs.size();++j) {
            g.budget();
            start=bnr_monotonic_ns();
            if (j) point.reset(m);
            if (j && getenv("PUPS_BRANCH_TRIP")) pups_test_hot();
            g.budget();
#ifdef PUPS_PROFILE_LAB
            bool last=j+1==jobs.size();
            m.experts.cache.collecting=false;
            if (last && seed) m.experts.cache.seed_feedback();
#endif
            m.prompt=true;
            Row scores;
            const auto &ids=jobs[j];
            for (int i=n;i<int(ids.size());i+=B) {
                int end=std::min(int(ids.size()),i+B);
                scores=m.append({ids.begin()+i,ids.begin()+end},end==int(ids.size()));
            }
            for (int step=0;step<steps;step++) {
                g.budget();
                bnr_sha256 hash;
                uint8_t digest[32];
                char hex[65];
                bnr_sha256_init(&hash);
                bnr_sha256_update(&hash,scores.data(),scores.size()*sizeof(float));
                bnr_sha256_final(&hash,digest);
                bnr_sha256_hex(digest,hex);
                printf("{\"branch\":%zu,\"step\":%d,\"scores_sha256\":\"%s\"}\n",j,step,hex);
                int next=m.report(scores,start);
                if (next==Engram::eos || next==248046 || step+1==steps) break;
                start=bnr_monotonic_ns();
#ifdef PUPS_PROFILE_LAB
                m.experts.cache.collecting=!last;
                m.prompt=!last;
#else
                m.prompt=continuous;
#endif
                scores=m.append({next},true);
            }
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
