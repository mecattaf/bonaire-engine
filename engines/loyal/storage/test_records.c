/* SPDX-License-Identifier: GPL-3.0-only */
#include "records.h"
#include "row_cache.h"
#include <stdio.h>
#include <string.h>

#define CHECK(x)                                                                                   \
    do {                                                                                           \
        if (!(x)) {                                                                                \
            fprintf(stderr, "failed: %s\n", #x);                                                   \
            return 1;                                                                              \
        }                                                                                          \
    } while (0)

/* Synthetic pages exercise scatter and failure paths without carrying weights.
 * The separate real bank test uses storage.c and its actual SHA checks. */
struct loyal_storage {
    struct loyal_row_cache *cache;
    unsigned reads, calls, fail_at;
    int stopped;
};
int loyal_storage_is_pages(const struct loyal_storage *s) {
    return s != NULL;
}
int loyal_storage_rows(struct loyal_storage *s, struct loyal_row_cache **cache) {
    *cache = s->cache;
    return s->stopped ? -1 : 0;
}
static unsigned char pattern(uint32_t page, unsigned offset) {
    return (unsigned char)((page ^ (page >> 8) ^ (page >> 16)) + offset * 31);
}
int loyal_storage_read_many(void *ctx, const uint32_t *ids, size_t n, void *dst) {
    struct loyal_storage *s = ctx;
    if (!n || n > 8 || ++s->calls == s->fail_at)
        return -1;
    for (size_t i = 0; i < n; ++i) {
        if (ids[i] >= LOYAL_PAGE_COUNT || (i && ids[i] <= ids[i - 1]))
            return -1;
        s->reads++;
        for (unsigned j = 0; j < 4096; ++j)
            ((unsigned char *)dst)[4096 * i + j] = pattern(ids[i], j);
    }
    return 0;
}

static int verify(const uint32_t *ids, const unsigned char *dst) {
    for (unsigned i = 0; i < 16; ++i) {
        uint32_t row = ids[i] % 1250028, first = row / 148 * 148;
        unsigned page = (ids[i] / 1250028) * 8447 + row / 148;
        unsigned a = row * 128 / 5, b = ((row + 1) * 128 + 4) / 5;
        unsigned char ref[32] = {0};
        for (unsigned j = a; j < b; ++j)
            ref[j - a] = pattern(page, j - first * 128 / 5);
        ref[27] = (unsigned char)(row * 128 % 5);
        ref[28] = pattern(page, 3800 + (row - first) * 2);
        ref[29] = pattern(page, 3801 + (row - first) * 2);
        CHECK(!memcmp(ref, dst + i * 32, sizeof(ref)));
    }
    return 0;
}

int main(void) {
    static const uint32_t zero[] = {2302223,   15210690,  28928934,  36925261, 47242277,  58161622,
                                    62927153,  79927430,  83909867,  94588045, 106037790, 116326396,
                                    121003881, 136607422, 146051848, 155862012};
    static struct loyal_row_cache cache;
    static unsigned char out[64 * 512], single[512];
    uint32_t tokens[64] = {0, 248319, 248046, 7, 248044, 8, 248044};
    uint32_t ids[16];
    struct loyal_history init = LOYAL_HISTORY_INIT, h = init;
    CHECK(loyal_ngram_ids(&h, 248320, ids));
    CHECK(!memcmp(&h, &init, sizeof(h)));
    CHECK(!loyal_ngram_ids(&h, 0, ids));
    CHECK(!memcmp(ids, zero, sizeof(zero)));
    CHECK(!loyal_ngram_ids(&h, 248044, ids));
    CHECK(!memcmp(&h, &init, sizeof(h)));
    h.older = 2;
    CHECK(loyal_ngram_ids(&h, 0, ids));
    h = init;
    struct loyal_storage s = {.cache = &cache, .fail_at = 2};
    CHECK(loyal_records(NULL, &h, tokens, 1, out));
    CHECK(loyal_records(&s, &h, tokens, 0, out));
    CHECK(loyal_records(&s, &h, tokens, 65, out));
    CHECK(loyal_records(&s, &h, (uint32_t[]){1, 248320}, 2, out));
    CHECK(!s.calls);
    memset(out, 1, sizeof(out));
    CHECK(loyal_records(&s, &h, tokens, 64, out));
    CHECK(!memcmp(&h, &init, sizeof(h)));
    for (size_t i = 0; i < sizeof(out); ++i)
        CHECK(!out[i]);
    s.calls = s.reads = s.fail_at = 0;
    CHECK(!loyal_records(&s, &h, tokens, 64, out));
    CHECK(s.reads > 16 && s.reads < 16 * 10);
    CHECK(!verify(zero, out));
    unsigned reads = s.reads;
    struct loyal_history each = init, oracle = init;
    for (unsigned i = 0; i < 64; i++) {
        CHECK(!loyal_records(&s, &each, tokens + i, 1, single));
        CHECK(!memcmp(single, out + 512 * i, 512));
        CHECK(!loyal_ngram_ids(&oracle, tokens[i], ids));
        CHECK(!verify(ids, single));
    }
    CHECK(!memcmp(&h, &each, sizeof(h)) && reads == s.reads);
    s.stopped = 1;
    CHECK(loyal_records(&s, &h, tokens, 1, out));
    CHECK(!memcmp(&h, &each, sizeof(h)));
    puts("lexical history, packet scatter, read deduplication and failure checks passed");
    return 0;
}
