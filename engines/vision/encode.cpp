// SPDX-License-Identifier: GPL-3.0-only
// Internal CPU helper for engines.vision.decode, using the pinned llama.cpp
// mtmd API and the original GGUF vocabulary. Binary output goes to a pipe.
#include "llama.h"
#include "mtmd-helper.h"
#include "mtmd.h"
#include <cstdio>
#include <iostream>
#include <string>
#include <vector>

static bool write_bytes(const void *p, size_t n) {
    return p && std::fwrite(p, 1, n, stdout) == n;
}

static int encode(llama_model *model, const char *projector, const char *path, const char *query) {
    auto params = mtmd_context_params_default();
    params.use_gpu = false;
    params.warmup = false;
    params.n_threads = 8;
    auto *ctx = mtmd_init_from_file(projector, model, params);
    if (!ctx) return 2;
    auto wrapper = mtmd_helper_bitmap_init_from_file(ctx, path, false, mtmd_helper_init_opt_default());
    if (!wrapper.bitmap || wrapper.video_ctx) return 3;
    const mtmd_bitmap *bmp = wrapper.bitmap;
    const std::string prompt = std::string("<|start_of_role|>user<|end_of_role|>") +
        mtmd_default_marker() + query + "<|end_of_text|>\n<|start_of_role|>assistant<|end_of_role|>";
    mtmd_input_text text{prompt.c_str(), prompt.size(), true, true};
    auto *chunks = mtmd_input_chunks_init();
    if (mtmd_tokenize(ctx, chunks, &text, &bmp, 1)) return 4;
    size_t count = 0;
    for (size_t i = 0; i < mtmd_input_chunks_size(chunks); ++i) {
        const auto *chunk = mtmd_input_chunks_get(chunks, i);
        size_t n = mtmd_input_chunk_get_n_tokens(chunk);
        if (!n || n > 16384 - count) return 5;
        count += n;
        bool image = mtmd_input_chunk_get_type(chunk) == MTMD_INPUT_CHUNK_TYPE_IMAGE;
        int32_t size = image ? -int32_t(n) : int32_t(n);
        if (!write_bytes(&size, sizeof(size))) return 6;
        if (image) {
            if (mtmd_encode_chunk(ctx, chunk)) return 7;
            if (!write_bytes(mtmd_get_output_embd(ctx), n * 20480 * sizeof(float))) return 8;
        } else {
            size_t len = 0;
            auto *ids = mtmd_input_chunk_get_tokens_text(chunk, &len);
            if (len != n || !write_bytes(ids, len * sizeof(llama_token))) return 9;
        }
    }
    mtmd_input_chunks_free(chunks);
    mtmd_bitmap_free(wrapper.bitmap);
    mtmd_free(ctx);
    return std::fflush(stdout) != 0;
}

static int decode(const llama_vocab *vocab) {
    std::vector<llama_token> ids;
    llama_token id;
    while (std::cin >> id) {
        if (id < 0 || id >= llama_vocab_n_tokens(vocab) || ids.size() >= 16384) return 10;
        ids.push_back(id);
    }
    if (!std::cin.eof() || ids.empty()) return 11;
    std::vector<char> buf(ids.size()*256);
    int n = llama_detokenize(vocab, ids.data(), ids.size(), buf.data(), buf.size(), true, true);
    return n < 0 || !write_bytes(buf.data(), n);
}

int main(int argc, char **argv) {
    if (argc != 5 && argc != 2) return 12;
    llama_backend_init();
    auto mp = llama_model_default_params();
    mp.n_gpu_layers = 0;
    mp.vocab_only = argc == 2;
    mp.use_extra_bufts = false;
    auto *model = llama_model_load_from_file(argv[1], mp);
    if (!model || (argc == 5 && llama_model_n_embd_inp(model) != 20480)) return 13;
    const auto *vocab = llama_model_get_vocab(model);
    std::fprintf(stderr, "eos=%d\n", llama_vocab_eos(vocab));
    int rc = argc == 5 ? encode(model, argv[2], argv[3], argv[4]) : decode(vocab);
    llama_model_free(model);
    llama_backend_free();
    return rc;
}
