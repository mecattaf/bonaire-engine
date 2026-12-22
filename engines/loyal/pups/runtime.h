// SPDX-License-Identifier: GPL-3.0-only
#pragma once
extern "C" {
#include "governor/governor.h"
#include "common/hash.h"
#include "engines/loyal/cache.h"
#include "engines/loyal/storage/storage.h"
#include "engines/loyal/index.h"
}
#include <algorithm>
#include <array>
#include <atomic>
#include <chrono>
#include <cmath>
#include <condition_variable>
#include <cstdio>
#include <cstring>
#include <fcntl.h>
#include <functional>
#include <future>
#include <immintrin.h>
#include <map>
#include <memory>
#include <mutex>
#include <numeric>
#include <stdexcept>
#include <string>
#include <sys/resource.h>
#include <sys/stat.h>
#include <thread>
#include <unistd.h>
#include <vector>

using Bytes = std::vector<uint8_t>;
using Row = std::vector<float>;
using std::string;
constexpr int D=2048, V=248320, B=64, H=4*D;
constexpr uint64_t MiB = 1u<<20;

inline void require(bool ok, const char *why) {
    if (!ok) throw std::runtime_error(why);
}

// The monitor also runs while a kernel read is blocked. A pending pread on
// hard NFS can outlive a stop. Never start the next batch or publish results.
struct Gate {
    const char *lease;
    char boot[BNR_GOV_BOOT_MAX]{};
    uint64_t available=0;
    std::atomic<bool> stop{false}, done{false};
    std::thread monitor;
    static constexpr uint64_t max_age=UINT64_C(5000000000);
    std::atomic<uint64_t> issued{0};

    bool revoked() {
        if (stop) return true;
        uint64_t last=issued.load();
        uint64_t now=bnr_monotonic_ns();
        if (!last || now<last || now-last>max_age) stop=true;
        return stop;
    }

    static bool sensors(bnr_telemetry &t) {
        return !bnr_telemetry_read("/sys","/proc",&t) &&
               t.ps4_valid && t.k10_valid && t.fan_setpoint_valid &&
               t.ps4_c>0 && t.ps4_c<82 && t.k10_c>0 && t.k10_c<82 &&
               t.fan_setpoint_c==80 && !t.gpu_reset && t.mem_available>=432*MiB;
    }

    bool valid(bool first=false) {
        bnr_lease l{};
        bnr_telemetry t{};
        if (bnr_lease_read(lease, &l) ||
            bnr_lease_validate(&l, boot, bnr_monotonic_ns(), max_age) ||
            l.level || l.idle_gap_ms || l.prefill_chunk_limit < B ||
            !sensors(t)) return false;
        // Revalidate after telemetry. Never bridge a gap or reenable a
        // lane after a stalled monitor or an observed expiry.
        if (bnr_lease_validate(&l,boot,bnr_monotonic_ns(),max_age) ||
            (!first && revoked())) return false;
        issued=l.monotonic_ns;
        if (first) available=t.mem_available;
        return true;
    }
    void budget() {
        check();
        bnr_telemetry t{};
        if (!sensors(t)) stop=true;
        check();
        available=std::min(available,t.mem_available);
    }
    void check() { require(!revoked(), "admission withdrawn"); }
    static int cancelled(void *p) { return static_cast<Gate *>(p)->revoked(); }
    explicit Gate(const char *path): lease(path) {}
    bool start() {
        if (bnr_boot_id("/proc",boot,sizeof(boot)) || !valid(true)) return false;
        monitor=std::thread([this] {
            while (!done) {
                std::this_thread::sleep_for(std::chrono::milliseconds(50));
                if (!valid()) { stop=true; return; }
            }
        });
        return true;
    }
    ~Gate() {
        done=true;
        if (monitor.joinable()) monitor.join();
    }
};

#include "linux_pool.h"
#ifdef PUPS_LEGACY_POOL
// One owner, five persistent compute workers. A tile is independent across
// output rows. Every reduction retains the same order across chunk sizes.
struct Workers {
    Gate &gate;
    std::mutex lock;
    std::condition_variable start, finish;
    std::vector<std::thread> threads;
    std::function<void(int,int)> work;
    std::atomic<int> next{0};
    int count=0, step=0, pending=0;
    unsigned epoch=0;
    bool exit=false;

    void serve() {
        while (!gate.revoked()) {
            int i=next.fetch_add(step, std::memory_order_relaxed);
            if (i>=count) break;
            work(i,std::min(i+step,count));
        }
    }
    void worker() {
        unsigned seen=0;
        std::unique_lock<std::mutex> l(lock);
        for (;;) {
            start.wait(l,[&]{return exit || seen!=epoch;});
            if (exit) return;
            seen=epoch;
            l.unlock();
            serve();
            l.lock();
            if (!--pending) finish.notify_one();
        }
    }
    void close() {
        { std::lock_guard<std::mutex> l(lock); exit=true; }
        start.notify_all();
        for (auto &t:threads) t.join();
    }
    explicit Workers(Gate &g):gate(g) {
        try {
            threads.reserve(5);
            for (int i=0;i<5;i++) threads.emplace_back([this]{worker();});
        } catch (...) { close(); throw; }
    }
    ~Workers() { close(); }
    template<class Fn> void run(int n, int grain, Fn fn) {
        gate.check();
        if (n<=grain) { fn(0,n); gate.check(); return; }
        std::unique_lock<std::mutex> l(lock);
        work=fn;
        count=n; step=grain; next=0; pending=threads.size(); ++epoch;
        l.unlock();
        start.notify_all();
        serve();
        l.lock();
        finish.wait(l,[&]{return !pending;});
        work=nullptr;
        gate.check();
    }
};

#else
using Workers=TilePool;
#endif

struct File {
    int fd;
    File(const string &path, uint64_t size) {
        fd=open(path.c_str(), O_RDONLY|O_NOFOLLOW|O_NONBLOCK|O_CLOEXEC);
        struct stat st{};
        if (fd<0 || fstat(fd,&st) || !S_ISREG(st.st_mode) || uint64_t(st.st_size)!=size) {
            if (fd>=0) ::close(fd);
            throw std::runtime_error("invalid input "+path);
        }
    }
    File(const File &)=delete;
    ~File() { ::close(fd); }
    void read(void *dst,size_t bytes,uint64_t offset) const {
        require(pread(fd,dst,bytes,offset)==ssize_t(bytes),"short model read");
    }
};

inline Bytes verified(Gate &g, const string &path, size_t size, const char *sha) {
    File file(path,size);
    Bytes dst(size);
    bnr_sha256 h;
    bnr_sha256_init(&h);
    for (size_t i=0;i<size;i+=MiB) {
        g.check();
        size_t n=std::min<size_t>(MiB,size-i);
        file.read(dst.data()+i,n,i);
        bnr_sha256_update(&h,dst.data()+i,n);
    }
    uint8_t sum[32];
    char hex[65];
    bnr_sha256_final(&h,sum);
    bnr_sha256_hex(sum,hex);
    require(!strcmp(hex,sha),"weight checksum");
    return dst;
}

#ifdef PUPS_STAGE_LAB
#if !defined(PUPS_LAYER_LAB) || !defined(PUPS_LAB) || defined(PUPS_LAYER_CANDIDATE)
#error private CPU staging experiment requires the mock layer build
#endif
#include "engines/loyal/linux_lab/reader.h"
#endif
struct Storage {
    std::unique_ptr<loyal_storage,decltype(&loyal_storage_close)> ptr;
#ifdef PUPS_STAGE_LAB
    std::unique_ptr<loyal_stage,decltype(&loyal_stage_close)> stage{nullptr,loyal_stage_close};
    Storage(Gate &g, const string &path, bool pages, int depth, loyal_io_mode mode,
            loyal_io_backend backend=LOYAL_IO_POSIX):ptr(nullptr,loyal_storage_close) {
        require(depth==4 && mode==LOYAL_IO_RANDOM && backend==LOYAL_IO_POSIX &&
                !getenv("PUPS_FUSED") && !getenv("PUPS_INPUT_STATS"),"isolated stage probe");
        if (pages) {
            ptr.reset(loyal_storage_open_checked(path.c_str(),true,backend,mode,depth,Gate::cancelled,&g));
            require(bool(ptr),"cannot open verified pages");
        } else {
            stage.reset(loyal_stage_open(path.c_str(),depth,0,Gate::cancelled,&g));
            require(bool(stage),"cannot open staging reader");
        }
    }
#else
    Storage(Gate &g, const string &path, bool pages, int depth, loyal_io_mode mode,
            loyal_io_backend backend=LOYAL_IO_POSIX):
        ptr(loyal_storage_open_checked(path.c_str(),pages,backend,mode,depth,
                                       Gate::cancelled,&g),loyal_storage_close) {
        require(bool(ptr),"cannot open verified storage");
    }
#endif
    void close() {
#ifdef PUPS_STAGE_LAB
        if (stage) {
            require(!loyal_stage_close_checked(stage.release()),"stage shutdown");
            return;
        }
#endif
        require(!loyal_storage_close_checked(ptr.release()),"storage shutdown");
    }
    void read(const uint32_t *ids, int n, uint8_t *dst) {
#ifdef PUPS_STAGE_LAB
        if (stage) {
            require(!loyal_stage_read_many(stage.get(),ids,n,dst),"stage read or checksum");
            return;
        }
#endif
        require(!loyal_storage_read_many(ptr.get(),ids,n,dst),"storage read or checksum");
    }
    uint64_t bytes() const {
#ifdef PUPS_STAGE_LAB
        if (stage) return loyal_stage_bytes(stage.get());
#endif
        return loyal_storage_stats(ptr.get())->logical_bytes;
    }
};
