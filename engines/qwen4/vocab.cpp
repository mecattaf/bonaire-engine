// SPDX-License-Identifier: GPL-3.0-only
// Test-only adapter for llama.cpp e07f2c6c. Use its actual Qwen tokenizer.
// Input FILE is an anonymous descriptor containing the verified GGUF directory.
#include "llama.h"
#include <cstdio>
#include <unistd.h>

static llama_model *open_vocab(int fd) {
    const int owned = dup(fd);
    if (owned < 0)
        return nullptr;
    FILE *f = fdopen(owned, "rb");
    if (f == nullptr) {
        close(owned);
        return nullptr;
    }
    llama_backend_init();
    auto mp = llama_model_default_params();
    mp.n_gpu_layers = 0;
    mp.vocab_only = true;
    auto model = llama_model_load_from_file_ptr(f, mp);
    fclose(f);
    if (model && llama_vocab_n_tokens(llama_model_get_vocab(model)) != 248320) {
        llama_model_free(model);
        return nullptr;
    }
    return model;
}

static void close_vocab(llama_model *model) {
    llama_model_free(model);
    llama_backend_free();
}

#include <iostream>
#include <iterator>
#include <string>
#include <vector>

int main(int argc, char **argv) {
    if (argc != 3)
        return 2;
    auto model = open_vocab(std::stoi(argv[1]));
    if (!model)
        return 3;
    auto v = llama_model_get_vocab(model);
    std::string mode(argv[2]);
    int rc = 0;
    if (mode == "eog") {
        for (int id = 0; id < llama_vocab_n_tokens(v); ++id)
            if (llama_vocab_is_eog(v, id))
                std::cout << id << '\n';
    } else if (mode == "encode") {
        std::string text(std::istreambuf_iterator<char>(std::cin), {});
        std::vector<llama_token> ids(text.size() + 16);
        const int n =
            llama_tokenize(v, text.data(), text.size(), ids.data(), ids.size(), false, true);
        if (n <= 0)
            rc = 4;
        else
            for (int i = 0; i < n; ++i)
                std::cout << ids[i] << '\n';
    } else if (mode == "decode") {
        std::vector<llama_token> ids;
        for (int i; std::cin >> i;) {
            if (i < 0 || i >= 248320)
                return 5;
            ids.push_back(i);
        }
        if (ids.empty() || !std::cin.eof())
            return 6;
        std::vector<char> buf(ids.size() * 64 + 1024);
        const int n =
            llama_detokenize(v, ids.data(), ids.size(), buf.data(), buf.size(), false, true);
        if (n < 0)
            rc = 7;
        else
            std::cout.write(buf.data(), n);
    } else
        rc = 8;
    close_vocab(model);
    return rc;
}
