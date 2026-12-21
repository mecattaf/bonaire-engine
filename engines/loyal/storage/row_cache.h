/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef BONAIRE_LOYAL_ROW_CACHE_H
#define BONAIRE_LOYAL_ROW_CACHE_H
#include "storage.h"

enum { ROW_BITS = 11, ROW_SETS = 1u << ROW_BITS, ROW_WAYS = 4 };
struct loyal_row_cache {
    struct {
        uint32_t tag[ROW_WAYS]; /* 1 + row ID. A zero tag is empty. */
        unsigned char record[ROW_WAYS][32];
    } set[ROW_SETS];
    unsigned char next[ROW_SETS];
};
_Static_assert(sizeof(struct loyal_row_cache) == 296960, "unexpected row cache footprint");

/* Internal. Always validate the handle and gate, including 100% cache hits. */
int loyal_storage_rows(struct loyal_storage *s, struct loyal_row_cache **cache);
#endif
