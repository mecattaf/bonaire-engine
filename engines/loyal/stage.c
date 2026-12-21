/* SPDX-License-Identifier: GPL-3.0-only */
#include "stage.h"

#include <stddef.h>
#include <stdlib.h>
#include <string.h>

#define MIB UINT64_C(1048576)
#define ROW_BYTES UINT64_C(2048)
#define PLANE_BYTES (LOYAL_STAGE_CONTEXT * ROW_BYTES)
#define KV_BYTES (32 * PLANE_BYTES)
#define VRAM_PREFIX (896 * MIB)
#define GPU_LIMIT (VRAM_PREFIX + UINT64_C(3623415808) - 64 * MIB)
#define RUNTIME (UINT64_C(156893184) + 68 * MIB)
#define HOST_LIMIT (UINT64_C(7260979200) - (432 + 64 + 32) * MIB)

struct loyal_stage {
    struct loyal_stage_item items[LOYAL_STAGE_COUNT];
    uint64_t kv_base, tile, submitted, completed, readers[2];
    uint32_t high_water, rows, cursor, next_slot, offered_slot;
    int offered, cancelled;
};

static int fits(uint64_t at, uint64_t bytes, uint64_t length) {
    return at % 256 == 0 && at <= length && bytes <= length - at;
}

/* Called only on ranges already checked by fits. */
static int overlaps(uint64_t a, uint64_t na, uint64_t b, uint64_t nb) {
    return a != UINT64_MAX && b != UINT64_MAX && a < b + nb && b < a + na;
}

static int valid_item(const struct loyal_stage_item *t, uint64_t kv, uint64_t bank,
                      uint64_t tile) {
    if (!t->bytes || t->bytes > tile || t->bytes % 256)
        return 0;
    if (t->resident != UINT64_MAX)
        return t->bank == UINT64_MAX && t->tail == UINT64_MAX &&
               fits(t->resident, t->bytes, kv);
    if (!fits(t->bank, t->bytes, bank))
        return 0;
    if (t->tail == UINT64_MAX)
        return 1;
    return t->tail >= kv && fits(t->tail, t->bytes, kv + KV_BYTES) &&
           fits((t->tail - kv) % PLANE_BYTES, t->bytes, PLANE_BYTES);
}

struct loyal_stage *loyal_stage_create(const struct loyal_stage_item *items, uint32_t count,
                                       uint64_t kv, uint64_t bank, uint64_t tile) {
    if (!items || count != LOYAL_STAGE_COUNT || !tile || tile % 4096 || kv % 4096 ||
        bank % 4096 || tile > GPU_LIMIT || kv > GPU_LIMIT)
        return NULL;
    uint64_t gpu = kv + KV_BYTES + 2 * tile + RUNTIME;
    if (gpu > GPU_LIMIT || bank > HOST_LIMIT - (gpu - VRAM_PREFIX))
        return NULL;
    for (uint32_t i = 0; i < count; ++i) {
        const struct loyal_stage_item *a = &items[i];
        if (!valid_item(a, kv, bank, tile))
            return NULL;
        for (uint32_t j = 0; j < i; ++j) {
            const struct loyal_stage_item *b = &items[j];
            if (overlaps(a->resident, a->bytes, b->resident, b->bytes) ||
                overlaps(a->bank, a->bytes, b->bank, b->bytes) ||
                overlaps(a->tail, a->bytes, b->tail, b->bytes))
                return NULL;
        }
    }
    struct loyal_stage *s = calloc(1, sizeof(*s));
    if (s) {
        memcpy(s->items, items, sizeof(s->items));
        s->kv_base = kv;
        s->tile = tile;
        s->cursor = count;
    }
    return s;
}

int loyal_stage_begin(struct loyal_stage *s, uint32_t pos0, uint32_t rows) {
    if (!s || s->cancelled || !rows || rows > LOYAL_STAGE_BATCH ||
        pos0 > LOYAL_STAGE_CONTEXT - rows)
        return LOYAL_STAGE_ERROR;
    if (s->cursor != LOYAL_STAGE_COUNT || s->submitted != s->completed)
        return LOYAL_STAGE_BUSY;
    if (pos0 + rows > s->high_water)
        s->high_water = pos0 + rows;
    s->rows = rows;
    s->cursor = s->next_slot = 0;
    return LOYAL_STAGE_OK;
}

int loyal_stage_next(struct loyal_stage *s, struct loyal_stage_op *op) {
    if (!op)
        return LOYAL_STAGE_ERROR;
    memset(op, 0xff, sizeof(*op));
    if (!s || s->cancelled || !s->rows || s->submitted == UINT64_MAX)
        return LOYAL_STAGE_ERROR;
    if (s->offered)
        return LOYAL_STAGE_BUSY;
    if (s->cursor == LOYAL_STAGE_COUNT)
        return LOYAL_STAGE_DONE;
    const struct loyal_stage_item *t = &s->items[s->cursor];
    uint32_t kind, slot = UINT32_MAX;
    uint64_t gpu, bank = UINT64_MAX;
    if (t->resident != UINT64_MAX) {
        kind = LOYAL_STAGE_RESIDENT;
        gpu = t->resident;
    } else if (t->tail != UINT64_MAX &&
               s->high_water * ROW_BYTES <= (t->tail - s->kv_base) % PLANE_BYTES) {
        kind = LOYAL_STAGE_ALIAS;
        gpu = t->tail;
    } else {
        slot = s->next_slot;
        if (s->readers[slot] > s->completed)
            return LOYAL_STAGE_BUSY;
        kind = LOYAL_STAGE_COPY;
        bank = t->bank;
        gpu = s->kv_base + KV_BYTES + slot * s->tile;
    }
    *op = (struct loyal_stage_op){gpu, bank, t->bytes, s->submitted + 1,
                                 s->cursor, s->rows, kind, slot};
    s->offered = 1;
    s->offered_slot = slot;
    return LOYAL_STAGE_OK;
}

int loyal_stage_submit(struct loyal_stage *s, uint64_t ticket) {
    if (!s || s->cancelled || !s->offered || ticket != s->submitted + 1)
        return LOYAL_STAGE_ERROR;
    if (s->offered_slot != UINT32_MAX) {
        s->readers[s->offered_slot] = ticket;
        s->next_slot ^= 1;
    }
    s->submitted = ticket;
    ++s->cursor;
    s->offered = 0;
    return LOYAL_STAGE_OK;
}

int loyal_stage_complete(struct loyal_stage *s, uint64_t ticket) {
    if (!s || ticket <= s->completed || ticket > s->submitted)
        return LOYAL_STAGE_ERROR;
    s->completed = ticket;
    return LOYAL_STAGE_OK;
}

int loyal_stage_cancel(struct loyal_stage *s) {
    if (!s)
        return LOYAL_STAGE_ERROR;
    s->cancelled = 1;
    return s->completed == s->submitted ? LOYAL_STAGE_OK : LOYAL_STAGE_BUSY;
}

int loyal_stage_destroy(struct loyal_stage *s) {
    if (!s)
        return LOYAL_STAGE_ERROR;
    if (s->submitted != s->completed || (!s->cancelled && s->cursor != LOYAL_STAGE_COUNT))
        return LOYAL_STAGE_BUSY;
    free(s);
    return LOYAL_STAGE_OK;
}
