// SPDX-License-Identifier: GPL-3.0-only
// One public PEFT artifact only. No merger, model writes, snapshots or live path.
#if !defined(PUPS_LAB) || !defined(PUPS_DSH_LORA)
#error this probe needs the wrapped Strix lab and explicit adapter flag
#endif
#include "engines/loyal/pups/weights.h"

namespace {
constexpr int rank32=32, slots=2618;
constexpr size_t header=11936, parameters=6881280;
struct Projection {
    int in,out;
    size_t offset=0;
};
std::map<string,Projection> targets;
Row factors;
bool real=false;

void load_probe(Gate &g,const string &dir) {
    // Hash the full file including the header. Fixed sorted offsets are valid
    // for exactly this digest. dsh_lora.py audits the JSON names and offsets.
    verified(g,dir+"/adapter_config.json",1149,
        "d6bcb292250204a51ed592cb3f23d650bf7e744bf414cc3bae802169d58865e5");
    static_assert(sizeof(float)==4);
    Bytes raw=verified(g,dir+"/adapter_model.safetensors",header+parameters*4,
        "919c6168ec4a209092a9495306631eb0748d5fade7273a4ceee2a0498534a287");
    factors.resize(parameters);
    memcpy(factors.data(),raw.data()+header,parameters*4);
    for (float v:factors) require(std::isfinite(v),"adapter non-finite");
    for (int l=3;l<40;l+=4) {
        string p="layers."+std::to_string(l)+".self_attn.";
        targets[p+"q_proj"]={D,H};
        targets[p+"k_proj"]={D,512};
        targets[p+"v_proj"]={D,512};
        targets[p+"o_proj"]={4096,D};
    }
    size_t offset=0;
    for (auto &entry:targets) {
        auto &m=entry.second;
        m.offset=offset;
        offset+=rank32*(m.in+m.out);
    }
    require(offset==parameters && targets.size()==40,"adapter shape");
}

void dsh_project(Workers &pool,const string &key,const Row &x,Row &y,int n) {
    const auto &m=targets.at(key);
    require(n>0 && n<=B && x.size()==size_t(n*m.in) && y.size()==size_t(n*m.out),
            "adapter projection shape");
    const float *a=factors.data()+m.offset,*b=a+rank32*m.in;
    alignas(32) float tmp[B*rank32];
    pool.run(rank32,4,[&](int from,int to) {
        for (int i=from;i<to;i++)
            for (int t=0;t<n;t++) tmp[t*rank32+i]=dot(x.data()+t*m.in,a+i*m.in,m.in);
    });
    pool.run(m.out,128,[&](int from,int to) {
        for (int i=from;i<to;i++) for (int t=0;t<n;t++) {
            float delta=dot(tmp+t*rank32,b+i*rank32,rank32);
            y[t*m.out+i]+=(real?2.f:0.f)*delta;
        }
    });
    for (float v:y) require(std::isfinite(v),"adapter projection non-finite");
}

// Two synthetic rows per projection. Compare the full native result with a
// separate scalar FP64 accumulation. No raw vectors are exported.
void check_probe(Gate &g) {
    Workers pool(g);
    double peak=0,norm2=0,error2=0;
    size_t count=0,changed=0;
    for (const auto &entry:targets) {
        const auto &m=entry.second;
        Row x(2*m.in),y(2*m.out,.125f);
        for (size_t j=0;j<x.size();j++) x[j]=(int((17*j)%127)-63)/64.f;
        dsh_project(pool,entry.first,x,y,2);
        for (int t=0;t<2;t++) {
            const float *w=factors.data()+m.offset;
            double tmp[rank32]={};
            for (auto &u:tmp) for (int j=0;j<m.in;j++) u+=double(*w++)*x[t*m.in+j];
            for (int i=0;i<m.out;i++) {
                double acc=0;
                for (auto v:tmp) acc+=*w++*v;
                double ref=(real?2.:0.)*acc;
                double observed=double(y[t*m.out+i])-.125;
                double diff=observed-ref;
                peak=std::max(peak,std::abs(diff));
                error2+=diff*diff;
                norm2+=ref*ref;
                changed+=observed!=0;
                ++count;
            }
        }
        g.check();
    }
    double rel=norm2?std::sqrt(error2/norm2):0;
    require(real?(norm2>0 && rel<1e-5 && changed>0):(!changed && !peak),"adapter arithmetic");
    printf("{\"mode\":\"%s\",\"projections\":%zu,\"outputs\":%zu,\"changed\":%zu,"
           "\"max_abs_error\":%.10g,\"relative_l2\":%.10g,\"console_qualified\":false}\n",
           real?"real":"zero",targets.size(),count,changed,peak,rel);
}
} // namespace

#define main dsh_trial
#include "engines/loyal/pups/trial.cpp"
#undef main

int main(int argc,char **argv) {
    bool check=argc==2 && !strcmp(argv[1],"--check");
    if (!check && (argc<6 || argc>8 || strcmp(argv[3],"mock"))) return 2;
    const char *mode=getenv("PUPS_DSH_MODE"),*dir=getenv("PUPS_DSH_DIR");
    if (!mode || (strcmp(mode,"zero") && strcmp(mode,"real")) || !dir || !*dir) return 2;
    for (const char *name:{"PUPS_PREFIX","PUPS_SAVE","PUPS_RESTORE","PUPS_TRUSTED_DIGEST","PUPS_SAVE_TURN"})
        if (getenv(name)) return 2;
    const char *limit=getenv("PUPS_SLOTS");
    if (!check && (!limit || strcmp(limit,"2618"))) return 2;
    real=!strcmp(mode,"real");
    // Discard the temporary verified bytes before allocating the model.
    // The wrapped lease has a fixed allowance. Preserve the trial reserve
    // and reserve another 32 MiB for factors, descriptors and scratch.
    {
        Gate g("mock");
        try {
            if (!g.start()) return 40;
            g.budget();
            require(g.available>=(432+3008+32)*MiB+slots*uint64_t(LOYAL_SLOT_BYTES),
                    "insufficient adapter memory");
            load_probe(g,dir);
            g.check();
            if (check) { check_probe(g); return 0; }
        } catch (const std::exception &e) {
            fprintf(stderr,"stopped: %s\n",e.what());
            return g.stop?40:3;
        }
    }
    return dsh_trial(argc,argv);
}
