// SPDX-License-Identifier: GPL-3.0-or-later
// Thin CPU fixture over pinned Prism vocabulary and full common Jinja APIs.
// It creates no inference context and never calls encode/decode/model eval.
#include "llama.h"
#include "ggml-backend.h"
#include "chat.h"
#include "json.h"
#include <fstream>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <string>
#include <vector>

using json = common_json;

static std::string read_file(const std::string & path, size_t limit) {
    std::ifstream file(path, std::ios::binary);
    if (!file) throw std::runtime_error("cannot open fixture input");
    std::string value(limit + 1, '\0');
    file.read(value.data(), value.size());
    value.resize(file.gcount());
    if (value.size() > limit) throw std::runtime_error("fixture input exceeds bound");
    return value;
}

static std::string hex_bytes(const std::string & bytes) {
    const char * digits = "0123456789abcdef";
    std::string out;
    for (unsigned char c : bytes) { out += digits[c >> 4]; out += digits[c & 15]; }
    return out;
}

static std::string piece(const llama_vocab * vocab, llama_token id) {
    int32_t needed = llama_token_to_piece(vocab, id, nullptr, 0, 0, true);
    if (needed == std::numeric_limits<int32_t>::min()) throw std::runtime_error("piece overflow");
    if (needed >= 0) return {};
    std::string result(-needed, '\0');
    int32_t count = llama_token_to_piece(vocab, id, result.data(), result.size(), 0, true);
    if (count != int32_t(result.size())) throw std::runtime_error("piece size changed");
    return result;
}

static json tokenize(const llama_vocab * vocab, const std::string & text, bool parse_special) {
    if (text.size() > 65536) throw std::runtime_error("token fixture too large");
    int32_t needed = llama_tokenize(vocab, text.data(), text.size(), nullptr, 0, false, parse_special);
    if (needed == std::numeric_limits<int32_t>::min() || needed > 0)
        throw std::runtime_error("token size query failed");
    std::vector<llama_token> ids(-needed);
    int32_t count = llama_tokenize(vocab, text.data(), text.size(), ids.data(), ids.size(), false, parse_special);
    if (count != int32_t(ids.size())) throw std::runtime_error("token count changed");
    json parts = json::array();
    std::string decoded;
    for (llama_token id : ids) { auto bytes = piece(vocab, id); parts.push_back(hex_bytes(bytes)); decoded += bytes; }
    return {{"ids", ids}, {"piece_bytes_hex", parts}, {"decoded_bytes_hex", hex_bytes(decoded)}};
}

int main(int argc, char ** argv) {
    try {
        if (argc != 5) throw std::runtime_error("usage: fixture VOCAB_OR_MODEL CASES_JSON TEMPLATE OUTPUT_JSON");
        auto cases = json::parse(read_file(argv[2], 1 << 20));
        auto template_text = read_file(argv[3], 1 << 20);
        llama_backend_init(); // Only the compiled-in CPU backend is permitted below.
        json devices = json::array();
        for (size_t i = 0; i < ggml_backend_dev_count(); ++i) {
            auto device = ggml_backend_dev_get(i);
            if (ggml_backend_dev_type(device) != GGML_BACKEND_DEVICE_TYPE_CPU)
                throw std::runtime_error("fixture refuses any non-CPU backend");
            devices.push_back(ggml_backend_dev_name(device));
        }
        auto params = llama_model_default_params();
        params.vocab_only = true;
        params.load_mode = LLAMA_LOAD_MODE_NONE;
        params.n_gpu_layers = 0;
        params.use_extra_bufts = false;
        params.load_mtp = false;
        auto * model = llama_model_load_from_file(argv[1], params);
        if (!model) throw std::runtime_error("native vocabulary-only load failed");
        const auto * vocab = llama_model_get_vocab(model);
        auto bos = piece(vocab, llama_vocab_bos(vocab));
        auto eos = piece(vocab, llama_vocab_eos(vocab));
        auto templates = common_chat_templates_init(nullptr, template_text, bos, eos);
        json result = {{"schema_version", 1}, {"vocab_only", true}, {"load_mode", "none"},
            {"context_created", false}, {"contains_model_execution", false},
            {"cpu_backend_devices", devices}, {"vocabulary_size", llama_vocab_n_tokens(vocab)},
            {"token_cases", json::array()}, {"chat_cases", json::array()}};
        for (const auto & item : cases.at("token_cases")) {
            auto got = tokenize(vocab, item.at("text").get<std::string>(), item.at("parse_special").get<bool>());
            got["name"] = item.at("name");
            result["token_cases"].push_back(got);
        }
        for (const auto & item : cases.at("chat_cases")) {
            json got = {{"name", item.at("name")}};
            try {
                common_chat_templates_inputs input;
                input.use_jinja = true;
                input.messages = common_chat_msgs_parse_oaicompat(item.at("messages"));
                input.add_generation_prompt = item.value("add_generation_prompt", true);
                if (item.contains("enable_thinking")) input.enable_thinking = item.at("enable_thinking").get<bool>();
                // This explicit field is the concrete capability missing from
                // the upstream test-chat-template common-path CLI arguments.
                auto rendered = common_chat_templates_apply(templates.get(), input).prompt.str();
                got["rendered_utf8"] = rendered;
                got["tokens"] = tokenize(vocab, rendered, true);
                got["error"] = false;
            } catch (const std::exception &) {
                got["error"] = true;
            }
            result["chat_cases"].push_back(got);
        }
        result["eog_ids"] = json::array();
        for (llama_token id = 0; id < llama_vocab_n_tokens(vocab); ++id)
            if (llama_vocab_is_eog(vocab, id)) result["eog_ids"].push_back(id);
        result["selected_ids"] = json::array();
        for (llama_token id : cases.at("selected_ids").get<std::vector<llama_token>>()) {
            if (id < 0 || id >= llama_vocab_n_tokens(vocab)) throw std::runtime_error("selected ID out of range");
            result["selected_ids"].push_back({{"id", id}, {"text", llama_vocab_get_text(vocab, id)},
                {"attributes", int(llama_vocab_get_attr(vocab, id))}, {"eog", llama_vocab_is_eog(vocab, id)},
                {"piece_bytes_hex", hex_bytes(piece(vocab, id))}});
        }
        auto maps = read_file("/proc/self/maps", 4 << 20);
        result["source_file_mapping_present"] = maps.find(argv[1]) != std::string::npos;
        std::ofstream out(argv[4]);
        if (!out) throw std::runtime_error("cannot open output");
        out << result.dump(2) << '\n';
        llama_model_free(model);
        llama_backend_free();
        return 0;
    } catch (const std::exception & error) {
        std::cerr << error.what() << '\n';
        return 10;
    }
}
