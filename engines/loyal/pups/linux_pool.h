// SPDX-License-Identifier: GPL-3.0-only
// Single-owner Linux dispatch. The caller also runs tiles. The native
// compare-and-block operation avoids a lost wake if a job is offered
// between a worker's last generation check and its entry into the kernel.
#pragma once
#include <sys/syscall.h>
#include <cerrno>
#include <climits>

struct alignas(64) Bell {
    alignas(4) uint32_t word=0;
    uint32_t value() const { return __atomic_load_n(&word,__ATOMIC_ACQUIRE); }
    void increment() { __atomic_add_fetch(&word,1,__ATOMIC_RELEASE); }
    void reset(uint32_t n) { __atomic_store_n(&word,n,__ATOMIC_RELEASE); }
    bool last() { return __atomic_sub_fetch(&word,1,__ATOMIC_ACQ_REL)==0; }
    void wait(uint32_t old) {
        // UAPI FUTEX_WAIT_PRIVATE. No spin when a reader or the owner is idle.
        if (syscall(SYS_futex,&word,128,old,nullptr,nullptr,0)<0 &&
            errno!=EAGAIN && errno!=EINTR) std::terminate();
    }
    void wake(int count) {
        // UAPI FUTEX_WAKE_PRIVATE.
        if (syscall(SYS_futex,&word,129,count,nullptr,nullptr,0)<0) std::terminate();
    }
};

struct TilePool {
    Gate &gate;
    Bell generation, remaining;
    alignas(64) std::atomic<int> next{0};
    alignas(64) std::vector<std::thread> threads;
    int count=0, step=0;
    void *args=nullptr;
    void (*invoke)(void *,int,int)=nullptr;
    bool exiting=false;

    void serve() {
        while (!gate.revoked()) {
            int i=next.fetch_add(step,std::memory_order_relaxed);
            if (i>=count) break;
            invoke(args,i,std::min(i+step,count));
        }
    }
    void worker() {
        uint32_t seen=0;
        for (;;) {
            while (generation.value()==seen) generation.wait(seen);
            seen=generation.value();
            if (exiting) return;
            serve();
            if (remaining.last()) remaining.wake(1);
        }
    }
    void close() {
        exiting=true;
        generation.increment();
        generation.wake(INT_MAX);
        for (auto &t:threads) t.join();
    }
    explicit TilePool(Gate &g):gate(g) {
        try {
            threads.reserve(5);
            for (int i=0;i<5;i++) threads.emplace_back([this]{worker();});
        } catch (...) { close(); throw; }
    }
    ~TilePool() { close(); }
    template<class Fn> void run(int n,int grain,Fn fn) {
        gate.check();
        if (n<=grain) { fn(0,n); gate.check(); return; }
        args=&fn;
        invoke=[](void *data,int a,int b){ (*static_cast<Fn*>(data))(a,b); };
        count=n; step=grain;
        next.store(0,std::memory_order_relaxed);
        remaining.reset(threads.size());
        generation.increment();
        generation.wake(INT_MAX);
        serve();
        while (uint32_t left=remaining.value()) remaining.wait(left);
        gate.check();
    }
};

// A batch of verified file reads can take longer than a compute tile.
// Keep one owner of the storage handle alive across layers, admit exactly
// one batch, and join on every return path, including stack unwinding.
struct FetchLane {
    Bell offered,completed;
    std::function<void()> job;
    std::exception_ptr error;
    bool exiting=false;
    std::thread thread;
    FetchLane():thread([this]{
        uint32_t seen=0;
        for (;;) {
            while (offered.value()==seen) offered.wait(seen);
            seen=offered.value();
            if (exiting) return;
            try { job(); } catch (...) { error=std::current_exception(); }
            completed.reset(seen);
            completed.wake(1);
        }
    }) {}
    void drain() {
        uint32_t target=offered.value();
        for (;;) {
            uint32_t last=completed.value();
            if (last==target) return;
            completed.wait(last);
        }
    }
    void finish() {
        drain();
        job=nullptr;
        if (error) std::rethrow_exception(error);
    }
    void submit(std::function<void()> fn) {
        require(!job && !error,"busy or poisoned fetch lane");
        job=std::move(fn);
        offered.increment();
        offered.wake(1);
    }
    ~FetchLane() {
        drain();
        exiting=true;
        offered.increment();
        offered.wake(1);
        thread.join();
    }
    struct Scope {
        FetchLane &lane;
        ~Scope() { lane.drain(); }
    };
};
