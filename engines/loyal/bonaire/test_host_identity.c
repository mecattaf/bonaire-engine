/* SPDX-License-Identifier: GPL-3.0-only
 * Exercise the production host/cache boundary without opening files or a
 * device. Keep the synthetic constructor private to this translation unit.
 */
#include "host.c"

#define CHECK(x) do { if (!(x)) { fprintf(stderr, "line %d: %s\n", __LINE__, #x); exit(1); } } while (0)

static int fill(void *ctx, uint32_t key, void *dst) {
    (void)ctx;
    memset(dst, (int)key + 1, LOYAL_SLOT_BYTES);
    return 0;
}

static int running(void *ctx) {
    (void)ctx;
    return 0;
}

static int batch(void *ctx, const uint32_t *ids, size_t count, void *dst) {
    for (size_t i = 0; i < count; ++i)
        fill(ctx, ids[i], (unsigned char *)dst + i * LOYAL_SLOT_BYTES);
    return 0;
}

int main(void) {
    const size_t bytes = 8 * LOYAL_SLOT_BYTES;
    unsigned char *ram = calloc(3, bytes);
    struct loyal_host *h = calloc(1, sizeof(*h));
    CHECK(h && ram);
    h->stop = running;
    /* Two adjacent, non-overlapping mappings with equal lengths expose
     * an order bug even if total aperture size and all slot counts match. */
    struct loyal_mapping original[2] = {{ram, 8}, {ram + bytes, 8}};
    struct loyal_mapping copy[2] = {original[0], original[1]};
    CHECK(!loyal_host_matches_experts(NULL, copy, 2));
    CHECK(!loyal_host_matches_experts(h, copy, 2));
    h->cache = loyal_cache_create_spans(original, 2, ram + 2 * bytes, bytes, fill, batch, NULL);
    CHECK(h->cache && loyal_host_matches_experts(h, copy, 2));
    CHECK(!loyal_host_matches_experts(h, NULL, 2));
    CHECK(!loyal_host_matches_experts(h, copy, SIZE_MAX));
    CHECK(!loyal_host_matches_experts(h, copy, 1));
    struct loyal_mapping flat = {ram, 16};
    CHECK(!loyal_host_matches_experts(h, &flat, 1));
    original[0] = copy[1];
    original[1] = copy[0];
    CHECK(!loyal_host_matches_experts(h, original, 2));
    original[0] = copy[0];
    original[1] = copy[1];
    original[1].slots--;
    CHECK(!loyal_host_matches_experts(h, original, 2));
    original[1] = (struct loyal_mapping){ram + 2 * bytes, 8};
    CHECK(!loyal_host_matches_experts(h, original, 2));
    CHECK(loyal_host_matches_experts(h, copy, 2));
    CHECK(!loyal_host_age32(h));
    uint32_t gate[8][4], down[8][4], ids[8] = {0, 1, 2, 3, 4, 5, 6, 7};
    for (unsigned j = 0; j < 2; ++j) {
        CHECK(!loyal_cache_route(h->cache, 0, ids, gate, down));
        CHECK(loyal_host_matches_experts(h, copy, 2));
        for (unsigned i = 0; i < 8; ++i) {
            size_t offset = (j * 8 + i) * LOYAL_SLOT_BYTES;
            CHECK(gate[i][0] == offset && ram[offset] == i + 1);
            CHECK(ram[offset + LOYAL_SLOT_BYTES - 1] == i + 1);
        }
    }
    loyal_cache_destroy(h->cache);
    h->cache = loyal_cache_create_spans(&flat, 1, NULL, 0, fill, batch, NULL);
    CHECK(loyal_host_matches_experts(h, &flat, 1));
    CHECK(!loyal_host_matches_experts(h, copy, 2));
    loyal_cache_destroy(h->cache);
    free(h);
    free(ram);
    puts("host and cache mapping identity checked");
    return 0;
}
