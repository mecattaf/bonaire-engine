/* SPDX-License-Identifier: GPL-3.0-only
 * Native request batching donor: Garlic e8263d9 chat/engine.c engine_run.
 */
#include "prompt.h"
#include <string.h>
static int failure(bnr_error *e, const char *message) {
    if (e) {
        memset(e, 0, sizeof(*e));
        e->status = 10;
        snprintf(e->message, sizeof(e->message), "%s", message);
    }
    return 10;
}
int bq_prompt_next(uint32_t total, uint32_t offset, uint32_t rows, bq_prompt_chunk *out,
                   bnr_error *e) {
    if (!out || !total || total > 24576 || offset >= total || rows < 8 || rows > 32 ||
        (offset && (total < 4 || offset < 8 || (offset - 8) % rows)))
        return failure(e, "invalid native prompt batch frontier or geometry");
    uint32_t count = total - offset;
    if (total >= 4) {
        if (!offset && total > 8)
            count = 8;
        else if (count > rows)
            count = rows;
    }
    uint32_t half = offset ? (1 + (offset - 8) / rows) & 1 : 0;
    *out = (bq_prompt_chunk){offset, count, half * rows, total >= 4, count == total - offset};
    return 0;
}
int bq_emit_prompt_chunk(bq_control *c, const bq_prompt_chunk *chunk, const uint32_t *tokens,
                         uint32_t first, float inv, uint32_t seed, bnr_error *e) {
    if (!c || !c->descriptor || !chunk || !tokens || !chunk->count ||
        first >= c->descriptor->context_cap || chunk->offset > c->descriptor->context_cap - first ||
        chunk->count > c->descriptor->context_cap - first - chunk->offset ||
        chunk->staging_row > c->staging_rows || chunk->count > c->staging_rows - chunk->staging_row)
        return failure(e, "prompt chunk exceeds context or staging");
    if (chunk->batched)
        return bq_emit_prefill(c,
                               bne_ref_add(c->workspace[BQ_STAGING], (uint64_t)chunk->staging_row *
                                                                         c->descriptor->hidden * 4),
                               tokens + chunk->offset, chunk->count, first + chunk->offset,
                               chunk->sample, inv, seed, e);
    for (uint32_t i = 0; i < chunk->count; ++i) {
        int rc = bq_emit_step(c, first + chunk->offset + i, tokens[chunk->offset + i],
                              chunk->staging_row + i, chunk->sample && i == chunk->count - 1, inv,
                              seed, e);
        if (rc)
            return rc;
    }
    return 0;
}
