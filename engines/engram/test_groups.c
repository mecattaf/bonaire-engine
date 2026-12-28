/* SPDX-License-Identifier: GPL-3.0-only */
#include "groups.h"
#include "hash.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define CHECK(x)                                                                                   \
    do {                                                                                           \
        if (!(x)) {                                                                                \
            fprintf(stderr, "line %d: %s\n", __LINE__, #x);                                        \
            exit(1);                                                                               \
        }                                                                                          \
    } while (0)
struct context {
    unsigned stop, bank, bad, calls, revoke;
};
static int guard(void *handle) {
    return ((struct context *)handle)->stop;
}
static int read_pages(void *handle, const uint32_t *ids, size_t n, void *buffer) {
    struct context *ctx = handle;
    CHECK(n && n <= 8 && (uintptr_t)buffer % 4096 == 0);
    for (size_t i = 1; i < n; ++i)
        CHECK(ids[i] > ids[i - 1]);
    ++ctx->calls;
    if (ctx->bank) {
        CHECK(n == 1 && ids[0] == 0);
        for (unsigned j = 0; j < 4096; ++j)
            ((unsigned char *)buffer)[j] = j % 251;
        if (ctx->bad)
            ((unsigned char *)buffer)[4095] ^= 1;
    } else
        memset(buffer, 0x55, n * 4096);
    if (ctx->revoke)
        ctx->stop = 1;
    return 0;
}
static void unhex(unsigned char out[32], const char *s) {
    for (unsigned i = 0; i < 32; ++i)
        CHECK(sscanf(s + 2 * i, "%2hhx", out + i) == 1);
}
static void run(int format) {
    const char *valid[] = {"d62a5c1781fb2c24d49be8f85994b7bca0c262ee3ec8babf044a45055ef75187",
                           "74bb10b8141a2333c5337e1894079577baf174938a6b971649f3fe7d86237ba0"};
    const char *duplicate[] = {"5b8b2b4f52f1397ba5ceef9157d107dafef3dc09036badaccd5f957ca52e02c1",
                               "09249ccba3c52b49cd9f92cb01a1b1f4f2658a5f930533e55c76fc53dcfbf2e5"};
    struct context ctx = {0}, bank = {.bank = 1};
    struct engram *e = engram_create(format, &ctx, guard, read_pages, 1);
    CHECK(e);
    size_t before = engram_bytes(e);
    unsigned char data[4096], idx[72] = {0}, root[32];
    bnr_sha256 hash;
    for (unsigned j = 0; j < 4096; ++j)
        data[j] = j % 251;
    bnr_sha256_init(&hash);
    bnr_sha256_update(&hash, data, sizeof(data));
    bnr_sha256_final(&hash, idx + 40);
    uint64_t k = (UINT64_C(42) << 36) | (UINT64_C(248044) << 18);
    uint64_t keys[] = {0, 0, k, k + 248045, k + (UINT64_C(3) << 36)};
    for (unsigned i = 0; i < 5; ++i)
        for (unsigned j = 0; j < 8; ++j)
            idx[8 * i + j] = keys[i] >> (8 * j);
    unhex(root, duplicate[format]);
    CHECK(engram_attach_groups(e, idx, sizeof idx, 5, 4096, root, &bank, guard, read_pages));
    idx[8] = 1;
    unhex(root, valid[1 - format]);
    CHECK(engram_attach_groups(e, idx, sizeof idx, 5, 4096, root, &bank, guard, read_pages));
    unhex(root, valid[format]);
    CHECK(engram_attach_groups(e, idx, sizeof idx - 1, 5, 4096, root, &bank, guard, read_pages));
    CHECK(engram_attach_groups(e, idx, sizeof idx, 5, 4095, root, &bank, guard, read_pages));
    CHECK(
        engram_attach_groups(e, idx, sizeof idx, UINT32_MAX, 4096, root, &bank, guard, read_pages));
    idx[71] ^= 1;
    CHECK(engram_attach_groups(e, idx, sizeof idx, 5, 4096, root, &bank, guard, read_pages));
    idx[71] ^= 1;
    CHECK(!engram_attach_groups(e, idx, sizeof idx, 5, 4096, root, &bank, guard, read_pages));
    CHECK(engram_attach_groups(e, idx, sizeof idx, 5, 4096, root, &bank, guard, read_pages));
    CHECK(engram_bytes(e) > before + sizeof idx);
    memset(idx, 0, sizeof idx);
    struct loyal_history initial = LOYAL_HISTORY_INIT, h = initial;
    struct engram_stats stats;
    uint32_t t = 42;
    size_t size = format ? 1408 : 512;
    unsigned char out[1408];
    bank.bad = 1;
    CHECK(engram_fetch(e, &h, &t, 1, out, size));
    CHECK(!engram_stats(e, &stats) && !stats.tokens);
    CHECK(!memcmp(&initial, &h, sizeof h));
    for (unsigned i = 0; i < size; ++i)
        CHECK(!out[i]);
    bank.bad = 0;
    bank.revoke = 1;
    CHECK(engram_fetch(e, &h, &t, 1, out, size));
    CHECK(!memcmp(&initial, &h, sizeof h));
    bank.revoke = bank.stop = 0;
    CHECK(!engram_fetch(e, &h, &t, 1, out, size));
    CHECK(bank.calls == 3 && !ctx.calls && !memcmp(data + size, out, size));
    CHECK(h.prev == 42 && h.older == 248044);
    h = initial;
    bank.stop = 1;
    CHECK(engram_fetch(e, &h, &t, 1, out, size));
    CHECK(!memcmp(&initial, &h, sizeof h));
    bank.stop = 0;
    CHECK(!engram_fetch(e, &h, &t, 1, out, size));
    CHECK(bank.calls == 3 && !ctx.calls && !memcmp(data + size, out, size));
    h = initial;
    t = 45;
    CHECK(!engram_fetch(e, &h, &t, 1, out, size));
    CHECK(bank.calls == 4 && ctx.calls && !memcmp(data + 2 * size, out, size / 2));
    CHECK(out[size / 2] == 0x55);
    h.prev = h.older = t = 0;
    CHECK(!engram_fetch(e, &h, &t, 1, out, size));
    CHECK(!memcmp(data, out, size));
    printf("format=%d grouped page, mixed fallback, guards, corruption, cache, history PASS\n",
           format);
    engram_destroy(e);
}
int main(void) {
    run(ENGRAM_PUPS);
    run(ENGRAM_QWEN);
    return 0;
}
