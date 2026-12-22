/* SPDX-License-Identifier: GPL-3.0-only */
/* Deterministic host test. Token IDs are the pinned Loyal v2 fragments
 * from ../pups/propose.h. No device, tokenizer files or tool execution. */
#include "draft_policy.h"
#include <stdio.h>
#include <stdlib.h>

#define COUNT(a) (sizeof(a) / sizeof((a)[0]))
#define CHECK(c) do { if (!(c)) { fprintf(stderr, "%d: %s\n", __LINE__, #c); exit(1); } } while (0)
#define LOOKUP(expected, ...) do { const uint32_t seq[] = {__VA_ARGS__}; \
    CHECK(lookup_next(seq, COUNT(seq)) == (expected)); } while (0)
#define SYNTAX(expected, ...) do { const uint32_t out[] = {__VA_ARGS__}; \
    CHECK(syntax_next(out, COUNT(out)) == (expected)); } while (0)

static void lookup(void) {
    CHECK(lookup_next(NULL, 4) == UINT32_MAX);
    const uint32_t repeated[] = {17,17,17,17};
    for (unsigned n = 0; n < 4; ++n) CHECK(lookup_next(repeated, n) == UINT32_MAX);
    CHECK(lookup_next(repeated, 4) == 17); /* overlapping suffix */
    LOOKUP(UINT32_MAX, 11,12,13,14,12,13);
    LOOKUP(0, 1,2,3,0,1,2,3);
    LOOKUP(248319, 1,2,3,248319,1,2,3);
    LOOKUP(13, 1,2,3,13,14,15,1,2,3);
    LOOKUP(84, 1,2,3,40,1,2,3,84,1,2,3); /* most recent equal length */
    LOOKUP(40, 4,1,2,3,40,1,2,3,84,4,1,2,3); /* longest takes precedence */
    LOOKUP(40, 1,2,3,4,5,6,7,8,40,2,3,4,5,6,7,8,84,1,2,3,4,5,6,7,8);
    /* Nine IDs match an older sequence. The limit is eight. */
    LOOKUP(84, 9,1,2,3,4,5,6,7,8,40,1,2,3,4,5,6,7,8,84,9,1,2,3,4,5,6,7,8);
    /* The best match ends in a stop or invalid successor. Never fish for
     * an older match or silently clamp the proposed token. */
    const uint32_t blocked[] = {248044,248046,248320,UINT32_MAX};
    for (unsigned i = 0; i < COUNT(blocked); ++i)
        LOOKUP(UINT32_MAX, 1,2,3,18,1,2,3,blocked[i],1,2,3);
    static uint32_t full[16384];
    full[0] = full[16381] = 4;
    full[1] = full[16382] = 5;
    full[2] = full[16383] = 6;
    full[3] = 7;
    CHECK(lookup_next(full, 16384) == 7);
    CHECK(lookup_next(full, 16385) == UINT32_MAX);
    CHECK(lookup_next(full, UINT32_MAX) == UINT32_MAX);
}

/* Check every intermediate proposal rather than just the last delimiter. */
static void replay(const uint32_t *ids, unsigned n, unsigned from) {
    for (unsigned j = from; j < n; ++j) CHECK(syntax_next(ids, j) == ids[j]);
}
static void syntax(void) {
    enum { OPEN=248058, CLOSE=248059 };
    static const uint32_t read_tag[] = {OPEN,198,27,1628,86779,29,198,27,15704,57242,2551,29,198};
    static const uint32_t grep_tag[] = {OPEN,198,27,1628,35931,9699,29,198,27,15704,28,13927,29};
    static const uint32_t finish[] = {OPEN,55,198,510,15704,29,198,510,1628,29,198,CLOSE};
    static const uint32_t another[] = {OPEN,55,198,510,15704,29,198,27,15704,28};
    CHECK(syntax_next(NULL, 1) == UINT32_MAX);
    CHECK(syntax_next(read_tag, 0) == UINT32_MAX);
    replay(read_tag, 4, 1);
    CHECK(syntax_next(read_tag, 4) == UINT32_MAX); /* never choose a tool */
    replay(read_tag, COUNT(read_tag), 5);
    replay(grep_tag, COUNT(grep_tag), 5);
    CHECK(syntax_next(read_tag, COUNT(read_tag)) == UINT32_MAX);
    CHECK(syntax_next(grep_tag, COUNT(grep_tag)) == UINT32_MAX);
    replay(finish, 7, 3);
    CHECK(syntax_next(finish, 7) == UINT32_MAX); /* wait for closer or next parameter */
    replay(finish, COUNT(finish), 8);
    replay(another, COUNT(another), 8);
    CHECK(syntax_next(finish, COUNT(finish)) == UINT32_MAX);
    CHECK(syntax_next(another, COUNT(another)) == UINT32_MAX);
    SYNTAX(UINT32_MAX, 77,198,510);
    SYNTAX(UINT32_MAX, OPEN,198,27,1628,99);
    SYNTAX(UINT32_MAX, OPEN,29,198);
    SYNTAX(UINT32_MAX, OPEN,77,CLOSE,198,510);
    SYNTAX(198, OPEN,77,CLOSE,OPEN);
    SYNTAX(510, OPEN,77,198);
    static uint32_t full[16384];
    full[16383] = OPEN;
    CHECK(syntax_next(full, 16384) == 198);
    CHECK(syntax_next(full, 16385) == UINT32_MAX);
    CHECK(syntax_next(full, UINT32_MAX) == UINT32_MAX);
}

static void cleared(const struct draft_policy *d) {
    CHECK(!d->offers && !d->pair_ns && !d->emitted && !d->misses);
}
static void timing(void) {
    struct draft_policy d = {0};
    /* A rejection retains one verified token. Two consecutive rejected
     * offers trigger a pause even without any scalar timing samples. */
    draft_observe(&d, true, 1, 150);
    CHECK(d.misses == 1 && d.offers == 1 && d.emitted == 1 && d.pair_ns == 150 && !d.rest);
    draft_observe(&d, true, 2, 120);
    CHECK(!d.misses && d.offers == 2 && d.emitted == 3 && d.pair_ns == 270 && !d.rest);
    draft_observe(&d, true, 1, 150);
    CHECK(!d.rest && d.misses == 1);
    draft_observe(&d, true, 1, 150);
    CHECK(d.rest == 8);
    cleared(&d);
    for (unsigned i = 0; i < 8; ++i) {
        CHECK(d.rest == 8-i);
        draft_observe(&d, false, 1, 100);
    }
    CHECK(!d.rest && d.scalar_count == 8 && d.scalar_ns == 800);
    draft_observe(&d, false, 1, 120);
    CHECK(d.scalar_count == 5 && d.scalar_ns == 520); /* halve the old scalar window */
    draft_observe(&d, true, 2, 150);
    CHECK(!d.rest && d.offers == 1);

    d = (struct draft_policy){0};
    for (unsigned i = 0; i < 2; ++i) draft_observe(&d, false, 1, 100);
    for (unsigned i = 0; i < 3; ++i) draft_observe(&d, true, 2, 300);
    CHECK(!d.rest && d.offers == 3); /* no baseline until three scalar samples */
    draft_observe(&d, false, 1, 100);
    draft_observe(&d, true, 2, 300);
    CHECK(d.rest == 8);
    cleared(&d);

    d = (struct draft_policy){0};
    for (unsigned i = 0; i < 3; ++i) draft_observe(&d, false, 1, 100);
    draft_observe(&d, true, 2, 150);
    draft_observe(&d, true, 1, 200);
    CHECK(!d.rest && d.offers == 2);
    /* 500 ns for five committed IDs ties scalar. Dividing by six evaluated
     * IDs instead would have kept the slower proposal policy active. */
    draft_observe(&d, true, 2, 150);
    CHECK(d.rest == 8 && d.scalar_count == 3 && d.scalar_ns == 300);
    cleared(&d);

    d = (struct draft_policy){0};
    for (unsigned i = 0; i < 3; ++i) draft_observe(&d, false, 1, UINT64_C(3000000000));
    for (unsigned i = 0; i < 7; ++i)
        draft_observe(&d, true, 2, UINT64_C(5000000000));
    CHECK(!d.rest && d.offers == 7 && d.pair_ns == UINT64_C(35000000000));
    draft_observe(&d, true, 2, UINT64_C(5000000000));
    CHECK(!d.rest && d.scalar_count == 3 && d.scalar_ns == UINT64_C(9000000000));
    cleared(&d);
}

int main(void) {
    lookup();
    syntax();
    timing();
    puts("Pups draft lookup, schema fragments, rejection, timing and context checks passed");
    return 0;
}
