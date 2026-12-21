#include "cache.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define CHECK(expr)                                                                                \
    do {                                                                                           \
        if (!(expr)) {                                                                             \
            fprintf(stderr, "%s:%d: %s\n", __FILE__, __LINE__, #expr);                              \
            exit(1);                                                                               \
        }                                                                                          \
    } while (0)

struct source {
    uint32_t reads, fail_id;
};

static int read_slot(void *ctx, uint32_t id, void *dst) {
    struct source *s = ctx;
    ++s->reads;
    if (id == s->fail_id) {
        memset(dst, 0xff, 1024);
        return -1;
    }
    memset(dst, (int)(id & 255), LOYAL_SLOT_BYTES);
    memcpy(dst, &id, sizeof(id));
    return 0;
}

static void check_route(struct loyal_cache *c, const unsigned char *gpu, uint32_t layer,
                        const uint32_t ids[8]) {
    uint32_t gate[8][4], down[8][4];
    CHECK(!loyal_cache_route(c, layer, ids, gate, down));
    for (unsigned i = 0; i < 8; ++i) {
        uint32_t offset = gate[i][0], id;
        CHECK(offset % LOYAL_SLOT_BYTES == 0 && offset / LOYAL_SLOT_BYTES < 8);
        memcpy(&id, gpu + offset, sizeof(id));
        CHECK(id == layer * 256 + ids[i]);
        CHECK(gpu[offset + LOYAL_SLOT_BYTES - 1] == ids[i]);
        CHECK(gate[i][1] == (ids[i] % 64) * 2097152u % 5);
        CHECK(gate[i][2] == offset + 435968 && gate[i][3] * 2 == offset + 419584);
        CHECK(down[i][0] == offset + 567040);
        CHECK(down[i][1] == (ids[i] % 64) * 1048576u % 5);
        CHECK(down[i][2] == offset + 785152 && down[i][3] * 2 == offset + 776960);
    }
}

int main(void) {
    const size_t bytes = 8 * LOYAL_SLOT_BYTES;
    unsigned char *gpu = malloc(bytes), *host = malloc(bytes);
    struct source s = {0, UINT32_MAX};
    CHECK(gpu && host);
    CHECK(!loyal_cache_create(gpu, bytes - 1, NULL, 0, read_slot, &s));
    CHECK(!loyal_cache_create(gpu, 1959 * LOYAL_SLOT_BYTES, NULL, 0, read_slot, &s));
    CHECK(!loyal_cache_create(gpu, bytes, gpu + 1, bytes - 1, read_slot, &s));
    CHECK(!loyal_cache_create(gpu, bytes, NULL, bytes, read_slot, &s));
    CHECK(!loyal_cache_create(gpu, bytes, host, bytes, NULL, &s));
    struct loyal_cache *c = loyal_cache_create(gpu, bytes, host, bytes, read_slot, &s);
    CHECK(c);
    uint32_t ids[] = {0, 3, 63, 64, 65, 127, 128, 255};
    uint32_t gate[8][4], down[8][4];
    CHECK(loyal_cache_route(c, 40, ids, gate, down));
    CHECK(loyal_cache_route(c, 0, ids, gate, gate));
    ids[7] = 256;
    CHECK(loyal_cache_route(c, 0, ids, gate, down));
    ids[7] = 3;
    CHECK(loyal_cache_route(c, 0, ids, gate, down));
    CHECK(s.reads == 0);
    ids[7] = 255;

    check_route(c, gpu, 0, ids);
    check_route(c, gpu, 0, ids);
    CHECK(s.reads == 8);
    check_route(c, gpu, 39, ids);
    check_route(c, gpu, 0, ids); /* Promote from host. */
    CHECK(s.reads == 16);
    check_route(c, gpu, 2, ids); /* Evict layer 39. */
    check_route(c, gpu, 0, ids);
    CHECK(s.reads == 24);
    check_route(c, gpu, 39, ids);
    CHECK(s.reads == 32);

    s.fail_id = 256 + ids[3];
    CHECK(loyal_cache_route(c, 1, ids, gate, down));
    CHECK(s.reads == 36);
    for (unsigned i = 0; i < 8; ++i)
        for (unsigned j = 0; j < 4; ++j)
            CHECK(gate[i][j] == UINT32_MAX && down[i][j] == UINT32_MAX);
    s.fail_id = UINT32_MAX;
    check_route(c, gpu, 1, ids);
    CHECK(s.reads == 41); /* A partial read is never a cache hit. */
    check_route(c, gpu, 39, ids);
    CHECK(s.reads == 41);
    loyal_cache_destroy(c);

    c = loyal_cache_create(gpu, bytes, NULL, 0, read_slot, &s);
    CHECK(c);
    check_route(c, gpu, 0, ids);
    uint32_t mixed[] = {6, 3, 63, 64, 65, 127, 128, 255};
    check_route(c, gpu, 0, mixed);
    CHECK(s.reads == 50);
    check_route(c, gpu, 0, ids);
    CHECK(s.reads == 51);
    loyal_cache_destroy(c);
    c = loyal_cache_create(gpu, bytes, host, bytes, read_slot, &s);
    CHECK(c);
    struct loyal_offsets batch[2];
    uint32_t pair[16] = {5, 6, 9, 127, 128, 254, 1, 0, 0, 1, 254, 128, 127, 9, 6, 5};
    s.reads = 0;
    CHECK(!loyal_cache_prefill(c, 3, 2, pair, batch));
    CHECK(s.reads == 8);
    for (unsigned i = 0; i < 8; ++i) {
        CHECK(!memcmp(batch[0].gate_up[i], batch[1].gate_up[7-i], 16));
        CHECK(!memcmp(batch[0].down[i], batch[1].down[7-i], 16));
        uint32_t id;
        memcpy(&id, gpu + batch[0].gate_up[i][0], 4);
        CHECK(id == 3 * 256 + pair[i]);
    }
    pair[8] = 15; /* Nine distinct experts cannot be pinned in eight slots. */
    CHECK(loyal_cache_prefill(c, 3, 2, pair, batch));
    CHECK(batch[0].down[0][0] == UINT32_MAX && s.reads == 8);
    pair[8] = 1;
    CHECK(loyal_cache_prefill(c, 3, 2, pair, batch));
    pair[8] = 0;
    s.fail_id = 4 * 256 + 5;
    CHECK(loyal_cache_prefill(c, 4, 2, pair, batch));
    CHECK(batch[1].gate_up[7][0] == UINT32_MAX);
    CHECK(!loyal_cache_prefill(c, 3, 2, pair, batch));
    CHECK(s.reads == 11);
    loyal_cache_destroy(c);
    free(host);
    free(gpu);
    return 0;
}
