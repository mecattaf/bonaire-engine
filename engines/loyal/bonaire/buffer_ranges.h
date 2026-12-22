/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef BONAIRE_LOYAL_BUFFER_RANGES_H
#define BONAIRE_LOYAL_BUFFER_RANGES_H
#include "engine.h"
#include <stdint.h>

/* Spans are opaque. BNE separately verifies their size and physical backing
 * during initialization and plan packing. Do not compare CPU pointer values. */
static inline bool loyal_buffer_fits(const bne_buffer *b) {
    if (!b->bytes || b->bytes > UINT64_MAX - b->offset)
        return false;
    return !b->bo || (b->offset <= b->bo->size && b->bytes <= b->bo->size - b->offset);
}

/* Distinct logical buffers with nonempty half-open ranges. Multiple pointers
 * into a single buffer (e.g. K, V or expert planes) never enter this test. */
static inline bool loyal_buffer_overlap(const bne_buffer *a, const bne_buffer *b) {
    if (!(a->bo && a->bo == b->bo) && !(a->span && a->span == b->span))
        return false;
    return a->offset <= b->offset ? b->offset - a->offset < a->bytes
                                  : a->offset - b->offset < b->bytes;
}
#endif
