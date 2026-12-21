/* Host-only read + verification replay. Each input record is [40][8] byte IDs. */
#define _POSIX_C_SOURCE 200809L
#include "bank.h"
#include "cache.h"

#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

#define CHECK(x) do { if (!(x)) { fprintf(stderr, "failed: %s\n", #x); return 1; } } while (0)

static uint64_t now_ns(void) {
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC, &t))
        exit(1);
    return (uint64_t)t.tv_sec * 1000000000 + t.tv_nsec;
}

int main(int argc, char **argv) {
    CHECK(argc == 2);
    static uint8_t input[256][40][8];
    size_t n = fread(input, 1, sizeof(input), stdin);
    CHECK(n && n % 320 == 0 && fgetc(stdin) == EOF && !ferror(stdin));
    const size_t gpu_size = 256 * LOYAL_SLOT_BYTES, host_size = 512 * LOYAL_SLOT_BYTES;
    unsigned char *gpu = malloc(gpu_size), *host = malloc(host_size);
    CHECK(gpu && host);
    uint64_t baseline = 0;
    for (unsigned threads = 1; threads <= 4; threads *= 2) {
        struct loyal_bank *bank = loyal_bank_open(argv[1]);
        CHECK(bank);
        struct loyal_cache *c = loyal_cache_create_batched(gpu, gpu_size, host, host_size,
                                    loyal_bank_read, loyal_bank_read_run, bank, threads);
        CHECK(c);
        uint64_t elapsed = 0;
        for (size_t t = 0; t < n / 320; ++t) {
            for (unsigned l = 0; l < 40; ++l) {
                uint32_t ids[8], gate[8][4], down[8][4];
                for (unsigned i = 0; i < 8; ++i)
                    ids[i] = input[t][l][i];
                uint64_t start = now_ns();
                CHECK(!loyal_cache_route(c, l, ids, gate, down));
                elapsed += now_ns() - start;
                for (unsigned i = 0; i < 8; ++i) {
                    CHECK(gate[i][0] <= gpu_size - LOYAL_SLOT_BYTES);
                    CHECK(down[i][0] == gate[i][0] + 567040);
                    CHECK(!loyal_bank_verify(bank, 256*l + ids[i], gpu + gate[i][0]));
                }
            }
        }
        uint64_t reads = loyal_bank_reads(bank);
        if (threads == 1)
            baseline = reads;
        CHECK(reads == baseline && reads == loyal_bank_verified_slots(bank));
        printf("{\"threads\":%u,\"positions\":%zu,\"verified_destinations\":%zu,"
               "\"gpu_slots\":256,\"host_slots\":512,\"reads\":%" PRIu64
               ",\"route_ns\":%" PRIu64 ",\"device_executed\":false}\n",
               threads, n/320, n, reads, elapsed);
        loyal_cache_destroy(c);
        loyal_bank_close(bank);
    }
    free(gpu);
    free(host);
    return 0;
}
