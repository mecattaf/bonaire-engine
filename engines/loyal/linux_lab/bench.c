/* SPDX-License-Identifier: GPL-3.0-only */
/* Standalone Strix lab. Read 1..72 verified records, reuse exactly these
 * IDs on every pass and retain only timing counters outside this process. */
#define _POSIX_C_SOURCE 200809L
#include "reader.h"
#include "cache.h"
#include "storage/storage.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/utsname.h>
#include <time.h>

#define CHECK(expr) do { if (!(expr)) { fprintf(stderr, "line %d: %s\n", __LINE__, #expr); exit(1); } } while (0)
#define RECORDS 72
#define ARMS 4

static int mock(void *unused) {
    (void)unused;
    return 0;
}

static uint64_t stamp(clockid_t clock) {
    struct timespec ts;
    CHECK(!clock_gettime(clock, &ts));
    return (uint64_t)ts.tv_sec * 1000000000 + ts.tv_nsec;
}

struct job {
    uint32_t count, ids[8];
};

struct arm {
    const char *name;
    struct loyal_storage *storage;
    struct loyal_stage *stage;
};

static uint64_t bytes(const struct arm *a) {
    return a->stage ? loyal_stage_bytes(a->stage) : loyal_storage_stats(a->storage)->logical_bytes;
}

/* Untimed cross-check with eight independent allocations and per-request
 * guards. Reuse the allocations in reverse order after each completion. */
static void check_scatter(struct loyal_stage *s, const struct job *trace,
                          unsigned jobs, const unsigned char *expected) {
    uint64_t before = loyal_stage_bytes(s);
    uint8_t *parts[8];
    for (unsigned i = 0; i < 8; ++i) {
        uint8_t *p = malloc(LOYAL_SLOT_BYTES + 2);
        CHECK(p);
        parts[7-i] = p+1;
    }
    size_t off = 0;
    for (unsigned j = 0; j < jobs; ++j) {
        const struct job *b = trace + j;
        for (unsigned i = 0; i < b->count; ++i)
            memset(parts[i]-1, 0x5a, LOYAL_SLOT_BYTES+2);
        CHECK(!loyal_stage_readv(s, b->ids, b->count, parts));
        for (unsigned i = 0; i < b->count; ++i) {
            CHECK(parts[i][-1] == 0x5a && parts[i][LOYAL_SLOT_BYTES] == 0x5a);
            CHECK(!memcmp(expected + off, parts[i], LOYAL_SLOT_BYTES));
            off += LOYAL_SLOT_BYTES;
        }
    }
    CHECK(loyal_stage_bytes(s) - before == off);
    for (unsigned i = 0; i < 8; ++i)
        free(parts[i]-1);
}

static void run(const struct arm *a, int round, unsigned depth, const struct job *trace,
                unsigned jobs, unsigned char *dst, const unsigned char *expected) {
    uint64_t before = bytes(a);
    uint64_t cpu = stamp(CLOCK_PROCESS_CPUTIME_ID);
    uint64_t begin = stamp(CLOCK_MONOTONIC);
    size_t off = 0;
    for (unsigned j = 0; j < jobs; ++j) {
        const struct job *b = trace + j;
        if (a->stage)
            CHECK(!loyal_stage_read_many(a->stage, b->ids, b->count, dst + off));
        else
            CHECK(!loyal_storage_read_many(a->storage, b->ids, b->count, dst + off));
        off += b->count * LOYAL_SLOT_BYTES;
    }
    uint64_t wall = stamp(CLOCK_MONOTONIC) - begin;
    cpu = stamp(CLOCK_PROCESS_CPUTIME_ID) - cpu;
    CHECK(bytes(a) - before == off);
    if (!expected)
        return;
    CHECK(!memcmp(expected, dst, off));
    printf("{\"depth\":%u,\"round\":%d,\"arm\":\"%s\",\"calls\":%u,\"bytes\":%zu,"
           "\"wall_ns\":%llu,\"cpu_ns\":%llu,\"exact\":true,\"untimed_scatter_exact\":true}\n",
           depth, round, a->name, jobs, off, (unsigned long long)wall, (unsigned long long)cpu);
}

int main(int argc, char **argv) {
    struct utsname host;
    CHECK(!uname(&host) && !strcmp(host.nodename, "strix-coordinator"));
    CHECK(argc == 3 && strlen(argv[2]) == 1 && strchr("124", argv[2][0]));
    unsigned depth = (unsigned)(argv[2][0] - '0');
    struct job trace[RECORDS];
    _Static_assert(sizeof(struct job) == 36, "packed ID trace required");
    unsigned jobs = 0, count = 0;
    while (jobs < RECORDS) {
        size_t got = fread(trace + jobs, 1, sizeof(*trace), stdin);
        if (!got)
            break;
        unsigned n = trace[jobs].count;
        CHECK(got == sizeof(*trace) && n && n <= 8 && count + n <= RECORDS);
        count += n;
        ++jobs;
    }
    CHECK(jobs && getchar() == EOF && !ferror(stdin));
    struct arm arms[ARMS] = {{.name="stock"}, {.name="fused"}, {.name="stage"}, {.name="cut128"}};
    size_t length = count * LOYAL_SLOT_BYTES;
    unsigned char *expected = malloc(length), *dst = malloc(length);
    CHECK(expected && dst);
    for (int i = 0; i < ARMS; ++i) {
        struct arm *a = arms + i;
        if (i < 2) {
            a->storage = loyal_storage_open_checked(argv[1], 0, LOYAL_IO_POSIX, LOYAL_IO_RANDOM,
                                                    depth, mock, NULL);
            CHECK(a->storage);
            if (i)
                CHECK(!loyal_storage_enable_fused(a->storage));
        } else {
            a->stage = loyal_stage_open(argv[1], depth, i == 2 ? 0 : 128, mock, NULL);
            CHECK(a->stage);
        }
    }
    /* Warm both output regions and every handle before recording timings. */
    run(arms, -1, depth, trace, jobs, expected, NULL);
    memset(dst, 0, length);
    for (int i = 1; i < ARMS; ++i)
        run(arms + i, -1, depth, trace, jobs, dst, NULL);
    check_scatter(arms[2].stage, trace, jobs, expected);
    check_scatter(arms[3].stage, trace, jobs, expected);
    /* Rotate a balanced 4x4 order and then reverse it. Never alter the
     * per-arm request order or include output comparisons in timings. */
    const unsigned order[ARMS] = {0, 1, 3, 2};
    for (int r = 0; r < 8; ++r) {
        for (int j = 0; j < ARMS; ++j) {
            unsigned k = (order[r < 4 ? j : ARMS-1-j] + r) % ARMS;
            memset(dst, 0, length);
            run(arms + k, r, depth, trace, jobs, dst, expected);
        }
    }
    CHECK(!fflush(stdout));
    for (int i = 0; i < ARMS; ++i) {
        CHECK(!loyal_storage_close_checked(arms[i].storage));
        CHECK(!loyal_stage_close_checked(arms[i].stage));
    }
    free(dst);
    free(expected);
    return 0;
}
