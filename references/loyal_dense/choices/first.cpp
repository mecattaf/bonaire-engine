// SPDX-License-Identifier: GPL-3.0-only
// One fixed prompt per process. Isolated Strix lab only, no console admission.
#include "llama.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <sys/utsname.h>

static const char *const prompts[] = {
#include "prompts.inc"
};
static_assert(sizeof(prompts) / sizeof(*prompts) == 12);

int main(int argc, char **argv) {
    struct utsname host{};
    if (argc != 3 || uname(&host) || strcmp(host.nodename, "strix-coordinator") ||
        strlen(argv[2]) != 1 || argv[2][0] < 'a' || argv[2][0] > 'l')
        return 2;
    const char *prompt = prompts[argv[2][0] - 'a'];
    llama_backend_init();
    auto mp = llama_model_default_params();
    mp.n_gpu_layers = 0;
    mp.load_mode = LLAMA_LOAD_MODE_MMAP;
    auto *model = llama_model_load_from_file(argv[1], mp);
    if (!model) return 3;
    auto cp = llama_context_default_params();
    cp.n_ctx = 16384;
    cp.n_batch = cp.n_ubatch = 64;
    cp.n_threads = cp.n_threads_batch = 6;
    cp.type_k = cp.type_v = GGML_TYPE_F16;
    cp.op_offload = cp.offload_kqv = false;
    cp.flash_attn_type = LLAMA_FLASH_ATTN_TYPE_ENABLED;
    auto *ctx = llama_init_from_model(model, cp);
    if (!ctx || llama_n_ctx_seq(ctx) != 16384) return 4;
    auto *vocab = llama_model_get_vocab(model);
    llama_token tokens[256], choices[4];
    int count = llama_tokenize(vocab, prompt, int(strlen(prompt)), tokens, 256, false, true);
    if (count < 1 || llama_vocab_n_tokens(vocab) != 248320) return 5;
    for (int j = 0; j < 4; ++j) {
        char label = char('A' + j), piece[16];
        if (llama_tokenize(vocab, &label, 1, &choices[j], 1, false, false) != 1 ||
            llama_token_to_piece(vocab, choices[j], piece, sizeof(piece), 0, true) != 1 ||
            label != piece[0]) return 6;
    }

    auto *batch = llama_batch_ext_init(ctx);
    if (!batch) return 7;
    for (int first = 0; first < count; first += 64) {
        llama_batch_ext_clear(batch);
        int n = std::min(count - first, 64);
        for (int i = 0; i < n; ++i) {
            llama_pos pos = first + i;
            int idx = llama_batch_ext_add_token(batch, 0, tokens[pos]);
            if (idx != i || !llama_batch_ext_set_pos(batch, idx, &pos)) return 8;
        }
        if (!llama_batch_ext_set_output_logits(batch, n - 1, true) ||
            llama_process(ctx, LLAMA_PROCESS_TYPE_DECODE, batch)) return 9;
    }
    const float *logits = llama_get_logits_ith(ctx, -1);
    if (!logits) return 10;
    int best = 0;
    for (int i = 0; i < 248320; ++i) {
        if (!std::isfinite(logits[i])) return 11;
        if (logits[i] > logits[best]) best = i;
    }
    char piece[1024];
    int size = llama_token_to_piece(vocab, best, piece, sizeof(piece), 0, true);
    if (size < 0) return 12;
    printf("{\"prompt_ids\":[");
    for (int i = 0; i < count; ++i) printf("%s%d", i ? "," : "", tokens[i]);
    printf("],\"token\":%d,\"logit\":%.9g,\"piece_hex\":\"", best, logits[best]);
    for (int i = 0; i < size; ++i) printf("%02x", (unsigned)(unsigned char)piece[i]);
    printf("\",\"answer_ids\":[%d,%d,%d,%d],\"answer_logits\":[",
           choices[0], choices[1], choices[2], choices[3]);
    for (int j = 0; j < 4; ++j) printf("%s%.9g", j ? "," : "", logits[choices[j]]);
    puts("]}");
    llama_batch_ext_free(batch);
    llama_free(ctx);
    llama_model_free(model);
    llama_backend_free();
    return fflush(stdout) || ferror(stdout) ? 13 : 0;
}
