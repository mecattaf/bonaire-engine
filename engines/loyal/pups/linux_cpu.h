// SPDX-License-Identifier: GPL-3.0-only
#pragma once
#include <sched.h>
#include <pthread.h>

// Sample kernel time during admitted cold I/O. A busy network core can
// stretch every tile barrier. Never modify IRQ placement, scheduler class,
// controller, or a thread outside the six compute lanes.
struct CpuSample {
    using Count=unsigned long long;
    struct Core { Count total=0, soft=0; };
    std::array<Core,CPU_SETSIZE> cores{};
    void read() {
        FILE *f=fopen("/proc/stat","re");
        if (!f) return;
        char line[512];
        while (fgets(line,sizeof(line),f)) {
            if (strncmp(line,"cpu",3)) break;
            unsigned id;
            Count user,nice,sys,idle,wait,irq,soft,steal;
            if (line[3]>='0' && line[3]<='9' &&
                sscanf(line,"cpu%u %llu %llu %llu %llu %llu %llu %llu %llu",
                       &id,&user,&nice,&sys,&idle,&wait,&irq,&soft,&steal)==9 &&
                id<CPU_SETSIZE)
                cores[id]={user+nice+sys+idle+wait+irq+soft+steal,soft};
        }
        fclose(f);
    }
};
struct Pressure {
    int cpu=-1;
    double percent=0;
    bool excluded=false;

    void choose(const CpuSample &a,const CpuSample &b,long hz,const cpu_set_t &allowed) {
        if (hz<=0) return;
        for (int i=0;i<CPU_SETSIZE;i++) if (CPU_ISSET(i,&allowed)) {
            auto x=a.cores[i],y=b.cores[i];
            if (!x.total || y.total<=x.total || y.soft<x.soft ||
                y.total-x.total<static_cast<CpuSample::Count>(hz+1)/2 ||
                y.soft-x.soft>y.total-x.total) continue;
            double load=100.*(y.soft-x.soft)/(y.total-x.total);
            if (load>percent) { cpu=i; percent=load; }
        }
    }
    bool eligible(const cpu_set_t &allowed) const {
        return cpu>=0 && percent>=20. && CPU_COUNT(&allowed)>6;
    }
    void sample(const CpuSample &before,Workers &pool,bool opt_in) {
        CpuSample after;
        after.read();
        cpu_set_t allowed{};
        if (sched_getaffinity(0,sizeof(allowed),&allowed)) {
            require(!opt_in,"cannot inspect allowed CPU mask");
            return;
        }
        choose(before,after,sysconf(_SC_CLK_TCK),allowed);
        if (!opt_in || !eligible(allowed)) return;
        CPU_CLR(cpu,&allowed);
        for (auto &t:pool.threads) {
            cpu_set_t own{};
            require(!pthread_getaffinity_np(t.native_handle(),sizeof(own),&own),"worker mask");
            CPU_AND(&own,&own,&allowed);
            require(CPU_COUNT(&own)>=6 &&
                    !pthread_setaffinity_np(t.native_handle(),sizeof(own),&own),"worker placement");
        }
        require(!sched_setaffinity(0,sizeof(allowed),&allowed),"owner placement");
        excluded=true;
    }
};
