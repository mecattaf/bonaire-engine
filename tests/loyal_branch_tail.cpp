// SPDX-License-Identifier: GPL-3.0-only
// Strix-only. Real branch rewind and sparse selector, synthetic index projections.
#include "engines/loyal/index.h"
#include "engines/loyal/storage/records.h"
#include <algorithm>
#include <cstdio>
#include <cstring>
#include <stdexcept>
#include <vector>

// Give the production header its usual names without a model, threads or weights.
constexpr size_t MiB = 1u << 20;
void require(bool ok, const char *why) { if (!ok) throw std::runtime_error(why); }
struct Conv { int next = 0; std::vector<float> history{0}; };
struct Delta { Conv conv; std::vector<float> state{0}; };
struct Attention { loyal_index index{}; };
struct Model {
    struct { struct { void check() {} } gate; } pool;
    struct { Conv conv; loyal_history history = LOYAL_HISTORY_INIT; } ple;
    int position = 0;
    std::vector<Delta> delta = std::vector<Delta>(30);
    std::vector<Attention> attention = std::vector<Attention>(10);
};
#include "engines/loyal/pups/branch_point.h"

using IDs = std::vector<uint16_t>;
constexpr int budget = LOYAL_INDEX_BUDGET;
constexpr int first_sparse = budget + LOYAL_INDEX_GROUP;
constexpr int width = LOYAL_INDEX_WIDTH;

// All earlier groups tie at zero. Choose a different non-rotary channel for
// each layer, so a misplaced layer's tail cannot produce a positive score.
static IDs append(Model &m, int layer, float key) {
    float qk[(LOYAL_INDEX_HEADS + 1) * width]{}, norm[width]{};
    int channel = 64 + layer;
    qk[channel] = 1;
    qk[LOYAL_INDEX_HEADS * width + channel] = key;
    IDs ids(LOYAL_INDEX_MAX_IDS);
    int n = loyal_index_append(&m.attention[layer].index, m.position, qk, norm, norm, ids.data());
    require(n > 0 && n <= LOYAL_INDEX_MAX_IDS, "index rejected projection");
    ids.resize(n);
    return ids;
}

static void fill(Model &m, int end, float signal) {
    for (; m.position < end; ++m.position)
        for (int j = 0; j < 10; ++j)
            append(m, j, m.position < budget ? 0.f : signal);
}

static void exercise(int phase) {
    int prefix = budget + phase;
    Model fresh, branch;
    fill(fresh, prefix, 2);
    fill(branch, prefix, 2);
    branch.delta[0].state[0] = 4;
    branch.delta[29].conv.next = 2;
    branch.ple.history = {11, 12};
    branch.ple.conv.history[0] = 3;
    BranchPoint saved(branch);

    // Suffix A overwrites the partial group and leaves a new three-row tail.
    fill(branch, first_sparse + 3, -10);
    branch.delta[0].state[0] = 8;
    branch.delta[29].conv.next = 0;
    branch.ple.history = {31, 32};
    branch.ple.conv.history[0] = 9;
    Model stale = branch;
    stale.position = prefix;  // Negative control deliberately rewinds only the cursor.
    for (auto &a : stale.attention) a.index.count = prefix;
    saved.reset(branch);
    require(branch.position == prefix && branch.delta[0].state[0] == 4 &&
            branch.delta[29].conv.next == 2 && branch.ple.history.prev == 11 &&
            branch.ple.history.older == 12 && branch.ple.conv.history[0] == 3, "stub state");
    for (int j = 0; j < 10; ++j) {
        auto &idx = branch.attention[j].index;
        require(idx.count == unsigned(prefix) &&
                !memcmp(idx.tail, fresh.attention[j].index.tail, sizeof(idx.tail)), "prefix tail");
    }

    // Suffix B completes group 513. Correct sum is +1. Losing even a single
    // pending row makes it negative and drops this group at the tie boundary.
    int matched = 0, rejected = 0;
    for (int pos = prefix; pos < first_sparse + 4; ++pos) {
        float key = pos == first_sparse - 1 ? 1 - 2*phase : 0;
        for (int j = 0; j < 10; ++j) {
            IDs ref = append(fresh, j, key);
            IDs got = append(branch, j, key);
            IDs wrong = append(stale, j, key);
            const auto &a = fresh.attention[j].index, &b = branch.attention[j].index;
            require(ref == got && a.count == b.count && !memcmp(a.tail, b.tail, sizeof(a.tail)) &&
                    !memcmp(a.keys, b.keys, a.count / 4 * sizeof(a.keys[0])), "different active state");
            ++matched;
            if (pos + 1 < first_sparse) {
                require(ref == wrong, "premature sparse selection");
            } else if (pos + 1 == first_sparse) {
                require(ref.size() == budget && wrong.size() == budget, "wrong visible count");
                for (int i = 0; i < budget; ++i) {
                    require(ref[i] == (i < budget - 4 ? i : i + 4), "fresh selection");
                    require(wrong[i] == i, "stale selection");
                }
                ++rejected;
            }
        }
        ++fresh.position;
        ++branch.position;
        ++stale.position;
    }
    printf("{\"prefix\":%d,\"pending_rows\":%d,\"matched_layer_steps\":%d,"
           "\"stale_layers_diverging_at_2052\":%d}\n", prefix, phase, matched, rejected);
}

int main() {
    try {
        for (int phase = 1; phase <= 3; ++phase) exercise(phase);
    } catch (const std::exception &e) {
        fprintf(stderr, "%s\n", e.what());
        return 1;
    }
}
