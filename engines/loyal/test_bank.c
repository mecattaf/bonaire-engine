/* Explicit host-only exercise with a local, externally prepared expert bank. */
#include "bank.h"
#include "cache.h"

#include <inttypes.h>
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

int main(int argc, char **argv) {
    if (argc != 2) {
        fprintf(stderr, "usage: %s PREPARED_DIRECTORY\n", argv[0]);
        return 2;
    }
    struct loyal_bank *bank = loyal_bank_open(argv[1]);
    CHECK(bank);
    const size_t gpu_bytes = 16 * LOYAL_SLOT_BYTES, host_bytes = 304 * LOYAL_SLOT_BYTES;
    unsigned char *gpu = malloc(gpu_bytes), *host = malloc(host_bytes);
    struct loyal_cache *cache = loyal_cache_create(gpu, gpu_bytes, host, host_bytes,
                                                   loyal_bank_read, bank);
    CHECK(cache);
    CHECK(loyal_bank_read(bank, 40 * 256, gpu) && loyal_bank_reads(bank) == 0);

    /* Each layer touches both boundaries of all four source shards.
     * With only 16 GPU slots, every second-pass promotion must hit host.
     * Repeat each route immediately to check GPU hits independently. */
    const uint32_t ids[8] = {0, 63, 64, 127, 128, 191, 192, 255};
    uint32_t gate[8][4], down[8][4], again[8][4], again_down[8][4];
    uint64_t reads[2];
    for (unsigned pass = 0; pass < 2; ++pass) {
        uint64_t start = loyal_bank_reads(bank);
        for (unsigned layer = 0; layer < 40; ++layer) {
            CHECK(!loyal_cache_route(cache, layer, ids, gate, down));
            for (unsigned j = 0; j < 8; ++j) {
                CHECK(gate[j][0] <= gpu_bytes - LOYAL_SLOT_BYTES);
                CHECK(!loyal_bank_verify(bank, layer * 256 + ids[j], gpu + gate[j][0]));
            }
            uint64_t at = loyal_bank_reads(bank);
            CHECK(!loyal_cache_route(cache, layer, ids, again, again_down));
            CHECK(!memcmp(gate, again, sizeof(gate)) && !memcmp(down, again_down, sizeof(down)));
            CHECK(loyal_bank_reads(bank) == at);
        }
        reads[pass] = loyal_bank_reads(bank) - start;
    }
    CHECK(reads[0] == 320 && reads[1] == 0);

    unsigned char *copy = malloc(LOYAL_SLOT_BYTES);
    CHECK(copy);
    memcpy(copy, gpu + gate[7][0], LOYAL_SLOT_BYTES);
    CHECK(!loyal_bank_verify(bank, 10239, copy));
    copy[LOYAL_SLOT_BYTES - 1] ^= 1;
    CHECK(loyal_bank_verify(bank, 10239, copy));
    free(copy);
    loyal_cache_destroy(cache);
    loyal_bank_close(bank);
    free(gpu);
    free(host);
    printf("{\"platform\":\"host\",\"route\":\"synthetic shard boundaries\","
           "\"layers\":40,\"experts_per_layer\":8,\"gpu_slots\":16,\"exclusive_host_slots\":304,"
           "\"cold_preads\":%" PRIu64 ",\"warm_preads\":%" PRIu64 ","
           "\"immediate_replay_preads\":0,\"post_route_slots_verified\":640,"
           "\"corrupt_copy_rejected\":true,\"console_qualified\":false,"
           "\"inference_supported\":false}\n", reads[0], reads[1]);
    return 0;
}
