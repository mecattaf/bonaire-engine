// SPDX-License-Identifier: GPL-3.0-only
// Strix-only transfer diagnostic for the pinned Looped-Qwen4 v2.2 bridge.
// Same Loyal v2 weight lookup, separate state per unrolled depth.
#if !defined(PUPS_LAB) || !defined(PUPS_EFFORT_PROBE) || defined(PUPS_DSH_LORA)
#error standalone synthetic-lease effort probe required
#endif
#include "engines/loyal/pups/weights.h"

namespace recurrence {
constexpr int rank=128, mixer_words=2351104, gate_words=15*H;
constexpr int cache_slots=2150;
static int total=1;
static Row weights;

static void load(Gate &g,const string &path) {
    // All word offsets are specific to this full file hash including its
    // Safetensors header. bridge.py independently checks every name and shape.
    verified(g,path+"/ckpt.json",1277,
             "9eb222e64ec11f3c52f11962a92b28f6b812ffbcda0e265eb9c8c91c91082ab7");
    Bytes raw=verified(g,path+"/ckpt_best.safetensors",51253824,
             "c1c81ce74de1d82389cdc172cbd4ff01404f2877853b45532389dcbdbb0f54cc");
    static_assert(sizeof(float)==4);
    weights.resize(12812288);
    constexpr size_t start=8+4664; // length word and JSON header
    require(start+weights.size()*sizeof(float)==raw.size(),"bridge length");
    memcpy(weights.data(),raw.data()+start,weights.size()*sizeof(float));
    for (float v:weights) require(std::isfinite(v),"non-finite bridge");
}

inline int blocks() { return 40+16*(total-1); }
inline int layer(int depth) {
    if (depth<12) return depth;
    if (depth>=12+total*16) return depth-16*(total-1);
    return 12+(depth-12)%16;
}
inline float rms(const float *p) { return std::sqrt(dot(p,p,D)/D+1e-6f); }

struct Session {
    Row anchor,previous;
    // Each chunk has its own layer 12 input and immediately preceding
    // layer 27 exit. Neither carries history across token positions.
    void apply(Workers &pool,Row &current,int pass,int layer_id) {
        const bool entry=layer_id==12;
        require(pass>=1 && pass<total && (entry || (layer_id>=15 && layer_id<=27 && layer_id%4==3)),
                "invalid recurrence step");
        require(!current.empty() && current.size()==previous.size() && current.size()%H==0 &&
                current.size()<=B*H && (!entry || anchor.size()==current.size()),"bridge shape");
        const int n=int(current.size()/H), width=entry?2*H:H;
        const float *a=weights.data()+(entry?4*mixer_words:((layer_id-15)/4)*mixer_words+2*gate_words);
        const float *b=a+rank*width;
        const float *g_mix=entry?b+H*rank:a-gate_words;
        const float *g_state=entry?g_mix+gate_words:a-2*gate_words;
        const float *norm_a=entry?g_state+gate_words:nullptr;
        const float *norm_s=entry?norm_a+H:b+rank*H;
        auto gate=[&](const float *w,int i) {
            return std::tanh(w[i]+w[pass*H+i]+w[(8+total-1-pass)*H+i]);
        };
        Row x(n*width),middle(n*rank),y(n*H),state(H),mix(H);
        for (int i=0;i<H;i++) {
            state[i]=gate(g_state,i);
            mix[i]=gate(g_mix,i);
        }
        pool.run(n,1,[&](int from,int to) {
            for (int t=from;t<to;t++) for (int c=0;c<H;c+=D) {
                norm(previous.data()+t*H+c,norm_s+c,x.data()+t*width+c,D);
                if (entry) norm(anchor.data()+t*H+c,norm_a+c,x.data()+t*width+H+c,D);
            }
        });
        pool.run(rank,4,[&](int from,int to) {
            for (int i=from;i<to;i++) for (int t=0;t<n;t++)
                middle[t*rank+i]=dot(x.data()+t*width,a+i*width,width);
        });
        pool.run(H,128,[&](int from,int to) {
            for (int i=from;i<to;i++) for (int t=0;t<n;t++)
                y[t*H+i]=dot(middle.data()+t*rank,b+i*rank,rank);
        });
        pool.run(n,1,[&](int from,int to) {
            for (int t=from;t<to;t++) for (int c=0;c<H;c+=D) {
                const int start=t*H+c;
                const float *u=(entry?anchor:current).data()+start;
                const float *s=x.data()+t*width+c;
                const float ref=rms(u), scale=ref/rms(y.data()+start), ratio=entry?ref/rms(s):0;
                for (int j=0;j<D;j++) {
                    const float v=u[j], contribution=entry?s[j]*ratio-v:v;
                    current[start+j]=v+state[c+j]*contribution+mix[c+j]*(y[start+j]*scale);
                }
            }
        });
        for (float f:current) require(std::isfinite(f),"invalid bridge result");
    }
    void before(Workers &pool,Row &current,int depth) {
        if (total==1 || depth<12 || depth>=12+16*total) return;
        const int pass=(depth-12)/16, id=layer(depth);
        if (!pass) {
            if (id==12) anchor=current;
            return;
        }
        if (id==12) previous=current;
        if (id==12 || id%4==3) apply(pool,current,pass,id);
    }
};

// Fixed synthetic values for comparison to the independently parsed
// NumPy bridge. Never emit model activations or weights.
static void oracle(Gate &g) {
    Workers pool(g);
    Session s;
    s.anchor.resize(2*H);
    s.previous.resize(2*H);
    for (int i=0;i<2*H;i++) {
        s.anchor[i]=float((31*i+5)%197-98)/32;
        s.previous[i]=float((17*i+7)%131-65)/64;
    }
    for (total=2;total<=3;total++) for (int p=1;p<total;p++) {
        for (int id:{12,15,19,23,27}) {
            Row x=s.anchor;
            s.apply(pool,x,p,id);
            require(fwrite(x.data(),4,x.size(),stdout)==x.size(),"write probe");
        }
    }
}
}

#define PUPS_LOOP_PROBE
#define main loop_trial
#include "engines/loyal/pups/trial.cpp"
#undef main
#undef PUPS_LOOP_PROBE

int main(int argc,char **argv) {
    const bool check=argc==2 && !strcmp(argv[1],"--check");
    const char *path=getenv("PUPS_BRIDGE"),*passes=getenv("PUPS_PASSES");
    if (!check && (argc!=6 || strcmp(argv[3],"mock") || !passes || !getenv("PUPS_SLOTS") ||
                   strcmp(getenv("PUPS_SLOTS"),"2150") || getenv("PUPS_PREFIX") ||
                   getenv("PUPS_TRUSTED_DIGEST") || getenv("PUPS_SAVE") || getenv("PUPS_SAVE_TURN") ||
                   getenv("PUPS_RESTORE") || getenv("PUPS_DSH_MODE"))) return 2;
    {
        Gate g("mock");
        try {
            if (!g.start()) return 40;
            recurrence::total=check?3:bounded(passes,1,3);
            // 2 extra passes cost 322.262 MiB state. Allow 48.875 MiB for
            // bridge parameters and >28 MiB for scratch, vectors and headers.
            g.budget();
            require(g.available>=(432+3008+400)*MiB+recurrence::cache_slots*uint64_t(LOYAL_SLOT_BYTES),
                    "insufficient recurrence allowance");
            if (recurrence::total>1) {
                require(path && *path,"missing bridge");
                recurrence::load(g,path);
            }
            if (check) { recurrence::oracle(g); return 0; }
            g.check();
        } catch (const std::exception &e) {
            fprintf(stderr,"stopped: %s\n",e.what());
            return g.stop?40:3;
        }
    }
    return loop_trial(argc,argv);
}
