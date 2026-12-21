/* SPDX-License-Identifier: GPL-3.0-only */
/* Single attended storage pass. This binary never changes a lease or fan setting. */
#define _POSIX_C_SOURCE 200809L
#define _FILE_OFFSET_BITS 64
#include "cache.h"
#include "governor.h"
#include "hash.h"
#include "nfs.h"
#include "storage.h"
#include <fcntl.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

struct guard {
    const char *path;
    char boot[BNR_GOV_BOOT_MAX];
    uint64_t checked;
    int stopped;
};

static int inspect(struct guard *g, int force) {
    uint64_t now = bnr_monotonic_ns();
    if (g->stopped)
        return 1;
    if (!force && g->checked && now >= g->checked && now - g->checked < 100000000)
        return 0;
    bnr_lease l = {0};
    bnr_telemetry t = {0};
    if (!now || now < g->checked || bnr_lease_read(g->path, &l) ||
        bnr_lease_validate(&l, g->boot, bnr_monotonic_ns(), UINT64_C(5000000000)) || l.level ||
        l.idle_gap_ms || l.prefill_chunk_limit < 8 || bnr_telemetry_read("/sys", "/proc", &t) ||
        !t.ps4_valid || !t.k10_valid || !t.fan_setpoint_valid ||
        !(t.ps4_c > 0 && t.ps4_c < 82 && t.k10_c > 0 && t.k10_c < 82) || t.fan_setpoint_c != 80 ||
        t.gpu_reset || t.mem_available < ((g->checked ? 432ull : 2048ull) << 20)) {
        g->stopped = 1;
        fprintf(stderr, "refused storage trial, check existing lease, temperatures and memory\n");
    }
    g->checked = now;
    return g->stopped;
}

static int stop(void *ctx) {
    return inspect(ctx, 0);
}

/* Little-endian input, fixed maximum of one route per layer or two groups
 * of eight pages per position. No file names or offsets in the trace. */
struct request {
    uint32_t position, count, ids[8];
};
_Static_assert(sizeof(struct request) == 40, "unexpected trace layout");
enum { POSITIONS = 48, MAX_REQUESTS = POSITIONS * 40 };
static struct request trace[MAX_REQUESTS];

static size_t read_trace(const char *path, int pages, char hex[65]) {
    int fd = open(path, O_RDONLY | O_CLOEXEC | O_NOFOLLOW | O_NONBLOCK);
    if (fd < 0)
        return 0;
    struct stat st;
    if (fstat(fd, &st) || !S_ISREG(st.st_mode) || st.st_size < 1 ||
        st.st_size > (off_t)sizeof(trace) || st.st_size % sizeof(trace[0]) ||
        pread(fd, trace, st.st_size, 0) != st.st_size) {
        close(fd);
        return 0;
    }
    close(fd);
    size_t n = st.st_size / sizeof(trace[0]);
    uint32_t prev = 0, batches = 0;
    for (size_t i = 0; i < n; ++i) {
        const struct request *r = trace + i;
        if (r->position < prev || r->position >= POSITIONS || !r->count || r->count > 8)
            return 0;
        if (prev != r->position)
            batches = 0;
        prev = r->position;
        if (++batches > (pages ? 2u : 40u))
            return 0;
        for (size_t j = 0; j < 8; ++j) {
            uint32_t id = r->ids[j];
            if (j >= r->count) {
                if (id)
                    return 0;
                continue;
            }
            if (id >= (pages ? LOYAL_PAGE_COUNT : 40u * 256u) ||
                (!pages && id / 256 != r->ids[0] / 256))
                return 0;
            for (size_t k = 0; k < j; ++k)
                if (id == r->ids[k])
                    return 0;
        }
    }
    bnr_sha256 digest;
    unsigned char hash[32];
    bnr_sha256_init(&digest);
    bnr_sha256_update(&digest, trace, st.st_size);
    bnr_sha256_final(&digest, hash);
    bnr_sha256_hex(hash, hex);
    return n;
}

static int compare_u64(const void *pa, const void *pb) {
    uint64_t a = *(const uint64_t *)pa, b = *(const uint64_t *)pb;
    return (a > b) - (a < b);
}

int main(int argc, char **argv) {
    if ((argc != 8 && argc != 9) ||
        (argc == 9 && strcmp(argv[8], "nfs-root") && strcmp(argv[8], "nfs-model")) ||
        (strcmp(argv[2], "bank") && strcmp(argv[2], "pages")) ||
        (strcmp(argv[5], "posix") && strcmp(argv[5], "uring") && strcmp(argv[5], "aio") &&
         strcmp(argv[5], "aio-overlap")) ||
        (!strncmp(argv[5], "aio", 3) && strcmp(argv[6], "direct")) ||
        (strcmp(argv[6], "normal") && strcmp(argv[6], "random") && strcmp(argv[6], "direct")) ||
        (strcmp(argv[7], "1") && strcmp(argv[7], "2") && strcmp(argv[7], "4"))) {
        fprintf(stderr, "usage: loyal-storage-trial DIRECTORY bank|pages TRACE EXISTING_LEASE "
                        "posix|uring|aio|aio-overlap normal|random|direct 1|2|4 "
                        "[nfs-root|nfs-model] (aio requires direct)\n");
        return 2;
    }
    int pages = !strcmp(argv[2], "pages");
    enum loyal_io_backend backend = !strcmp(argv[5], "aio-overlap") ? LOYAL_IO_AIO_OVERLAP
                                    : !strcmp(argv[5], "aio")       ? LOYAL_IO_AIO
                                    : !strcmp(argv[5], "uring")     ? LOYAL_IO_URING
                                                                    : LOYAL_IO_POSIX;
    enum loyal_io_mode mode = !strcmp(argv[6], "direct")   ? LOYAL_IO_DIRECT
                              : !strcmp(argv[6], "random") ? LOYAL_IO_RANDOM
                                                           : LOYAL_IO_NORMAL;
    unsigned depth = (unsigned)(argv[7][0] - '0');
    struct guard gate = {.path = argv[4]};
    if (bnr_boot_id("/proc", gate.boot, sizeof(gate.boot)) || inspect(&gate, 1))
        return 40;
    char trace_hash[65];
    size_t n = read_trace(argv[3], pages, trace_hash);
    if (!n) {
        fprintf(stderr, "invalid or missing trace\n");
        return 3;
    }
    if (inspect(&gate, 1))
        return 40;
    uint64_t start = bnr_monotonic_ns();
    struct loyal_storage *s =
        loyal_storage_open_checked(argv[1], pages, backend, mode, depth, stop, &gate);
    if (!s) {
        perror("storage admission");
        return gate.stopped ? 40 : 4;
    }
    uint64_t opened = bnr_monotonic_ns();
    struct loyal_nfs_sample before, after, delta;
    int monitor = argc == 9;
    enum loyal_nfs_profile profile =
        monitor && !strcmp(argv[8], "nfs-model") ? LOYAL_NFS_MODEL : LOYAL_NFS_ROOT;
    if (monitor && loyal_nfs_sample_fd(loyal_storage_data_fd(s), profile, &before)) {
        fprintf(stderr, "refused NFS profile, mount identity, options or counters unavailable\n");
        loyal_storage_close(s);
        return 9;
    }
    uint64_t replay = bnr_monotonic_ns();
    uint64_t positions[POSITIONS] = {0};
    int status = 0;
    unsigned char *dst = malloc(8u * (pages ? LOYAL_PAGE_BYTES : LOYAL_SLOT_BYTES));
    if (!dst || !start || opened < start || replay < opened)
        status = 5;
    for (size_t i = 0; !status && i < n; ++i) {
        const struct request *r = trace + i;
        uint64_t t = bnr_monotonic_ns();
        if (!t || loyal_storage_read_many(s, r->ids, r->count, dst)) {
            fprintf(stderr, "storage or verification failed at batch %zu\n", i);
            status = 6;
            break;
        }
        uint64_t end = bnr_monotonic_ns();
        if (end < t) {
            status = 7;
            break;
        }
        positions[r->position] += end - t;
    }
    uint64_t end = bnr_monotonic_ns();
    struct loyal_io_stats stats = *loyal_storage_stats(s);
    if (!status && monitor &&
        (loyal_nfs_sample_fd(loyal_storage_data_fd(s), profile, &after) ||
         loyal_nfs_delta(&before, &after, &delta))) {
        fprintf(stderr, "NFS accounting or mount identity changed\n");
        status = 9;
    }
    free(dst);
    uint64_t closing = bnr_monotonic_ns();
    if (loyal_storage_close_checked(s)) {
        perror("storage teardown");
        return 10;
    }
    uint64_t closed = bnr_monotonic_ns();
    if (!closing || closed < closing)
        return 7;
    if (inspect(&gate, 1))
        return 40;
    if (status || end < replay)
        return status ? status : 7;
    qsort(positions, POSITIONS, sizeof(*positions), compare_u64);
    if (monitor) {
        printf("{\"nfs\":{\"profile\":\"%s\",\"mount_id\":%u,\"rsize\":%u,"
               "\"server_read_bytes\":%" PRIu64 ",\"read_ops\":%" PRIu64
               ",\"read_replies_bytes\":%" PRIu64 "},",
               argv[8], delta.mount_id, delta.rsize, delta.server_read_bytes, delta.read_ops,
               delta.read_replies_bytes);
    } else {
        printf("{");
    }
    printf("\"close_ns\":%" PRIu64 ",", closed - closing);
    printf("\"kind\":\"%s\",\"backend\":\"%s\",\"mode\":\"%s\","
           "\"depth\":%u,\"trace_sha256\":\"%s\",\"requests\":%zu,"
           "\"batches\":%" PRIu64 ",\"verified_records\":%" PRIu64 ",\"logical_bytes\":%" PRIu64
           ",\"submitted_bytes\":%" PRIu64
           ",\"reported_memory_alignment\":%u,\"reported_offset_alignment\":%u,"
           "\"open_ns\":%" PRIu64 ",\"fetch_ns\":%" PRIu64 ",\"verify_copy_ns\":%" PRIu64
           ",\"elapsed_ns\":%" PRIu64 ",\"p50_position_ns\":%" PRIu64
           ",\"p95_position_ns\":%" PRIu64 ",\"max_position_ns\":%" PRIu64
           ",\"console_qualified\":false,\"inference_supported\":false}\n",
           argv[2], argv[5], argv[6], depth, trace_hash, n, stats.batches, stats.reads,
           stats.logical_bytes, stats.submitted_bytes, stats.reported_memory_alignment,
           stats.reported_offset_alignment, opened - start, stats.fetch_ns, stats.verify_copy_ns,
           end - replay, positions[23], positions[45], positions[47]);
    return fflush(stdout) || ferror(stdout) ? 8 : 0;
}
