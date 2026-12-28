/* SPDX-License-Identifier: GPL-3.0-only */
#include "lookup.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define CHECK(x)                                                                                   \
    do {                                                                                           \
        if (!(x)) {                                                                                \
            fprintf(stderr, "failed at %d: %s\n", __LINE__, #x);                                   \
            exit(1);                                                                               \
        }                                                                                          \
    } while (0)
struct context {
    unsigned calls, guards, bad_call, bad_guard, pages;
};

static int guard(void *handle) {
    struct context *ctx = handle;
    return ++ctx->guards == ctx->bad_guard;
}
static unsigned char pattern(uint64_t at) {
    return (unsigned char)((at * 11u + 93u) ^ (at >> 4) ^ (at >> 19) ^ (at >> 30));
}
static int pages(void *handle, const uint32_t *ids, size_t count, void *dst) {
    struct context *ctx = handle;
    CHECK(count <= 8 && count && ((uintptr_t)dst % 4096) == 0);
    if (++ctx->calls == ctx->bad_call)
        return -1;
    for (size_t i = 0; i < count; ++i) {
        CHECK(!i || ids[i] > ids[i - 1]);
        ++ctx->pages;
        for (size_t j = 0; j < 4096; ++j)
            ((unsigned char *)dst)[i * 4096 + j] = pattern((uint64_t)ids[i] * 4096 + j);
    }
    return 0;
}
static void check_packet(int mode, const unsigned char *dst, uint32_t id) {
    if (mode) {
        for (unsigned j = 0; j < 88; ++j)
            CHECK(dst[j] == pattern(UINT64_C(436604208) + (uint64_t)id * 88 + j));
    } else {
        unsigned char ref[32] = {0};
        unsigned r = id % 1250028, first = r / 148 * 148;
        uint64_t page = (uint64_t)(id / 1250028 * 8447 + r / 148) * 4096;
        unsigned a = r * 128 / 5, b = ((r + 1) * 128 + 4) / 5;
        for (unsigned j = a; j < b; ++j)
            ref[j - a] = pattern(page + j - first * 128 / 5);
        ref[27] = r * 128 % 5;
        for (int j = 0; j < 2; ++j)
            ref[28 + j] = pattern(page + 3800 + 2 * (r - first) + j);
        CHECK(!memcmp(dst, ref, 32));
    }
}
static void check(int mode) {
    struct context ctx = {0};
    struct engram *e = engram_create(mode, &ctx, guard, pages, 1);
    struct loyal_history h = LOYAL_HISTORY_INIT, init = h, model = h;
    const unsigned stride = mode ? 1408 : 512;
    unsigned char out[64 * 1408 + 1];
    uint32_t ids[16], tokens[64] = {0, 248319, 248046, 7, 248044, 248044, 4, 0};
    CHECK(e);
    CHECK(engram_fetch(e, &h, tokens, 0, out, sizeof out));
    CHECK(engram_fetch(e, &h, tokens, 65, out, sizeof out));
    CHECK(engram_fetch(e, &h, tokens, 1, out, stride - 1));
    tokens[1] = 248320;
    CHECK(engram_fetch(e, &h, tokens, 2, out, sizeof out));
    CHECK(!memcmp(&init, &h, sizeof h));
    tokens[1] = 248319;
    ctx.bad_call = 2;
    CHECK(engram_fetch(e, &h, tokens, 1, out, sizeof out));
    CHECK(!memcmp(&init, &h, sizeof h));
    for (unsigned k = 0; k < stride; ++k)
        CHECK(!out[k]);
    unsigned old = ctx.pages;
    CHECK(!engram_fetch(e, &h, tokens, 1, out, sizeof out));
    /* Token zero crosses a page in Qwen's head 1. */
    CHECK(ctx.pages - old >= 16u + (unsigned)mode);
    CHECK(!loyal_ngram_ids(&model, tokens[0], ids));
    for (unsigned i = 0; i < 16; ++i)
        check_packet(mode, out + i * stride / 16, ids[i]);
    h = init;
    ctx.bad_guard = ctx.guards + 2;
    CHECK(engram_fetch(e, &h, tokens, 1, out, sizeof out));
    CHECK(!memcmp(&init, &h, sizeof h));
    for (unsigned k = 0; k < stride; ++k)
        CHECK(!out[k]);
    unsigned calls = ctx.calls;
    CHECK(!engram_fetch(e, &h, tokens, 1, out, sizeof out) && ctx.calls == calls);
    /* Seed one pair, change only the older token. */
    h = (struct loyal_history){.prev = 91, .older = 13};
    CHECK(!engram_fetch(e, &h, tokens, 1, out, sizeof out));
    struct engram_stats before, after;
    CHECK(!engram_stats(e, &before));
    h = (struct loyal_history){.prev = 91, .older = 17};
    CHECK(!engram_fetch(e, &h, tokens, 1, out, sizeof out));
    CHECK(!engram_stats(e, &after));
    CHECK(after.pair_hits == before.pair_hits + 1 && after.triple_hits == before.triple_hits);
    CHECK(after.spans == before.spans + 8);
    /* Fail a candidate. The original history remains valid. */
    h = init;
    struct loyal_history test = h;
    CHECK(!engram_fetch(e, &test, tokens, 8, out, sizeof out));
    CHECK(!memcmp(&h, &init, sizeof h));
    model = h;
    unsigned seed = 20261228;
    for (unsigned rep = 0; rep < 130; ++rep) {
        unsigned n = rep % 64 + 1;
        for (unsigned i = 0; i < n; ++i) {
            seed = 1664525u * seed + 1013904223u;
            tokens[i] = rep < 8 ? (i == 4 ? 248044 : i) : seed % 248320;
        }
        out[n * stride] = 137;
        CHECK(!engram_fetch(e, &h, tokens, n, out, sizeof out));
        CHECK(out[n * stride] == 137);
        for (unsigned i = 0; i < n; ++i) {
            CHECK(!loyal_ngram_ids(&model, tokens[i], ids));
            for (unsigned k = 0; k < 16; ++k)
                check_packet(mode, out + stride * i + k * stride / 16, ids[k]);
        }
        CHECK(!memcmp(&model, &h, sizeof h));
    }
    printf("format=%d pages=%u bytes=%zu PASS\n", mode, ctx.pages, engram_bytes(e));
    engram_destroy(e);
}
int main(void) {
    check(0);
    check(1);
    return 0;
}
