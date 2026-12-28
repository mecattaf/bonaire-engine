// SPDX-License-Identifier: GPL-3.0-only
// Local comparison reader for ggml-org/llama.cpp e07f2c6c (MIT).
// CPU-only, one position per call. Instrumentation invalidates throughput.
#include "ggml-backend.h"
#include "llama.h"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>

namespace fs = std::filesystem;
struct capture {
    fs::path dir;
    int pos = 0;
    int count = 0;
    std::array<unsigned char, 320> ids{};
    bool bad = false;
};

static bool inspect(ggml_tensor *t, bool ask, void *context) {
    auto &c = *static_cast<capture *>(context);
    int layer = -1;
    const bool route = std::sscanf(t->name, "ffn_moe_topk-%d", &layer) == 1;
    const std::string name(t->name);
    const bool row = c.pos < 2 && (name.find("l_last-") == 0 || name == "h_nextn" ||
                                   name == "result_norm" || name == "linear_attn_out-0");
    if (ask)
        return route || row;
    if (route) {
        if (layer != c.count || layer >= 40 || t->type != GGML_TYPE_I32 || ggml_nelements(t) != 8 ||
            t->nb[0] != sizeof(int32_t)) {
            c.bad = true;
            return false;
        }
        int32_t ids[8];
        ggml_backend_tensor_get(t, ids, 0, sizeof(ids));
        for (int i = 0; i < 8; ++i) {
            if (ids[i] < 0 || ids[i] > 255 || std::find(ids, ids + i, ids[i]) != ids + i) {
                c.bad = true;
                return false;
            }
            c.ids[8 * layer + i] = static_cast<unsigned char>(ids[i]);
        }
        ++c.count;
    } else if (row && t->type == GGML_TYPE_F32 && ggml_is_contiguous(t)) {
        const auto n = ggml_nbytes(t);
        std::vector<char> data(n);
        ggml_backend_tensor_get(t, data.data(), 0, n);
        std::ofstream out(c.dir / (std::to_string(c.pos) + "-" + name + ".f32"), std::ios::binary);
        out.write(data.data(), n);
        if (!out)
            c.bad = true;
    }
    return true;
}

int main(int argc, char **argv) {
    if (argc != 5) {
        std::cerr << "arguments: GGUF NEW_DIRECTORY PREDICTIONS TEXT\n";
        return 2;
    }
    capture c;
    c.dir = argv[2];
    const int steps = std::stoi(argv[3]);
    const std::string text = argv[4];
    if (steps < 1 || steps > 1024 || text.empty() || text.size() > 16384 ||
        !fs::create_directory(c.dir))
        return 2;
    llama_backend_init();
    auto mp = llama_model_default_params();
    mp.n_gpu_layers = 0;
    auto model = llama_model_load_from_file(argv[1], mp);
    if (!model)
        return 3;
    auto vocab = llama_model_get_vocab(model);
    const int n = llama_vocab_n_tokens(vocab);
    if (n != 248320)
        return 4;
    const int len = -llama_tokenize(vocab, text.data(), text.size(), nullptr, 0, false, true);
    if (len < 1 || len + steps - 1 > 2048)
        return 5;
    std::vector<llama_token> ids(len);
    if (llama_tokenize(vocab, text.data(), text.size(), ids.data(), len, false, true) != len)
        return 6;
    auto cp = llama_context_default_params();
    cp.n_ctx = 2048;
    cp.n_batch = 32;
    cp.n_ubatch = 32;
    cp.n_threads = cp.n_threads_batch = 8;
    cp.cb_eval = inspect;
    cp.cb_eval_user_data = &c;
    auto ctx = llama_init_from_model(model, cp);
    if (!ctx)
        return 7;
    auto batch = llama_batch_ext_init(ctx);
    if (!batch)
        return 8;
    std::ofstream routes(c.dir / "routes.u8", std::ios::binary);
    std::ofstream tokens(c.dir / "tokens.txt");
    std::ofstream predictions(c.dir / "predictions.txt");
    std::ofstream answer(c.dir / "answer.txt");
    for (int p = 0; p < len + steps - 1; ++p) {
        c.pos = p;
        c.count = 0;
        llama_batch_ext_clear(batch);
        const int idx = llama_batch_ext_add_token(batch, 0, ids.at(p));
        if (idx != 0 || !llama_batch_ext_set_pos(batch, idx, &p) ||
            !llama_batch_ext_set_output_logits(batch, idx, true))
            return 9;
        if (llama_process(ctx, LLAMA_PROCESS_TYPE_DECODE, batch))
            return 10;
        const float *logits = llama_get_logits_ith(ctx, -1);
        if (!logits || c.bad || c.count != 40) {
            std::cerr << "bad observations pos=" << p << " layers=" << c.count << "\n";
            return 11;
        }
        if (!std::all_of(logits, logits + n, [](float x) { return std::isfinite(x); }))
            return 12;
        auto id = static_cast<llama_token>(std::max_element(logits, logits + n) - logits);
        tokens << ids.at(p) << '\n';
        predictions << id << '\n';
        routes.write(reinterpret_cast<const char *>(c.ids.data()), c.ids.size());
        if (p < 3 || (p >= len - 1 && p < len + 3)) {
            std::ofstream out(c.dir / (std::to_string(p) + "-logits.f32"), std::ios::binary);
            if (!out.write(reinterpret_cast<const char *>(logits), n * sizeof(float)))
                return 13;
        }
        if (p >= len - 1) {
            ids.push_back(id);
            char buf[16384];
            int bytes = llama_token_to_piece(vocab, id, buf, sizeof(buf), 0, true);
            if (bytes < 0)
                return 14;
            answer.write(buf, bytes);
            if (llama_vocab_is_eog(vocab, id))
                break;
        }
    }
    routes.close();
    tokens.close();
    predictions.close();
    answer.close();
    if (!routes || !tokens || !predictions || !answer)
        return 15;
    llama_batch_ext_free(batch);
    llama_free(ctx);
    llama_model_free(model);
    llama_backend_free();
    std::cout << "{\"prompt\":" << len << ",\"generated\":" << ids.size() - len
              << ",\"positions\":" << c.pos + 1 << "}\n";
}
