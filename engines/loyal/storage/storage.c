/* SPDX-License-Identifier: GPL-3.0-only */
#define _GNU_SOURCE
#define _FILE_OFFSET_BITS 64
#include "storage.h"
#include "bank.h"
#include "hash.h"
#include "native_aio.h"
#include "readers.h"
#include "row_cache.h"

#include <errno.h>
#include <fcntl.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>
#ifdef LOYAL_HAVE_LIBURING
#include <liburing.h>
#endif

/* Pinned against 0fd0bfd5 via engram.py, pages.py and the preparation receipt. */
static const char page_root[] = "fc6ae2eaaad720a062466106d746c60c4ddd0bc55825cd328f8a932cc9919cf0";
#define ALIGNMENT 4096u
#define QUARTER (LOYAL_SLOT_BYTES / 4u)
_Static_assert(QUARTER * 4 == LOYAL_SLOT_BYTES, "incomplete expert");
static const char quarter_root[] =
    "4d486cfb3737e17a1f93b478fb6f1a1c1b2129604eb7d78d05e517d7321f2733";
#define EXPERT_COUNT (40u * 256u)
_Static_assert(((uint64_t)EXPERT_COUNT * LOYAL_SLOT_BYTES) % ALIGNMENT == 0,
               "last aligned expert read must end within the file");

struct loyal_storage {
    struct loyal_native_aio aio;
    enum loyal_io_backend backend;
    int fused, split;
    unsigned char (*quarters)[32];
    struct { uint64_t read, verify; } service[8];
    struct loyal_bank *bank;
    unsigned char (*pages)[32];
    struct loyal_row_cache *rows;
    int fd, direct, failed;
    uint32_t limit;
    size_t record, stride;
    unsigned depth;
    struct loyal_readers *workers;
    unsigned char *scratch, *output;
    int (*stop)(void *);
    void *ctx;
    struct loyal_io_stats stats;
#ifdef LOYAL_HAVE_LIBURING
    struct io_uring ring;
    int ring_ready;
#endif
};

static int check(struct loyal_storage *s) {
    if (s->stop && s->stop(s->ctx)) {
        errno = ECANCELED;
        return -1;
    }
    return 0;
}

static uint64_t now_ns(void) {
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC, &t))
        return 0;
    return (uint64_t)t.tv_sec * 1000000000 + t.tv_nsec;
}

static int open_exact(int dir, const char *name, off_t length, int direct) {
    int flags = O_RDONLY | O_CLOEXEC | O_NOFOLLOW | O_NONBLOCK;
#ifdef O_DIRECT
    if (direct)
        flags |= O_DIRECT;
#else
    if (direct) {
        errno = ENOTSUP;
        return -1;
    }
#endif
    int fd = openat(dir, name, flags);
    if (fd < 0)
        return -1;
    struct stat st;
    if (fstat(fd, &st) || !S_ISREG(st.st_mode) || st.st_size != length) {
        close(fd);
        errno = EINVAL;
        return -1;
    }
    return fd;
}

static int load_pages(struct loyal_storage *s, int dir) {
    const size_t total = LOYAL_PAGE_COUNT * sizeof(*s->pages);
    s->pages = malloc(total);
    if (!s->pages)
        return -1;
    int fd = open_exact(dir, "pages.sha256", total, 0);
    if (fd < 0)
        return -1;
    bnr_sha256 hash;
    bnr_sha256_init(&hash);
    for (size_t i = 0; i < total;) {
        size_t bytes = total - i;
        if (bytes > 1u << 20)
            bytes = 1u << 20;
        unsigned char *p = (unsigned char *)s->pages + i;
        if (check(s) || pread(fd, p, bytes, i) != (ssize_t)bytes) {
            close(fd);
            return -1;
        }
        bnr_sha256_update(&hash, p, bytes);
        i += bytes;
    }
    close(fd);
    unsigned char digest[32];
    char hex[65];
    bnr_sha256_final(&hash, digest);
    bnr_sha256_hex(digest, hex);
    if (strcmp(hex, page_root)) {
        errno = EBADMSG;
        return -1;
    }
    return 0;
}

struct span {
    uint64_t offset;
    size_t skip, bytes;
};

/* Round outward only for direct I/O. The original slot stride, payload and
 * digest remain unchanged. No co-resident bytes outside the record escape. */
static struct span range(const struct loyal_storage *s, uint32_t id) {
    uint64_t start = (uint64_t)id * s->record;
    size_t skip = s->direct ? start % ALIGNMENT : 0;
    size_t bytes = s->record;
    if (s->direct)
        bytes = ((bytes + skip + ALIGNMENT - 1) / ALIGNMENT) * ALIGNMENT;
    return (struct span){start - skip, skip, bytes};
}

/* The pool drains every callback before the owner can change output or
 * reuse scratch. Each request owns a disjoint range of unpublished CPU
 * memory. Fused POSIX reads need neither alignment padding nor a copy.
 * The owner clears the entire request on failure, even previous groups. */
static int work(void *ctx, uint32_t id, void *dst) {
    struct loyal_storage *s = ctx;
    if (s->split) {
        size_t lane = ((unsigned char *)dst - s->output) / QUARTER;
        if (!s->quarters || id >= EXPERT_COUNT * 4 || lane >= 8)
            return -1;
        /* dst belongs to the unpublished CPU staging area. A bad piece
         * invalidates the entire group before any cache entry can change. */
        uint64_t begin = now_ns();
        if (pread(s->fd, dst, QUARTER, (off_t)id * QUARTER) != QUARTER)
            return -1;
        uint64_t read_end = now_ns();
        bnr_sha256 hash;
        unsigned char digest[32];
        bnr_sha256_init(&hash);
        bnr_sha256_update(&hash, dst, QUARTER);
        bnr_sha256_final(&hash, digest);
        uint64_t end = now_ns();
        if (memcmp(s->quarters[id], digest, sizeof(digest)) ||
            !begin || read_end < begin || end < read_end)
            return -1;
        s->service[lane].read = read_end - begin;
        s->service[lane].verify = end - read_end;
        return 0;
    }
    struct span span = range(s, id);
    if (!s->output)
        return pread(s->fd, dst, span.bytes, (off_t)span.offset) == (ssize_t)span.bytes ? 0 : -1;
    size_t i = ((unsigned char *)dst - s->output) / s->record;
    unsigned char *src = s->fused ? dst : s->scratch + i * s->stride + span.skip;
    uint64_t begin = s->fused && s->bank ? now_ns() : 0;
    if (s->fused && pread(s->fd, src, s->record, (off_t)span.offset) != (ssize_t)s->record)
        return -1;
    if (s->bank) {
        uint64_t read_end = s->fused ? now_ns() : 0;
        if (loyal_bank_verify(s->bank, id, src))
            return -1;
        if (s->fused) {
            uint64_t end = now_ns();
            if (!begin || read_end < begin || end < read_end)
                return -1;
            s->service[i].read = read_end - begin;
            s->service[i].verify = end - read_end;
        }
    } else {
        bnr_sha256 hash;
        unsigned char digest[32];
        bnr_sha256_init(&hash);
        bnr_sha256_update(&hash, src, s->record);
        bnr_sha256_final(&hash, digest);
        if (memcmp(s->pages[id], digest, sizeof(digest)))
            return -1;
    }
    if (!s->fused)
        memcpy(dst, src, s->record);
    return 0;
}

#ifdef LOYAL_HAVE_LIBURING
static int init_ring(struct loyal_storage *s) {
    int rc = io_uring_queue_init(s->depth, &s->ring, 0);
    if (rc < 0) {
        errno = -rc;
        return -1;
    }
    s->ring_ready = 1;
    struct io_uring_probe *probe = io_uring_get_probe_ring(&s->ring);
    int supported = probe && io_uring_opcode_supported(probe, IORING_OP_READ);
    if (probe)
        io_uring_free_probe(probe);
    if (!supported) {
        errno = ENOTSUP;
        return -1;
    }
    return 0;
}

/* Use only owned scratch for kernel I/O. No flags that allow a submission
 * thread, retries into an occupied buffer, or unobserved completions. */
static int ring_fetch(struct loyal_storage *s, const uint32_t *ids, unsigned n) {
    for (unsigned i = 0; i < n; ++i) {
        struct io_uring_sqe *sqe = io_uring_get_sqe(&s->ring);
        if (!sqe)
            return -1;
        struct span r = range(s, ids[i]);
        io_uring_prep_read(sqe, s->fd, s->scratch + i * s->stride, (unsigned)r.bytes, r.offset);
        io_uring_sqe_set_data64(sqe, i);
    }
    int submitted = io_uring_submit(&s->ring);
    if (submitted < 0 || submitted > (int)n)
        return -1;
    unsigned seen = 0;
    for (int j = 0; j < submitted; ++j) {
        struct io_uring_cqe *cqe;
        int rc;
        do {
            rc = io_uring_wait_cqe(&s->ring, &cqe);
        } while (rc == -EINTR);
        if (rc < 0)
            return -1;
        uint64_t i = io_uring_cqe_get_data64(cqe);
        if (i < n && cqe->res == (int)range(s, ids[i]).bytes)
            seen |= 1u << i;
        io_uring_cqe_seen(&s->ring, cqe);
    }
    return seen == (1u << n) - 1 ? 0 : -1;
}
#else
static int init_ring(struct loyal_storage *s) {
    (void)s;
    errno = ENOTSUP;
    return -1;
}
#endif

int loyal_storage_close_checked(struct loyal_storage *s) {
    if (!s)
        return 0;
    loyal_readers_destroy(s->workers);
    s->workers = NULL;
    if (loyal_aio_destroy(&s->aio))
        return -1;
#ifdef LOYAL_HAVE_LIBURING
    if (s->ring_ready)
        io_uring_queue_exit(&s->ring);
#endif
    if (s->fd >= 0)
        close(s->fd);
    loyal_bank_close(s->bank);
    free(s->quarters);
    free(s->pages);
    free(s->rows);
    free(s->scratch);
    free(s);
    return 0;
}

void loyal_storage_close(struct loyal_storage *s) {
    (void)loyal_storage_close_checked(s);
}

struct loyal_storage *loyal_storage_open_checked(const char *directory, int pages,
                                                 enum loyal_io_backend backend,
                                                 enum loyal_io_mode mode, unsigned depth,
                                                 int (*stop)(void *), void *ctx) {
    int aio = backend == LOYAL_IO_AIO || backend == LOYAL_IO_AIO_OVERLAP;
    if (!directory || (pages != 0 && pages != 1) ||
        (backend != LOYAL_IO_POSIX && backend != LOYAL_IO_URING && !aio) ||
        (aio && mode != LOYAL_IO_DIRECT) ||
        (mode != LOYAL_IO_NORMAL && mode != LOYAL_IO_RANDOM && mode != LOYAL_IO_DIRECT) ||
        (depth != 1 && depth != 2 && depth != 4)) {
        errno = EINVAL;
        return NULL;
    }
    int dir = -1;
    struct loyal_storage *s = calloc(1, sizeof(*s));
    if (!s)
        return NULL;
    s->fd = -1;
    s->depth = depth;
    s->stop = stop;
    s->ctx = ctx;
    s->direct = mode == LOYAL_IO_DIRECT;
    s->limit = pages ? LOYAL_PAGE_COUNT : EXPERT_COUNT;
    s->record = pages ? LOYAL_PAGE_BYTES : LOYAL_SLOT_BYTES;
    s->stride = s->record;
    if (s->direct && s->record % ALIGNMENT)
        s->stride = ((s->record + 2 * ALIGNMENT - 2) / ALIGNMENT) * ALIGNMENT;
    if (check(s) || (backend == LOYAL_IO_URING && init_ring(s)))
        goto fail;
    dir = open(directory, O_RDONLY | O_DIRECTORY | O_CLOEXEC | O_NOFOLLOW);
    if (dir < 0)
        goto fail;
    s->fd = open_exact(dir, pages ? "engram.bin" : "experts.bin", (off_t)s->limit * s->record,
                       s->direct);
    if (s->fd < 0)
        goto fail;
#ifdef STATX_DIOALIGN
    if (s->direct) {
        struct statx info = {0};
        if (!statx(s->fd, "", AT_EMPTY_PATH, STATX_DIOALIGN, &info) &&
            (info.stx_mask & STATX_DIOALIGN)) {
            s->stats.reported_memory_alignment = info.stx_dio_mem_align;
            s->stats.reported_offset_alignment = info.stx_dio_offset_align;
            if (!info.stx_dio_mem_align || !info.stx_dio_offset_align ||
                ALIGNMENT % info.stx_dio_mem_align || ALIGNMENT % info.stx_dio_offset_align) {
                errno = ENOTSUP;
                goto fail;
            }
        }
    }
#endif
    if (mode == LOYAL_IO_RANDOM) {
        int rc = posix_fadvise(s->fd, 0, 0, POSIX_FADV_RANDOM);
        if (rc) {
            errno = rc;
            goto fail;
        }
    }
    if (pages) {
        if (load_pages(s, dir))
            goto fail;
    } else {
        s->bank = loyal_bank_open(directory);
        if (!s->bank) {
            errno = EBADMSG;
            goto fail;
        }
    }
    s->backend = backend;
    if (aio && loyal_aio_setup(&s->aio, depth))
        goto fail;
    s->workers = loyal_readers_create(depth, work, s);
    if (!s->workers) {
        errno = EAGAIN;
        goto fail;
    }
    void *scratch = NULL;
    int rc = posix_memalign(&scratch, ALIGNMENT, depth * s->stride);
    s->scratch = scratch;
    if (rc) {
        errno = rc;
        goto fail;
    }
    if (check(s))
        goto fail;
    close(dir);
    return s;
fail: {
    int error = errno;
    if (dir >= 0)
        close(dir);
    loyal_storage_close(s);
    errno = error;
    return NULL;
}
}

struct loyal_storage *loyal_storage_open(const char *directory, enum loyal_io_backend backend,
                                         enum loyal_io_mode mode, unsigned depth) {
    return loyal_storage_open_checked(directory, 0, backend, mode, depth, NULL, NULL);
}

struct loyal_storage *loyal_storage_open_pages(const char *directory, enum loyal_io_backend backend,
                                               enum loyal_io_mode mode, unsigned depth) {
    return loyal_storage_open_checked(directory, 1, backend, mode, depth, NULL, NULL);
}

int loyal_storage_enable_fused(struct loyal_storage *s) {
    if (!s || s->failed) {
        errno = EINVAL;
        return -1;
    }
    if (s->backend != LOYAL_IO_POSIX || s->direct) {
        errno = ENOTSUP;
        return -1;
    }
    if (s->stats.reads) {
        errno = EBUSY;
        return -1;
    }
    if (check(s)) {
        s->failed = 1;
        return -1;
    }
    /* No jobs outstanding. All subsequent reads use the caller's staging. */
    free(s->scratch);
    s->scratch = NULL;
    s->fused = 1;
    return 0;
}

int loyal_storage_enable_quarters(struct loyal_storage *s, const char *path) {
    if (!s || s->failed || !s->bank || !s->fused || s->depth != 4 ||
        s->stats.reads || s->quarters || !path || check(s))
        return -1;
    const size_t bytes = EXPERT_COUNT * 4 * sizeof(*s->quarters);
    int fd = open_exact(AT_FDCWD, path, bytes, 0);
    if (fd < 0)
        return -1;
    unsigned char (*table)[32] = malloc(bytes);
    int ok = table && pread(fd, table, bytes, 0) == (ssize_t)bytes;
    if (close(fd) || !ok) {
        free(table);
        return -1;
    }
    bnr_sha256 hash;
    unsigned char digest[32];
    char hex[65];
    bnr_sha256_init(&hash);
    bnr_sha256_update(&hash, table, bytes);
    bnr_sha256_final(&hash, digest);
    bnr_sha256_hex(digest, hex);
    if (strcmp(hex, quarter_root) || check(s)) {
        free(table);
        return -1;
    }
    s->quarters = table;
    return 0;
}

struct verification {
    struct loyal_storage *s;
    const uint32_t *ids;
    unsigned char *dst;
    uint64_t ns;
};

/* The owner takes a group of completions at a time. Consecutive slots in the
 * completion mask can be verified by the pool together. Holes are untouched.
 * The caller sees the batch only after all completions and all hashes pass. */
static int verify_completed(void *ctx, unsigned mask) {
    struct verification *v = ctx;
    struct loyal_storage *s = v->s;
    if (check(s))
        return -1;
    uint64_t start = now_ns();
    s->output = v->dst;
    int rc = 0;
    for (unsigned i = 0; i < LOYAL_AIO_MAX;) {
        if (!(mask & (1u << i))) {
            ++i;
            continue;
        }
        unsigned first = i++;
        while (i < LOYAL_AIO_MAX && (mask & (1u << i)))
            ++i;
        rc = loyal_read_many_strided(s->workers, v->ids + first, i - first,
                                     v->dst + first * s->record, s->record, s->limit);
        if (rc)
            break;
    }
    s->output = NULL;
    uint64_t end = now_ns();
    if (rc || !start || end < start) {
        errno = EIO;
        return -1;
    }
    v->ns += end - start;
    return 0;
}

static int fetch(struct loyal_storage *s, const uint32_t *ids, unsigned n, struct verification *v) {
#ifdef LOYAL_HAVE_LIBURING
    if (s->ring_ready)
        return ring_fetch(s, ids, n);
#endif
    if (s->aio.context) {
        struct loyal_aio_read reads[LOYAL_AIO_MAX];
        if (!n || n > LOYAL_AIO_MAX)
            return -1;
        for (unsigned i = 0; i < n; ++i) {
            struct span r = range(s, ids[i]);
            reads[i] = (struct loyal_aio_read){s->scratch + i * s->stride, r.offset, r.bytes};
        }
        return loyal_aio_fetch(&s->aio, s->fd, reads, n, s->stop, s->ctx,
                               s->backend == LOYAL_IO_AIO_OVERLAP ? verify_completed : NULL, v);
    }
    if (s->fused) {
        s->output = v->dst;
        uint32_t pieces[8];
        unsigned jobs = n;
        if (s->quarters && n <= 2) {
            s->split = 1;
            jobs = 4 * n;
            for (unsigned j = 0; j < jobs; ++j)
                pieces[j] = ids[j / 4] * 4 + j % 4;
        }
        int rc = loyal_read_many_strided(s->workers, s->split ? pieces : ids, jobs, v->dst,
                                          s->split ? QUARTER : s->record,
                                          s->split ? 4 * s->limit : s->limit);
        s->split = 0;
        s->output = NULL;
        if (rc)
            errno = EIO;
        return rc;
    }
    return loyal_read_many_strided(s->workers, ids, n, s->scratch, s->stride, s->limit);
}

int loyal_storage_read_many(void *ctx, const uint32_t *ids, size_t n, void *dst) {
    struct loyal_storage *s = ctx;
    if (!s || s->failed || !ids || !dst || !n || n > 8)
        return -1;
    for (size_t i = 0; i < n; ++i) {
        if (ids[i] >= s->limit)
            return -1;
        for (size_t j = 0; j < i; ++j)
            if (ids[i] == ids[j])
                return -1;
    }
    for (size_t i = 0; i < n; i += s->depth) {
        unsigned count = n - i > s->depth ? s->depth : (unsigned)(n - i);
        if (check(s))
            goto fail;
        uint64_t start = now_ns();
        struct verification v = {s, ids + i, (unsigned char *)dst + i * s->record, 0};
        if (!start || fetch(s, ids + i, count, &v))
            goto fail;
        uint64_t read_end = now_ns();
        if (read_end < start || v.ns > read_end - start)
            goto fail;
        uint64_t fetch_ns = read_end - start - v.ns;
        if (!s->fused && s->backend != LOYAL_IO_AIO_OVERLAP &&
            verify_completed(&v, (1u << count) - 1))
            goto fail;
        if (check(s))
            goto fail;
        if (s->fused)
            s->stats.fused_ns += fetch_ns;
        else {
            s->stats.fetch_ns += fetch_ns;
            s->stats.verify_copy_ns += v.ns;
        }
        s->stats.reads += count;
        s->stats.logical_bytes += count * s->record;
        s->stats.batches++;
        if (s->fused && s->bank) {
            s->stats.singles += count == 1;
            s->stats.doubles += count == 2;
            unsigned jobs = count;
            if (s->quarters && count <= 2) {
                jobs = count * 4;
                s->stats.quarter_jobs += jobs;
            }
            for (unsigned j = 0; j < jobs; ++j) {
                s->stats.read_worker_ns += s->service[j].read;
                s->stats.verify_worker_ns += s->service[j].verify;
            }
        }
        for (size_t j = 0; j < count; ++j)
            s->stats.submitted_bytes += range(s, ids[i + j]).bytes;
    }
    return 0;
fail:
    s->failed = 1;
    memset(dst, 0, n * s->record);
    return -1;
}

int loyal_storage_read(void *ctx, uint32_t id, void *dst) {
    return loyal_storage_read_many(ctx, &id, 1, dst);
}

const struct loyal_io_stats *loyal_storage_stats(const struct loyal_storage *s) {
    return s ? &s->stats : NULL;
}

int loyal_storage_data_fd(const struct loyal_storage *s) {
    return s ? s->fd : -1;
}

int loyal_storage_is_pages(const struct loyal_storage *s) {
    return s && s->pages != NULL;
}

int loyal_storage_rows(struct loyal_storage *s, struct loyal_row_cache **cache) {
    if (!loyal_storage_is_pages(s) || s->failed)
        return -1;
    if (check(s)) {
        s->failed = 1;
        return -1;
    }
    *cache = s->rows;
    return 0;
}

int loyal_storage_enable_row_cache(struct loyal_storage *s) {
    struct loyal_row_cache *cache;
    if (loyal_storage_rows(s, &cache))
        return -1;
    if (!cache)
        s->rows = calloc(1, sizeof(*s->rows));
    return s->rows ? 0 : -1;
}
