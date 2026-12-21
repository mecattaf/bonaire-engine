// SPDX-License-Identifier: GPL-3.0-only
// Bounded, attended CPU probe for the exact original and same-size CHiPS.
#include "llama.h"
extern "C" {
#include "governor/governor.h"
#include "common/hash.h"
}
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fcntl.h>
#include <sys/stat.h>
#include <unistd.h>

struct Gate {
    const char *path;
    char boot[BNR_GOV_BOOT_MAX];
    uint64_t checked;
    bool stopped;
    bool ready(bool force) {
        if (stopped) return false;
        uint64_t now = bnr_monotonic_ns();
        if (!force && checked && now >= checked && now-checked < 100000000) return true;
        bnr_lease l{};
        bnr_telemetry t{};
        // Stop on any throttle instead of admitting work at reduced limits.
        if (!now || now < checked || bnr_lease_read(path, &l) ||
            bnr_lease_validate(&l, boot, bnr_monotonic_ns(), UINT64_C(5000000000)) ||
            l.level || l.idle_gap_ms || l.prefill_chunk_limit < 64 ||
            bnr_telemetry_read("/sys", "/proc", &t) ||
            !t.ps4_valid || !t.k10_valid || !t.fan_setpoint_valid ||
            !(t.ps4_c > 0 && t.ps4_c < 82 && t.k10_c > 0 && t.k10_c < 82) ||
            t.fan_setpoint_c != 80 || t.gpu_reset || t.mem_available < (432ull<<20)) {
            stopped = true;
            fprintf(stderr, "refused: need a fresh level-0 lease, cold sensors, 80 C target and free memory\n");
            return false;
        }
        checked = now;
        return true;
    }
};

static bool stop_graph(void *state) {
    return !static_cast<Gate *>(state)->ready(false);
}

static bool load_progress(float, void *state) {
    return !stop_graph(state);
}

static bool verify(int fd, Gate &gate, char hex[65]) {
    struct stat st{};
    if (fstat(fd, &st) || !S_ISREG(st.st_mode) || st.st_size != 6163839520LL) return false;
    bnr_sha256 sha;
    bnr_sha256_init(&sha);
    static unsigned char buf[1<<20];
    for (off_t pos=0; pos<st.st_size;) {
        if (!gate.ready(false)) return false;
        ssize_t got = pread(fd, buf, sizeof(buf), pos);
        if (got <= 0 || got > st.st_size-pos) return false;
        bnr_sha256_update(&sha,buf,got);
        pos += got;
    }
    unsigned char digest[32];
    bnr_sha256_final(&sha,digest);
    bnr_sha256_hex(digest,hex);
    return !strcmp(hex,"fd6c4ab8bad7bd626b70c14fe139818b2501c54ced96130672afc01aed8ec079") ||
           !strcmp(hex,"29d7703ed9cdf4e2a8bafc42e838972a6fe6179dbdcacd0dfdad39c1af8092cf");
}

int main(int argc, char **argv) {
    if (argc != 4 || (strcmp(argv[3],"square") && strcmp(argv[3],"sum"))) {
        fprintf(stderr,"usage: loyal-cpu-trial MODEL.gguf EXISTING_LEASE square|sum\n");
        return 2;
    }
    Gate gate{};
    gate.path=argv[2];
    bnr_telemetry before{};
    if (bnr_boot_id("/proc", gate.boot, sizeof(gate.boot)) || !gate.ready(true) ||
        bnr_telemetry_read("/sys","/proc",&before) || before.mem_available < (2048ull<<20)) return 40;
    int fd = open(argv[1],O_RDONLY|O_NOFOLLOW|O_NONBLOCK|O_CLOEXEC);
    char hex[65], path[64];
    if (fd < 0 || !verify(fd,gate,hex)) {
        fprintf(stderr,"model verification stopped\n");
        return gate.stopped ? 40 : 3;
    }
    snprintf(path,sizeof(path),"/proc/self/fd/%d",fd);
    if (!gate.ready(true)) return 40;
    llama_backend_init();
    auto mp = llama_model_default_params();
    mp.n_gpu_layers = 0;
    mp.load_mode = LLAMA_LOAD_MODE_MMAP;
    mp.progress_callback = load_progress;
    mp.progress_callback_user_data = &gate;
    auto *model = llama_model_load_from_file(path,mp);
    if (!model || !gate.ready(true)) return gate.stopped ? 40 : 4;
    auto cp = llama_context_default_params();
    cp.n_ctx = 16384;
    cp.n_batch = cp.n_ubatch = 64;
    cp.n_threads = cp.n_threads_batch = 6;
    cp.type_k = cp.type_v = GGML_TYPE_F16;
    cp.op_offload = cp.offload_kqv = false;
    cp.flash_attn_type = LLAMA_FLASH_ATTN_TYPE_ENABLED;
    cp.abort_callback = stop_graph;
    cp.abort_callback_data = &gate;
    auto *ctx = llama_init_from_model(model, cp);
    if (!ctx || llama_n_ctx_seq(ctx)!=16384) return gate.stopped ? 40 : 5;
    const char *prompt = !strcmp(argv[3],"square") ?
        "<|im_start|>user\nWrite only one line of Python that returns the square of x "
        "from a function. Do not use Markdown.<|im_end|>\n"
        "<|im_start|>assistant\n<think>\n\n</think>\n\n" :
        "<|im_start|>user\nWhat does this Python expression evaluate to? "
        "Answer with the number only.\n\nsum(i*i for i in range(5))"
        "<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n";
    auto *vocab = llama_model_get_vocab(model);
    llama_token tokens[64];
    int n = llama_tokenize(vocab,prompt,(int)strlen(prompt),tokens,64,false,true);
    auto *batch = llama_batch_ext_init(ctx);
    if (!batch || n<1 || n>64 || llama_vocab_n_tokens(vocab)!=248320) return 6;
    llama_pos pos = 0;
    bool done = false;
    for (int step=0; step<8; ++step) {
        if (!gate.ready(true)) return 40;
        llama_batch_ext_clear(batch);
        for (int i=0; i<n; ++i,++pos) {
            int idx=llama_batch_ext_add_token(batch,0,tokens[i]);
            if (idx<0 || !llama_batch_ext_set_pos(batch,idx,&pos)) return 7;
        }
        uint64_t start=bnr_monotonic_ns();
        if (!llama_batch_ext_set_output_logits(batch,n-1,true) ||
            llama_process(ctx,LLAMA_PROCESS_TYPE_DECODE,batch)) return gate.stopped ? 40 : 8;
        const float *logits=llama_get_logits_ith(ctx,-1);
        if (!gate.ready(true)) return 40;
        if (!logits) return 9;
        int best=0;
        for (int i=0; i<248320; ++i) {
            if (!std::isfinite(logits[i])) return 10;
            if (logits[i]>logits[best]) best=i;
        }
        done=llama_vocab_is_eog(vocab,best);
        printf("{\"cpu_only\":true,\"console_qualified\":false,\"sha256\":\"%s\","
               "\"case\":\"%s\",\"step\":%d,\"input_tokens\":%d,\"token\":%d,"
               "\"logit\":%.9g,\"eog\":%s,\"elapsed_ms\":%.3f}\n",
               hex,argv[3],step,n,best,logits[best],done?"true":"false",
               (bnr_monotonic_ns()-start)*1e-6);
        if (fflush(stdout) || ferror(stdout)) return 11;
        if (done) break;
        tokens[0]=best;
        n=1;
    }
    llama_batch_ext_free(batch);
    llama_free(ctx);
    llama_model_free(model);
    llama_backend_free();
    close(fd);
    return done ? 0 : 12;
}
