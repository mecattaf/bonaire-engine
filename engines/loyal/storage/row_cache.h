/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef BONAIRE_LOYAL_ROW_CACHE_H
#define BONAIRE_LOYAL_ROW_CACHE_H
#include "storage.h"

#ifdef PUPS_ROW_CACHE_TEST_BITS
#if !defined(PUPS_ROW_CACHE_TEST) || PUPS_ROW_CACHE_TEST_BITS < 11 || PUPS_ROW_CACHE_TEST_BITS > 16
#error row capacity sweep is limited to the separate storage test
#endif
enum { ROW_BITS = PUPS_ROW_CACHE_TEST_BITS, ROW_SETS = 1u << ROW_BITS, ROW_WAYS = 4 };
#else
enum { ROW_BITS = 11, ROW_SETS = 1u << ROW_BITS, ROW_WAYS = 4 };
#endif
struct loyal_row_cache {
    struct {
        uint32_t tag[ROW_WAYS]; /* 1 + row ID. A zero tag is empty. */
        unsigned char record[ROW_WAYS][32];
    } set[ROW_SETS];
    unsigned char next[ROW_SETS];
};
_Static_assert(sizeof(struct loyal_row_cache) == 145u * ROW_SETS, "unexpected row cache footprint");

/* Internal. Always validate the handle and gate, including 100% cache hits. */
int loyal_storage_rows(struct loyal_storage *s, struct loyal_row_cache **cache);
#endif
