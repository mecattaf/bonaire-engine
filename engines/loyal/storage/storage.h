/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef BONAIRE_LOYAL_STORAGE_H
#define BONAIRE_LOYAL_STORAGE_H

#include <stddef.h>
#include <stdint.h>

enum loyal_io_backend { LOYAL_IO_POSIX, LOYAL_IO_URING, LOYAL_IO_AIO, LOYAL_IO_AIO_OVERLAP };
enum loyal_io_mode { LOYAL_IO_NORMAL, LOYAL_IO_RANDOM, LOYAL_IO_DIRECT };
#define LOYAL_PAGE_BYTES 4096u
#define LOYAL_PAGE_COUNT (128u * 8447u)

struct loyal_storage;
struct loyal_io_stats {
    uint64_t batches, reads, logical_bytes, submitted_bytes;
    uint64_t fetch_ns, verify_copy_ns;
    uint32_t reported_memory_alignment, reported_offset_alignment;
    /* Fused handles report one combined wall clock per completed group.
     * The separate fetch and verify/copy counters stay zero in this mode. */
    uint64_t fused_ns;
    /* Worker times sum across parallel jobs, never subtract them from wall. */
    uint64_t singles, doubles, quarter_jobs, read_worker_ns, verify_worker_ns;
};

/* Experts use the authenticated bank. Pages require pages.sha256 from pages.py.
 * Each handle has one owning caller, including through callbacks. Never submit to
 * it concurrently or close it while in use. No mode or queue depth fallback. */
struct loyal_storage *loyal_storage_open(const char *directory, enum loyal_io_backend backend,
                                         enum loyal_io_mode mode, unsigned depth);
struct loyal_storage *loyal_storage_open_pages(const char *directory, enum loyal_io_backend backend,
                                               enum loyal_io_mode mode, unsigned depth);
/* Optional admission callback returns nonzero to STOP. Called only on owner
 * thread, including during table authentication and between I/O batches. */
struct loyal_storage *loyal_storage_open_checked(const char *directory, int pages,
                                                 enum loyal_io_backend backend,
                                                 enum loyal_io_mode mode, unsigned depth,
                                                 int (*stop)(void *), void *ctx);
/* AIO is Linux native direct I/O only. A teardown error prevents release of
 * kernel-visible memory. Stop this process on checked teardown failure. */
int loyal_storage_close_checked(struct loyal_storage *s);
void loyal_storage_close(struct loyal_storage *s);

/* Opt in after open, before reading. Only buffered POSIX handles support
 * this mode. Each worker reads and authenticates in its own part of dst.
 * Supply private CPU staging, never a published slot or device mapping.
 * Consume only after success. A failed group clears the entire request.
 * The owner checks admission before and after each group of <= depth. */
int loyal_storage_enable_fused(struct loyal_storage *s);
/* Optional v2 quarter hashes. Requires a depth-four fused bank before first use. */
int loyal_storage_enable_quarters(struct loyal_storage *s, const char *path);

/* 1..8 distinct IDs, supplied in request order. Caller provides n records of
 * LOYAL_SLOT_BYTES or LOYAL_PAGE_BYTES, disjoint from ids. Consume only on
 * success. A read, verification or admission failure poisons the handle. */
int loyal_storage_read_many(void *ctx, const uint32_t *ids, size_t n, void *dst);
int loyal_storage_read(void *ctx, uint32_t id, void *dst);
/* Borrowed exclusively for read-only mount inspection. Do not close or alter it. */
int loyal_storage_data_fd(const struct loyal_storage *s);
int loyal_storage_is_pages(const struct loyal_storage *s);
/* Optional 296,960 bytes for verified Engram packets across calls. Only
 * applies to loyal_records(). No change to explicit raw read operations. */
int loyal_storage_enable_row_cache(struct loyal_storage *pages);
const struct loyal_io_stats *loyal_storage_stats(const struct loyal_storage *s);

#endif
