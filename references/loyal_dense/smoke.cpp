// SPDX-License-Identifier: GPL-3.0-or-later
// Independent CPU smoke with LoyalAI's pinned, patched llama.cpp.
#include "llama.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <numeric>
#include <vector>

static void json_text(const char *text, int len) {
    putchar('"');
    for (int i = 0; i < len; ++i) {
        const unsigned char c = text[i];
        if (c == '"' || c == '\\') putchar('\\');
        if (c < 32) printf("\\u%04x", unsigned(c));
        else putchar(c);
    }
    putchar('"');
}

int main(int argc, char **argv) {
    if (argc != 3) return 2;
    const char *prompt = nullptr;
    if (!strcmp(argv[2], "sum"))
        prompt = "<|im_start|>user\nWhat does this Python expression evaluate to? "
                 "Answer with the number only.\n\nsum(i*i for i in range(5))"
                 "<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n";
    if (!strcmp(argv[2], "square"))
        prompt = "<|im_start|>user\nWrite only one line of Python that returns the square of x "
                 "from a function. Do not use Markdown.<|im_end|>\n"
                 "<|im_start|>assistant\n<think>\n\n</think>\n\n";
    if (!prompt) return 2;
    llama_backend_init();
    auto mp = llama_model_default_params();
    mp.n_gpu_layers = 0;
    llama_model *model = llama_model_load_from_file(argv[1], mp);
    if (!model) return 3;
    auto cp = llama_context_default_params();
    cp.n_ctx = 16384;
    cp.n_batch = cp.n_ubatch = 128;
    cp.n_threads = cp.n_threads_batch = 6;
    cp.type_k = cp.type_v = GGML_TYPE_F16;
    cp.op_offload = cp.offload_kqv = false;
    cp.flash_attn_type = LLAMA_FLASH_ATTN_TYPE_ENABLED;
    auto *ctx = llama_init_from_model(model, cp);
    if (!ctx || llama_n_ctx_seq(ctx) != 16384) return 4;
    auto *vocab = llama_model_get_vocab(model);
    llama_token tokens[128];
    int count = llama_tokenize(vocab, prompt, int(strlen(prompt)), tokens, 128, false, true);
    if (count < 1) return 5;
    printf("{\n  \"prompt\": ");
    json_text(prompt, int(strlen(prompt)));
    printf(",\n  \"prompt_ids\": [");
    for (int i = 0; i < count; ++i) printf("%s%d", i ? ", " : "", tokens[i]);
    printf("],\n  \"steps\": [");
    auto *batch = llama_batch_ext_init(ctx);
    if (!batch) return 6;
    std::vector<int> order(llama_vocab_n_tokens(vocab));
    llama_pos pos = 0;
    bool stopped = false;
    for (int step = 0; step < 16; ++step) {
        llama_batch_ext_clear(batch);
        for (int i = 0; i < count; ++i, ++pos) {
            int idx = llama_batch_ext_add_token(batch, 0, tokens[i]);
            if (idx < 0 || !llama_batch_ext_set_pos(batch, idx, &pos)) return 7;
        }
        if (!llama_batch_ext_set_output_logits(batch, count - 1, true) ||
            llama_process(ctx, LLAMA_PROCESS_TYPE_DECODE, batch)) return 8;
        const float *logits = llama_get_logits_ith(ctx, -1);
        if (!logits || order.size() < 5) return 9;
        std::iota(order.begin(), order.end(), 0);
        for (int id : order) if (!std::isfinite(logits[id])) return 10;
        std::partial_sort(order.begin(), order.begin() + 5, order.end(), [logits](int a, int b) {
            return logits[a] != logits[b] ? logits[a] > logits[b] : a < b;
        });
        char piece[512];
        tokens[0] = order.front();
        count = 1;
        int n = llama_token_to_piece(vocab, tokens[0], piece, sizeof(piece), 0, true);
        if (n < 0) return 11;
        printf("%s\n    {\"token\": %d, \"piece\": ", step ? "," : "", tokens[0]);
        json_text(piece, n);
        printf(", \"top5_id_logit\": [");
        for (int i = 0; i < 5; ++i)
            printf("%s[%d, %.9g]", i ? ", " : "", order[i], logits[order[i]]);
        printf("]}");
        if (llama_vocab_is_eog(vocab, tokens[0])) {
            stopped = true;
            break;
        }
    }
    printf("\n  ],\n  \"eog\": %s\n}\n", stopped ? "true" : "false");
    llama_batch_ext_free(batch);
    llama_free(ctx);
    llama_model_free(model);
    llama_backend_free();
    return stopped ? 0 : 12;
}
