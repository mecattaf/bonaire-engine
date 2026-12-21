/* Host-only replay. Input is a contiguous [tokens,40,8] array of byte IDs. */
#include "bank.h"
#include "cache.h"

#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>

#define CHECK(x) do { if (!(x)) { fprintf(stderr, "failed: %s\n", #x); return 1; } } while (0)

int main(int argc, char **argv) {
    if (argc != 2) {
        fprintf(stderr, "usage: %s CACHE < trace.u8\n", argv[0]);
        return 2;
    }
    static uint8_t input[256][40][8];
    static struct loyal_offsets batch[256];
    uint32_t ids[256 * 8];
    size_t bytes = fread(input, 1, sizeof(input), stdin);
    CHECK(bytes && !(bytes % 320) && fgetc(stdin) == EOF && !ferror(stdin));
    size_t tokens = bytes / 320;
    /* Even a 256-slot device arena and zero host cache suffice for one layer. */
    const size_t size = 256 * LOYAL_SLOT_BYTES;
    unsigned char *arena = malloc(size);
    struct loyal_bank *bank = loyal_bank_open(argv[1]);
    CHECK(arena && bank);
    struct loyal_cache *cache = loyal_cache_create_batched(arena, size, NULL, 0, loyal_bank_read,
                                                        loyal_bank_read_run, bank, 0);
    CHECK(cache);
    CHECK(loyal_bank_read_run(bank, 10239, 2, arena));
    CHECK(loyal_bank_read_run(bank, 0, 0, arena));
    CHECK(loyal_bank_read_run(bank, 0, LOYAL_MAX_RUN + 1, arena));
    CHECK(!loyal_bank_reads(bank));
    unsigned total = 0, peak = 0, jobs = 0;
    for (unsigned l = 0; l < 40; ++l) {
        unsigned unique = 0;
        unsigned seen[256] = {0};
        for (size_t t = 0; t < tokens; ++t)
            for (unsigned i = 0; i < 8; ++i) {
                unsigned expert = input[t][l][i];
                ids[t * 8 + i] = expert;
                if (!seen[expert]++)
                    ++unique;
            }
        total += unique;
        if (unique > peak)
            peak = unique;
        CHECK(!loyal_cache_prefill(cache, l, tokens, ids, batch));
        unsigned streak = 0;
        for (unsigned e = 0; e < 256; ++e) {
            streak = seen[e] ? streak + 1 : 0;
            if (streak % LOYAL_MAX_RUN == 1)
                ++jobs;
        }
        CHECK(loyal_bank_reads(bank) == jobs);
        CHECK(loyal_bank_verified_slots(bank) == total);
        /* Cold layers load in physical order. Verify every token's restored
         * dispatch order against an independently indexed slot table. */
        size_t offsets[256];
        unsigned next = 0;
        for (unsigned e = 0; e < 256; ++e)
            if (seen[e]) {
                offsets[e] = ((total - unique + next++) % 256) * LOYAL_SLOT_BYTES;
                CHECK(!loyal_bank_verify(bank, l * 256 + e, arena + offsets[e]));
            }
        for (size_t t = 0; t < tokens; ++t)
            for (unsigned i = 0; i < 8; ++i) {
                unsigned expert = input[t][l][i];
                CHECK(batch[t].gate_up[i][0] == offsets[expert]);
                CHECK(batch[t].down[i][0] == offsets[expert] + 567040);
            }
    }
    printf("{\"tokens\":%zu,\"requests\":%zu,\"verified_slot_reads\":%" PRIu64
           ",\"pread_calls\":%" PRIu64 ",\"max_run_slots\":%u"
           ",\"peak_layer_slots\":%u,\"bytes\":%" PRIu64
           ",\"device_executed\":false}\n", tokens, bytes, loyal_bank_verified_slots(bank),
           loyal_bank_reads(bank), LOYAL_MAX_RUN, peak, loyal_bank_verified_slots(bank) * LOYAL_SLOT_BYTES);
    loyal_cache_destroy(cache);
    loyal_bank_close(bank);
    free(arena);
    return 0;
}
