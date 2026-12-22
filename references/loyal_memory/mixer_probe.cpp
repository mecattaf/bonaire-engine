// SPDX-License-Identifier: GPL-3.0-only
// Strix only. One pinned public prompt, no feature export or training.
#ifndef PUPS_LAB
#error mock telemetry required
#endif
static void capture_mixer_input(const float *);
#define PUPS_MIXER_PROBE
#define main unused_trial_entry
#include "engines/loyal/pups/trial.cpp"
#undef main
#undef PUPS_MIXER_PROBE

static Row terminal;
static void capture_mixer_input(const float *x) {
    require(terminal.empty(),"duplicate mixer capture");
    terminal.assign(x,x+H);
}

template<class T>
static string digest(const std::vector<T> &x) {
    bnr_sha256 hash;
    uint8_t bytes[32];
    char hex[65];
    bnr_sha256_init(&hash);
    bnr_sha256_update(&hash,x.data(),sizeof(T)*x.size());
    bnr_sha256_final(&hash,bytes);
    bnr_sha256_hex(bytes,hex);
    return hex;
}

// Synthetic rank-eight arithmetic. Both factors start with an 8x8 diagonal
// to force rank when active. The inactive B is all zeros. alpha/r = 1.
static void residual(const Row &x,Row &y,uint32_t seed,bool active) {
    constexpr int rank=8;
    auto sign=[&]() {
        seed^=seed<<13;
        seed^=seed>>17;
        seed^=seed<<5;
        return (seed&1)?1.f:-1.f;
    };
    float ax[rank]={};
    for (int j=0;j<rank;j++) {
        for (size_t i=0;i<x.size();i++) {
            float a=(i<rank?float(i==size_t(j)):sign())*(x.size()==H?1.f/64:1.f/16);
            ax[j]+=a*x[i];
        }
    }
    for (size_t i=0;i<y.size();i++) {
        float delta=0;
        for (int j=0;j<rank;j++) {
            float b=(i<rank?float(i==size_t(j)):sign())*(active?1.f/16:0.f);
            delta+=b*ax[j];
        }
        y[i]+=delta;
    }
    finite(y);
}

static Row readout(Weights &w,int mask) {
    const string p="hyper_connection_mixer.";
    const float *weight=w.param(p+"hc_norm.weight");
    Row h(H),blend(D);
    for (int i=0;i<H;i+=D)
        norm(terminal.data()+i,weight+i,h.data()+i,D);
    Row down=w.project(p+"input_mix_weight_down",h,1);
    require(down.size()==256,"mixer down shape");
    residual(h,down,17,mask&1);
    for (auto &v:down) v=silu(v*.25f);
    Row up=w.project(p+"input_mix_weight_up",down,1);
    require(up.size()==H,"mixer up shape");
    residual(down,up,23,mask&2);
    for (int i=0;i<H;i++) blend[i%D]+=sigmoid(up[i])*h[i]*.25f;
    return w.project(w.tensors.at("head"),blend.data(),D,1);
}

int main(int argc,char **argv) {
    if (argc!=5 || strcmp(argv[3],"mock")) {
        fprintf(stderr,"usage: test-mixer SOURCE CACHE mock coding.u32\n");
        return 2;
    }
    Gate g(argv[3]);
    try {
        if (!g.start()) return 40;
        static_assert(sizeof(int)==4 && sizeof(float)==4);
        std::vector<int> tokens(54);
        File prompt(argv[4],tokens.size()*4);
        prompt.read(tokens.data(),tokens.size()*4,0);
        auto input=digest(tokens);
        require(input=="40f5dd18dc870a2df6182b88b532754a80798aee260982e9bb3c4ca9257dcc58",
                "expected public coding prompt");
        g.budget();
        constexpr int slots=2618;
        require(g.available>=(432+3008+8)*MiB+slots*uint64_t(LOYAL_SLOT_BYTES),
                "insufficient probe memory");
        Model model(g,argv[1],argv[2],slots,2,4,LOYAL_IO_RANDOM,LOYAL_IO_POSIX);
        Row base=model.append(tokens,true);
        require(base.size()==V && terminal.size()==H,"capture shape");
        finite(terminal);
        // Independent, stock test-pups PUPS_SCORES=1 on this pinned prompt.
        string expected=digest(base);
        require(expected=="45812dafc7203238b4daa3136d9cc1f433e04a067abf7497f97e5c72decc2761",
                "native baseline changed");
        model.experts.storage.close();
        model.ple.pages.close();
        string checkpoint=digest(terminal);
        const char *names[]={"zero","down","up","both","zero_after"};
        string report;
        for (int i=0;i<5;i++) {
            g.budget();
            Row scores=readout(model.w,i%4);
            require(scores.size()==V && digest(terminal)==checkpoint,"readout state");
            finite(scores);
            int changed=0;
            float peak=0;
            for (int j=0;j<V;j++) {
                changed+=memcmp(&scores[j],&base[j],sizeof(float))!=0;
                peak=std::max(peak,std::abs(scores[j]-base[j]));
            }
            if (i%4) require(peak>0 && std::isfinite(peak),"inactive control");
            else require(!changed,"zero residual altered logits");
            char line[256];
            int len=snprintf(line,sizeof(line),
                 "%s    \"%s\": {\"scores_sha256\": \"%s\", \"changed_fp32\": %d, \"max_abs_delta\": %.9g}",
                 i?",\n":"",names[i],digest(scores).c_str(),changed,peak);
            require(len>0 && len<int(sizeof(line)),"receipt size");
            report+=line;
        }
        g.check();
        printf("{\n  \"scope\": \"Strix lab, synthetic telemetry\", \"console_qualified\": false,\n"
               "  \"training\": false, \"positions\": %zu, \"slots\": %d, \"prompt_sha256\": \"%s\",\n"
               "  \"terminal_fp32\": %zu, \"terminal_sha256\": \"%s\",\n"
               "  \"logits\": %d, \"baseline_sha256\": \"%s\",\n"
               "  \"rank_per_projection\": 8, \"controls\": {\n%s\n  }\n}\n",
               tokens.size(),slots,input.c_str(),terminal.size(),checkpoint.c_str(),
               V,expected.c_str(),report.c_str());
        return 0;
    } catch (const std::exception &e) {
        fprintf(stderr,"stopped: %s\n",e.what());
        return g.stop?40:3;
    }
}
