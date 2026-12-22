/* SPDX-License-Identifier: GPL-3.0-only
 * One verified successor, never a sampling rule or a tool authorization.
 * Schema token IDs follow the published Loyal v2 tokenizer and the original
 * CPU experiment in ../pups/propose.h. */
#ifndef LOYAL_DRAFT_POLICY_H
#define LOYAL_DRAFT_POLICY_H
#include <stdint.h>
#include <stdbool.h>
#include <string.h>

enum loyal_mode { SCALAR, BATCH, LOOKUP, SYNTAX, CHALLENGE, PREFIX_REPLAY };
struct draft_policy {
    uint64_t scalar_ns, pair_ns;
    unsigned scalar_count, offers, emitted, misses, rest;
};
static inline uint32_t lookup_next(const uint32_t *seq, unsigned n) {
    if (!seq || n > 16384 || n < 4) return UINT32_MAX;
    for (unsigned len = n > 8 ? 8 : n-1; len >= 3; --len) {
        for (unsigned end=n-1; end>=len; --end) {
            if (memcmp(seq+n-len, seq+end-len, len*sizeof(*seq))) continue;
            uint32_t t=seq[end];
            return (t==248044 || t==248046 || t>=248320) ? UINT32_MAX : t;
        }
    }
    return UINT32_MAX;
}
static inline uint32_t syntax_next(const uint32_t *out, unsigned n) {
    if (!out || !n || n>16384) return UINT32_MAX;
    /* Only offer the next delimiter of an already-started tag. No values,
     * tool choice, file names or tool results occur in the continuation. */
    static const struct { unsigned length, anchor; uint32_t ids[13]; } rules[]={
        {4,1,{248058,198,27,1628}},
        {13,5,{248058,198,27,1628,86779,29,198,27,15704,57242,2551,29,198}},
        {13,5,{248058,198,27,1628,35931,9699,29,198,27,15704,28,13927,29}},
        {10,6,{198,510,15704,29,198,510,1628,29,198,248059}},
        {8,6,{198,510,15704,29,198,27,15704,28}},
        {5,2,{198,510,15704,29,198}}
    };
    unsigned start=n;
    while (start && out[start-1]!=248058 && out[start-1]!=248059) start--;
    if (!start || out[start-1]!=248058) return UINT32_MAX;
    unsigned length=n-start+1;
    unsigned best=0;
    uint32_t id=UINT32_MAX;
    for (unsigned i=0;i<sizeof(rules)/sizeof(*rules);i++) {
        for (unsigned j=rules[i].anchor;j<rules[i].length && j<=length;j++) {
            if (j>best && !memcmp(out+n-j,rules[i].ids,j*sizeof(*out))) {
                id=rules[i].ids[j];
                best=j;
            }
        }
    }
    if (!best && length>=2 && out[n-1]==198 && out[n-2]!=29) id=510;
    return id;
}

/* Probe again after eight committed scalar steps. Compare measured time
 * per committed output, including failed guesses, saves and replay.
 * No table carried across prompts, and no fixed hardware speed assumption. */
static inline void draft_observe(struct draft_policy *d, bool offered, unsigned rows,
                                 uint64_t ns) {
    if (!offered) {
        if (d->rest) --d->rest;
        if (d->scalar_count==8) { d->scalar_ns/=2; d->scalar_count=4; }
        d->scalar_ns+=ns;
        ++d->scalar_count;
        return;
    }
    ++d->offers;
    d->emitted+=rows;
    d->pair_ns+=ns;
    d->misses = rows==1 ? d->misses+1 : 0;
    if (d->misses>=2 || (d->offers>=3 && d->scalar_count>=3 &&
                         d->pair_ns/d->emitted >= d->scalar_ns/d->scalar_count))
        d->rest=8;
    if (d->rest || d->offers>=8) {
        d->pair_ns=d->offers=d->emitted=d->misses=0;
    }
}
#endif
