// SPDX-License-Identifier: GPL-3.0-only
// Static host-only tests. No sensors, controls or credential files.
#include "runtime.h"
#include "linux_cpu.h"
#include <cassert>
#include "sample.h"

static std::atomic<uint64_t> now{10000000000};
extern "C" uint64_t __wrap_bnr_monotonic_ns(void) { return now; }
int main() {
    float logits[20]={};
    int ids[20];
    std::iota(ids,ids+20,0);
    // Flat mass retains the first 19 of 20 ordered candidates.
    assert(Nucleus::choose(logits,ids,0)==0);
    assert(Nucleus::choose(logits,ids,.999999)==18);
    logits[0]=100;
    assert(Nucleus::choose(logits,ids,.999999)==0);
    logits[1]=100;
    assert(Nucleus::choose(logits,ids,.5)==1);
    Nucleus left(12),right(12);
    for (int i=0;i<1000;i++) assert(left.next(logits,ids)==right.next(logits,ids));
    CpuSample a,b;
    cpu_set_t allowed{};
    for (int i=0;i<8;i++) {
        CPU_SET(i,&allowed);
        a.cores[i]={100,10};
        b.cores[i]={200,11};
    }
    b.cores[2]={200,30};
    b.cores[6]={120,30}; // interval too short
    b.cores[3]={200,9};  // reset
    Pressure p;
    p.choose(a,b,100,allowed);
    assert(p.cpu==2 && p.eligible(allowed));
    CPU_CLR(6,&allowed);
    CPU_CLR(7,&allowed);
    assert(!p.eligible(allowed));
    CPU_CLR(2,&allowed);
    Pressure low;
    low.choose(a,b,100,allowed);
    assert(low.cpu!=2 && !low.eligible(allowed));
    Gate g("mock");
    g.issued=now.load();
    TilePool pool(g);
    std::atomic<int> count{};
    for (int i=0;i<2000;i++)
        pool.run(17,2,[&](int a,int b){count+=b-a;});
    assert(count==34000);
    // A monitor that stops making progress must not keep admitting jobs.
    now += Gate::max_age;
    assert(!Gate::cancelled(&g));
    ++now;
    assert(Gate::cancelled(&g));
    g.issued=now.load();
    try { pool.run(32,1,[](int,int){std::abort();}); return 1; }
    catch (const std::runtime_error &) {}
    FetchLane lane;
    lane.submit([]{throw std::runtime_error("read failed");});
    try { lane.finish(); return 1; } catch (const std::runtime_error &) {}
    try { lane.submit([]{}); return 1; } catch (const std::runtime_error &) {}
    puts("PASS expiry, scheduling, tile generations and fetch poison");
}
