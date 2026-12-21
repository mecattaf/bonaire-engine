/* SPDX-License-Identifier: GPL-3.0-only */
#include "stage.h"

#include <stdio.h>
#include <stdlib.h>

#define CHECK(expr)                                                                                \
    do {                                                                                           \
        if (!(expr)) {                                                                             \
            fprintf(stderr, "%s:%d: %s\n", __FILE__, __LINE__, #expr);                              \
            exit(1);                                                                               \
        }                                                                                          \
    } while (0)

#define KV UINT64_C(3155435520)
#define BANK UINT64_C(2580111360)
#define TILE UINT64_C(18800640)
#define PLANE UINT64_C(33554432)
#define NONE UINT64_MAX
static struct loyal_stage_item items[LOYAL_STAGE_COUNT];

/* Same byte counts and alias positions as the 27B layout. Group by placement
 * here to force consecutive copies and exercise pressure on both slots. */
static void geometry(void) {
    const unsigned counts[] = {57, 32, 16, 16, 15};
    const uint64_t sizes[] = {TILE, 1105920, 11059200, 6635520, 13271040};
    const uint64_t pack[] = {6635520, 6635520, 11059200, 6635520};
    uint64_t bank = 0, hot = 0;
    unsigned i = 0;
    for (unsigned g = 0; g < 5; ++g)
        for (unsigned j = 0; j < counts[g]; ++j) {
            items[i++] = (struct loyal_stage_item){sizes[g], NONE, bank, NONE};
            bank += sizes[g];
        }
    for (unsigned p = 0; p < 32; ++p) {
        uint64_t end = KV + (p + 1) * PLANE;
        for (unsigned j = 0; j < 4; ++j) {
            end -= pack[j];
            items[i++] = (struct loyal_stage_item){pack[j], NONE, bank, end};
            bank += pack[j];
        }
    }
    CHECK(bank == BANK && i == 264);
    while (i < LOYAL_STAGE_COUNT) {
        uint64_t bytes = i == 264 ? 13271040 : TILE;
        items[i++] = (struct loyal_stage_item){bytes, hot, NONE, NONE};
        hot += bytes;
    }
    CHECK(hot <= KV);
}

static struct loyal_stage *create(void) {
    return loyal_stage_create(items, LOYAL_STAGE_COUNT, KV, BANK, TILE);
}

static void sweep(struct loyal_stage *s, uint32_t pos, uint32_t rows, unsigned expected_aliases,
                  uint64_t expected_bytes) {
    unsigned hits = 0, copies = 0;
    uint64_t bytes = 0, last = 0;
    struct loyal_stage_op op;
    CHECK(loyal_stage_begin(s, pos, rows) == LOYAL_STAGE_OK);
    for (unsigned i = 0; i < LOYAL_STAGE_COUNT; ++i) {
        const struct loyal_stage_item *item = items + i;
        CHECK(loyal_stage_next(s, &op) == LOYAL_STAGE_OK);
        CHECK(op.index == i && op.rows == rows && op.bytes == item->bytes);
        if (op.kind == LOYAL_STAGE_COPY) {
            CHECK(op.slot == copies % 2 && op.bank == item->bank);
            CHECK(op.gpu == KV + 32 * PLANE + op.slot * TILE);
            ++copies;
            bytes += op.bytes;
        } else {
            CHECK(op.bank == NONE && op.slot == UINT32_MAX);
            if (op.kind == LOYAL_STAGE_ALIAS) {
                CHECK(op.gpu == item->tail);
                CHECK((op.gpu - KV) % PLANE >= (pos + rows) * UINT64_C(2048));
                ++hits;
            } else {
                CHECK(op.kind == LOYAL_STAGE_RESIDENT && op.gpu == item->resident);
            }
        }
        last = op.ticket;
        CHECK(loyal_stage_submit(s, last) == LOYAL_STAGE_OK);
        if (i + 1 < LOYAL_STAGE_COUNT)
            CHECK(loyal_stage_complete(s, last) == LOYAL_STAGE_OK);
    }
    CHECK(hits == expected_aliases && copies == 264 - hits && bytes == expected_bytes);
    CHECK(loyal_stage_next(s, &op) == LOYAL_STAGE_DONE);
    CHECK(loyal_stage_begin(s, 0, 1) == LOYAL_STAGE_BUSY);
    CHECK(loyal_stage_destroy(s) == LOYAL_STAGE_BUSY);
    CHECK(loyal_stage_complete(s, last) == LOYAL_STAGE_OK);
}

static void boundaries(void) {
    struct loyal_stage *s = create();
    struct loyal_stage_op op;
    CHECK(s && loyal_stage_next(s, &op) == LOYAL_STAGE_ERROR);
    CHECK(loyal_stage_begin(s, 0, 0) == LOYAL_STAGE_ERROR);
    CHECK(loyal_stage_begin(s, 0, 33) == LOYAL_STAGE_ERROR);
    CHECK(loyal_stage_begin(s, 16384, 1) == LOYAL_STAGE_ERROR);
    CHECK(loyal_stage_begin(s, UINT32_MAX, 32) == LOYAL_STAGE_ERROR);
    sweep(s, 1232, 32, 128, 1589207040);
    sweep(s, 1264, 1, 96, 1801543680);
    sweep(s, 0, 1, 96, 1801543680); /* Rewind cannot revive retired aliases. */
    sweep(s, 4503, 1, 96, 1801543680);
    sweep(s, 4473, 32, 64, 2155438080); /* Last pending row crosses the alias. */
    sweep(s, 9903, 1, 64, 2155438080);
    sweep(s, 9904, 1, 32, 2367774720);
    sweep(s, 13143, 1, 32, 2367774720);
    sweep(s, 13144, 1, 0, BANK);
    sweep(s, 16352, 32, 0, BANK);
    sweep(s, 0, 32, 0, BANK);
    CHECK(loyal_stage_destroy(s) == LOYAL_STAGE_OK);
}

static void ownership(void) {
    struct loyal_stage *s = create();
    struct loyal_stage_op a, b;
    CHECK(s && loyal_stage_begin(s, 0, 8) == LOYAL_STAGE_OK);
    CHECK(loyal_stage_next(s, &a) == LOYAL_STAGE_OK && a.slot == 0);
    CHECK(loyal_stage_next(s, &b) == LOYAL_STAGE_BUSY && b.gpu == NONE);
    CHECK(loyal_stage_submit(s, a.ticket + 1) == LOYAL_STAGE_ERROR);
    CHECK(loyal_stage_complete(s, a.ticket) == LOYAL_STAGE_ERROR);
    CHECK(loyal_stage_submit(s, a.ticket) == LOYAL_STAGE_OK);
    CHECK(loyal_stage_submit(s, a.ticket) == LOYAL_STAGE_ERROR);
    CHECK(loyal_stage_next(s, &b) == LOYAL_STAGE_OK && b.slot == 1);
    CHECK(loyal_stage_submit(s, b.ticket) == LOYAL_STAGE_OK);
    CHECK(loyal_stage_next(s, &b) == LOYAL_STAGE_BUSY);
    CHECK(loyal_stage_complete(s, a.ticket) == LOYAL_STAGE_OK);
    CHECK(loyal_stage_complete(s, a.ticket) == LOYAL_STAGE_ERROR);
    CHECK(loyal_stage_next(s, &b) == LOYAL_STAGE_OK && b.slot == 0 && b.index == 2);
    CHECK(loyal_stage_submit(s, b.ticket) == LOYAL_STAGE_OK);
    CHECK(loyal_stage_next(s, &a) == LOYAL_STAGE_BUSY);
    CHECK(loyal_stage_cancel(s) == LOYAL_STAGE_BUSY);
    CHECK(loyal_stage_begin(s, 0, 1) == LOYAL_STAGE_ERROR);
    CHECK(loyal_stage_destroy(s) == LOYAL_STAGE_BUSY);
    CHECK(loyal_stage_complete(s, b.ticket) == LOYAL_STAGE_OK);
    CHECK(loyal_stage_next(s, &a) == LOYAL_STAGE_ERROR);
    CHECK(loyal_stage_destroy(s) == LOYAL_STAGE_OK);

    s = create();
    CHECK(s && loyal_stage_begin(s, 0, 1) == LOYAL_STAGE_OK);
    CHECK(loyal_stage_next(s, &a) == LOYAL_STAGE_OK);
    CHECK(loyal_stage_destroy(s) == LOYAL_STAGE_BUSY);
    CHECK(loyal_stage_cancel(s) == LOYAL_STAGE_OK); /* CPU copy failed before submission. */
    CHECK(loyal_stage_submit(s, a.ticket) == LOYAL_STAGE_ERROR);
    CHECK(loyal_stage_destroy(s) == LOYAL_STAGE_OK);
}

static void invalid_geometry(void) {
    CHECK(!loyal_stage_create(items, 399, KV, BANK, TILE));
    CHECK(!loyal_stage_create(items, 400, KV, BANK - 4096, TILE));
    CHECK(!loyal_stage_create(items, 400, KV, BANK + (1u << 30), TILE));
    CHECK(!loyal_stage_create(items, 400, KV + 1048576, BANK, TILE));
    CHECK(!loyal_stage_create(items, 400, KV, BANK, UINT64_MAX - 4095));
    items[0].bank = UINT64_MAX - 255;
    CHECK(!create());
    items[0].bank = items[1].bank;
    CHECK(!create());
    geometry();
    items[136].tail = KV + PLANE - 256;
    CHECK(!create());
    items[136].tail = items[137].tail;
    CHECK(!create());
    items[136].tail = KV - 256;
    CHECK(!create());
    geometry();
    items[264].resident = items[265].resident;
    CHECK(!create());
    items[264].resident = 0;
    items[264].bank = 0;
    CHECK(!create());
}

int main(void) {
    geometry();
    boundaries();
    ownership();
    invalid_geometry();
    return 0;
}
