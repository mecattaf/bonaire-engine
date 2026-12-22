/* SPDX-License-Identifier: GPL-3.0-only */
/* Optional compute-host check with a verified bank, quarter table and a
 * seven-step trace. No GPU submissions. Reads one batch per input line. */
#define _POSIX_C_SOURCE 200809L
#include "storage.h"
#include "cache.h"

#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define CHECK(x) do { if (!(x)) { fprintf(stderr, "%d: %s\n", __LINE__, #x); return 1; } } while (0)
struct batch { uint32_t ids[4]; unsigned count; size_t offset; };

int main(int argc, char **argv) {
    CHECK(argc == 4);
    FILE *f = fopen(argv[3], "r");
    CHECK(f);
    struct batch jobs[87] = {0};
    size_t records = 0;
    for (unsigned j = 0; j < 87; j++) {
        struct batch *b = &jobs[j];
        CHECK(fscanf(f, "%u", &b->count) == 1 && b->count && b->count <= 4);
        b->offset = records * LOYAL_SLOT_BYTES;
        records += b->count;
        for (unsigned i = 0; i < b->count; i++)
            CHECK(fscanf(f, "%" SCNu32, &b->ids[i]) == 1 && b->ids[i] < 10240);
    }
    unsigned extra;
    CHECK(records == 104 && fscanf(f, "%u", &extra) == EOF && !ferror(f));
    CHECK(!fclose(f));
    size_t size = records * LOYAL_SLOT_BYTES;
    unsigned char *expected = malloc(size), *out = malloc(size);
    CHECK(expected && out);
    /* Touch both destinations before comparing. First pair warms files. */
    memset(out, 0x7d, size);
    const char schedule[] = "ABABBABAAB";
    for (unsigned round = 0; round < sizeof(schedule)-1; round++) {
        int split = schedule[round] == 'B';
        struct loyal_storage *s = loyal_storage_open(argv[1], LOYAL_IO_POSIX, LOYAL_IO_RANDOM, 4);
        CHECK(s && !loyal_storage_enable_fused(s));
        if (split) CHECK(!loyal_storage_enable_quarters(s, argv[2]));
        unsigned char *dst = round ? out : expected;
        for (unsigned j = 0; j < 87; j++) {
            struct batch *b = &jobs[j];
            CHECK(!loyal_storage_read_many(s, b->ids, b->count, dst + b->offset));
        }
        const struct loyal_io_stats *st = loyal_storage_stats(s);
        CHECK(st->batches == 87 && st->singles == 71 && st->doubles == 15 &&
              st->reads == 104 && st->logical_bytes == size && st->submitted_bytes == size &&
              st->quarter_jobs == (split ? 404 : 0));
        CHECK(!round || !memcmp(expected, out, size));
        CHECK(loyal_storage_enable_quarters(s, argv[2]));
        printf("{\"round\":%u,\"split\":%s,\"bank_ns\":%" PRIu64
               ",\"read_worker_ns\":%" PRIu64 ",\"verify_worker_ns\":%" PRIu64
               ",\"bytes\":%zu}\n", round, split ? "true" : "false", st->fused_ns,
               st->read_worker_ns, st->verify_worker_ns, size);
        CHECK(!loyal_storage_close_checked(s));
    }
    free(out);
    free(expected);
    return 0;
}
