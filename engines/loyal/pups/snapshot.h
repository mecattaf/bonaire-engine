// SPDX-License-Identifier: GPL-3.0-only
// Strix lab only. No raw struct dumps, free-form sizes, self-authenticating
// headers or serialized pointers. Load only into a new model. A failed
// check discards the entire instance before another forward pass.
#pragma once
#ifndef PUPS_LAB
#error snapshot experiments require private isolated lab storage
#endif

namespace prefix {
struct Stream {
    Gate &gate;
    int fd=-1;
    const bool saving;
    size_t bytes=0;
    bnr_sha256 h;

    Stream(Gate &g,const char *path,bool save):gate(g),saving(save) {
        bnr_sha256_init(&h);
        int mode=save ? (O_WRONLY|O_EXCL|O_CREAT) : O_RDONLY;
        fd=open(path,mode|O_NOFOLLOW|O_NONBLOCK|O_CLOEXEC,0600);
        require(fd>=0,"snapshot open");
    }
    Stream(const Stream &)=delete;
    ~Stream() { if (fd>=0) ::close(fd); }

    void transfer(void *data,size_t size) {
        auto p=static_cast<uint8_t *>(data);
        while (size) {
            gate.check();
            size_t n=std::min<size_t>(MiB,size);
            require((saving ? write(fd,p,n) : read(fd,p,n))==ssize_t(n),"snapshot short transfer");
            bnr_sha256_update(&h,p,n);
            bytes+=n;
            p+=n;
            size-=n;
        }
    }
    void finish(const char *trusted,char *hex) {
        struct stat st{};
        require(!fstat(fd,&st) && S_ISREG(st.st_mode) && size_t(st.st_size)==bytes,
                "snapshot length");
        unsigned char digest[32];
        bnr_sha256_final(&h,digest);
        bnr_sha256_hex(digest,hex);
        if (saving) require(!fsync(fd),"snapshot sync");
        else require(trusted && !strcmp(hex,trusted),"snapshot digest");
        int f=fd;
        fd=-1;
        require(!::close(f),"snapshot close");
        gate.check();
    }
};

inline void ring(Stream &s,Conv &c,int position) {
    // All rings start at zero and advance exactly once per position.
    if (!s.saving) c.next=position%(3*c.dilation);
    require(c.next==position%(3*c.dilation),"snapshot ring position");
    s.transfer(c.history.data(),c.history.size()*sizeof(float));
}

template<class Model>
void snapshot(Model &m,const std::vector<int> &ids,int n,int chunk,
              const char *path,bool save,const char *trusted) {
    auto before=bnr_monotonic_ns();
    require(n>0 && n<int(ids.size()) && ids.size()<=LOYAL_INDEX_CONTEXT &&
            m.position==(save?n:0),"snapshot position");
    char executable[65];
    require(!bnr_sha256_file("/proc/self/exe",executable),"snapshot executable");
    // This static executable pins all weights, prepared file checksums and
    // numeric code. Include the exact input IDs, even across role changes.
    string expected=string("PUPS-CPU-V2-STATE-1\n")+executable+"\n"+
                    std::to_string(chunk)+"\n"+std::to_string(n)+"\n";
    expected.append(reinterpret_cast<const char *>(ids.data()),n*sizeof(int));
    Stream s(m.pool.gate,path,save);
    struct stat st{};
    require(!fstat(s.fd,&st) && S_ISREG(st.st_mode) && st.st_uid==getuid() &&
            !(st.st_mode&0077) && st.st_nlink==1,"snapshot private regular file");
    auto header=expected;
    s.transfer(header.data(),header.size());
    require(header==expected,"snapshot identity");
    for (auto &a:m.attention) {
        if (!save) a.index.count=n;
        require(a.index.count==uint32_t(n),"snapshot index count");
        s.transfer(a.kv.data(),size_t(n)*1024*sizeof(uint16_t));
        s.transfer(a.index.keys,size_t(n/4)*sizeof(a.index.keys[0]));
        s.transfer(a.index.tail,size_t(n%4)*sizeof(a.index.tail[0]));
    }
    for (auto &d:m.delta) {
        s.transfer(d.state.data(),d.state.size()*sizeof(float));
        ring(s,d.conv,n);
    }
    ring(s,m.ple.conv,n);
    // Derive lexical history from the authenticated IDs with EOS reset.
    loyal_history history=LOYAL_HISTORY_INIT;
    uint32_t rows[16];
    for (int i=0;i<n;++i)
        require(!loyal_ngram_ids(&history,ids[i],rows),"snapshot lexical input");
    if (save) require(history.prev==m.ple.history.prev && history.older==m.ple.history.older,
                      "snapshot lexical history");
    char hex[65];
    s.finish(trusted,hex);
    m.ple.history=history;
    m.position=n;
    printf("{\"snapshot\":\"%s\",\"tokens\":%d,\"bytes\":%zu,\"sha256\":\"%s\","
           "\"io_ms\":%.3f,\"expert_bytes_before\":%llu,\"console_qualified\":false}\n",
           save?"save":"restore",n,s.bytes,hex,(bnr_monotonic_ns()-before)/1.e6,
           (unsigned long long)m.experts.storage.bytes());
    fflush(stdout);
}
} // namespace prefix
