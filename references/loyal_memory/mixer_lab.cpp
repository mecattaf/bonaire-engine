// SPDX-License-Identifier: GPL-3.0-only
// Strix-only final-mixer experiment. Never merge into the published files.
#if !defined(PUPS_LAB) || !defined(PUPS_EFFORT_PROBE) || !defined(PUPS_MIXER_LAB) || \
    defined(PUPS_LOOP_PROBE) || defined(PUPS_DSH_LORA)
#error standalone mock mixer lab only
#endif
#include "engines/loyal/pups/weights.h"

namespace mixer_lab {
constexpr int rank=8, middle=256, slots=2618;
constexpr size_t half=rank*(H+middle), count=2*half;
static_assert(sizeof(float)==4 && H==8192 && count==135168);
Row factors,feature;
bool capture=false;

// FP32 row-major A_down, B_down, A_up, B_up. Each pair adds B(Ax).
void project(bool down,const Row &x,Row &y) {
    if (capture) return;
#ifdef PUPS_MIXER_DECISION
    // First assistant decision only. A single isolated, unpadded request.
    static bool done=false;
    if (done) return;
    if (!down) done=true;
#endif
    require(factors.size()==count && x.size()==size_t(down?H:middle) &&
            y.size()==size_t(down?middle:H),"final mixer shape");
    const float *f=factors.data()+(down?0:half);
    float ax[rank]={};
    for (auto &value:ax) {
        for (auto v:x) value+=*f++*v;
        require(std::isfinite(value),"nonfinite mixer rank");
    }
    for (auto &value:y) {
        float change=0;
        for (float v:ax) change+=*f++*v;
        value+=change;
        require(std::isfinite(value),"nonfinite mixer output");
    }
}

void write_feature(const char *path) {
    require(feature.size()==H,"missing terminal feature");
    const int fd=open(path,O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC,0600);
    require(fd>=0,"exclusive feature create");
    constexpr size_t bytes=H*sizeof(float);
    struct stat st{};
    bool ok=!fchmod(fd,0600) && !fstat(fd,&st) && S_ISREG(st.st_mode) &&
            st.st_uid==getuid() && st.st_nlink==1 && (st.st_mode&0777)==0600 &&
            write(fd,feature.data(),bytes)==ssize_t(bytes) && !fsync(fd) &&
            !fstat(fd,&st) && st.st_size==off_t(bytes) && st.st_nlink==1;
    require(!close(fd) && ok,"feature write");
}

void prepare(Gate &g,const char *steps) {
    for (char **e=environ;*e;e++) {
        if (strncmp(*e,"PUPS_",5)) continue;
        string key(*e,strcspn(*e,"="));
        require(key=="PUPS_SLOTS" || key=="PUPS_MIXER_MODE" || key=="PUPS_FEATURE_PATH" ||
                key=="PUPS_MIXER_PATH" || key=="PUPS_MIXER_SHA" || key=="PUPS_SEED" ||
                key=="PUPS_SCORES" || key=="PUPS_LETTERS","unexpected mixer option");
    }
    auto limit=getenv("PUPS_SLOTS"),mode=getenv("PUPS_MIXER_MODE");
    auto out=getenv("PUPS_FEATURE_PATH"),path=getenv("PUPS_MIXER_PATH"),sha=getenv("PUPS_MIXER_SHA");
    require(limit && !strcmp(limit,"2618") && mode,"expected mixer mode and slots");
    capture=!strcmp(mode,"capture");
    bool real=!strcmp(mode,"real");
    require(capture || real || !strcmp(mode,"zero"),"unexpected mixer mode");
    require(capture ? out && *out && !strcmp(steps,"1") : !out,"feature capture arguments");
    require(real ? path && *path && sha && strlen(sha)==64 &&
                   strspn(sha,"0123456789abcdef")==64 : !path && !sha,"mixer file arguments");
    g.budget();
    require(g.available>=(432+3008+8)*MiB+slots*uint64_t(LOYAL_SLOT_BYTES),
            "insufficient mixer lab memory");
    if (capture) {
        struct stat st{};
        // Fail early for existing files. The exclusive create after the
        // successful trial is authoritative, including for a concurrent writer.
        require(lstat(out,&st)<0 && errno==ENOENT,"feature path exists or inaccessible");
    } else {
        factors.resize(count);
        if (real) {
            auto raw=verified(g,path,count*sizeof(float),sha);
            memcpy(factors.data(),raw.data(),raw.size());
            for (float v:factors) require(std::isfinite(v),"nonfinite mixer factor");
        }
    }
    g.check();
}
} // namespace mixer_lab

static void capture_mixer_input(const float *x) {
    if (!mixer_lab::capture) return;
    auto &dst=mixer_lab::feature;
    require(dst.empty(),"duplicate terminal feature");
    dst.assign(x,x+H);
    for (float value:dst) require(std::isfinite(value),"nonfinite terminal feature");
}

#define PUPS_MIXER_PROBE
#define main mixer_trial
#include "engines/loyal/pups/trial.cpp"
#undef main
#undef PUPS_MIXER_PROBE

int main(int argc,char **argv) {
    if (argc!=6 || strcmp(argv[3],"mock")) return 2;
    try {
        {
            Gate g("mock");
            if (!g.start()) return 40;
            mixer_lab::prepare(g,argv[5]);
        }
        int status=mixer_trial(argc,argv);
        if (!status && mixer_lab::capture) mixer_lab::write_feature(getenv("PUPS_FEATURE_PATH"));
        return status;
    } catch (const std::exception &e) {
        fprintf(stderr,"stopped: %s\n",e.what());
        return 3;
    }
}
