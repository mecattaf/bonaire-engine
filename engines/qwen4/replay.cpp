// SPDX-License-Identifier: GPL-3.0-only
// One cache per packed stride, including eight simultaneous placements.
// Only 'oracle' sees future selections. Counts are application requests.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <iterator>
#include <limits>
#include <stdexcept>
#include <string>
#include <vector>

constexpr int experts = 256, layers = 40, count = experts * layers;
constexpr int bytes[] = {1769472, 2039808};
constexpr int wide[] = {0, 1, 2, 3, 4, 7, 10, 13, 16, 19, 22, 25, 28, 31, 34, 35, 36, 37, 38, 39};

struct Step {
    std::array<int, 8> ids;
    std::array<int, 8> future;
    int bank;
    bool prompt;
};

std::vector<Step> load(std::string path, int prompt, int width) {
    std::ifstream in(path, std::ios::binary);
    std::vector<uint8_t> v(std::istreambuf_iterator<char>(in), {});
    if ((width != 40 && width != 41) || v.size() % (8 * width) || prompt < 1 ||
        int(v.size() / (8 * width)) <= prompt || v.size() > 8 * 41 * 16384) {
        throw std::invalid_argument("invalid trace or prompt count");
    }
    std::vector<Step> result;
    for (int p = 0; p < int(v.size() / (8 * width)); ++p) {
        for (int l = 0; l < layers; ++l) {
            Step s{};
            s.prompt = p < prompt;
            s.bank = std::binary_search(std::begin(wide), std::end(wide), l);
            for (int k = 0; k < 8; ++k) {
                int id = l * 256 + v[8 * (p * width + l) + k];
                if (std::find(s.ids.begin(), s.ids.begin() + k, id) != s.ids.begin() + k)
                    throw std::invalid_argument("duplicate expert");
                s.ids[k] = id;
            }
            result.push_back(s);
        }
    }
    std::array<int, count> next{};
    next.fill(std::numeric_limits<int>::max());
    for (int i = int(result.size()) - 1; i >= 0; --i) {
        for (int k = 0; k < 8; ++k) {
            int id = result[i].ids[k];
            result[i].future[k] = next[id];
            next[id] = i;
        }
    }
    return result;
}

void replay(const std::vector<Step> &steps, int a, int b, int half, bool oracle) {
    std::array<int, count> slot, last;
    std::array<double, count> score{};
    slot.fill(-1);
    last.fill(-1);
    std::vector<int> active[2];
    const int cap[] = {a, b};
    // Scores share an exponential base. Renormalize periodically to stay finite.
    double weight = 1;
    double factor = half ? std::exp2(1.0 / half) : 1;
    int reads[2][2]{};
    for (int i = 0; i < int(steps.size()); ++i) {
        const auto &s = steps[i];
        if (half && i % 40 == 0) {
            weight *= factor;
            if (weight > 1e50) {
                for (auto &x : score)
                    x /= weight;
                weight = 1;
            }
        }
        auto &pool = active[s.bank];
        for (int k = 0; k < 8; ++k) {
            int id = s.ids[k];
            last[id] = i;
            if (oracle)
                score[id] = -double(s.future[k]);
            else if (half)
                score[id] += weight;
            else
                score[id] = i * 8 + k;
        }
        for (int id : s.ids) {
            if (slot[id] >= 0)
                continue;
            ++reads[!s.prompt][s.bank];
            int pos = int(pool.size());
            if (pos == cap[s.bank]) {
                int victim = -1;
                for (int e : pool) {
                    if (last[e] == i)
                        continue;
                    if (victim < 0 || score[e] < score[victim] ||
                        (score[e] == score[victim] && last[e] < last[victim]))
                        victim = e;
                }
                if (victim < 0)
                    throw std::logic_error("no eviction candidate");
                pos = slot[victim];
                slot[victim] = -1;
                pool[pos] = id;
            } else
                pool.push_back(id);
            slot[id] = pos;
        }
    }
    auto volume = [&](int i) {
        return int64_t(reads[i][0]) * bytes[0] + int64_t(reads[i][1]) * bytes[1];
    };
    std::cout << a << ',' << b << ',' << (oracle ? "oracle" : (half ? "decay" : "lru")) << ','
              << half << ',' << volume(0) << ',' << volume(1) << ',' << reads[1][0] << ','
              << reads[1][1] << '\n';
}

int main(int argc, char **argv) {
    if (argc != 4)
        return 2;
    auto steps = load(argv[1], std::stoi(argv[2]), std::stoi(argv[3]));
    std::cout
        << "small,large,policy,half_life,prompt_bytes,feedback_bytes,small_reads,large_reads\n";
    for (int cap : {32, 128, 160, 192, 224, 256, 320, 384, 448, 541, 640, 768, 896, 1024}) {
        for (int half : {0, 2, 4, 8, 16, 32, 64, 128})
            replay(steps, cap, cap, half, false);
        replay(steps, cap, cap, 0, true);
    }
    for (int cap : {224, 541, 768}) {
        for (int small = cap / 2; small < cap * 3 / 2; small += 16) {
            int large = cap + int(std::floor(double(cap - small) * bytes[0] / bytes[1]));
            for (int half : {0, 4, 16, 128})
                replay(steps, small, large, half, false);
        }
    }
}
