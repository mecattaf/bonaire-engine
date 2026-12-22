/* SPDX-License-Identifier: GPL-3.0-only */
#define _POSIX_C_SOURCE 200809L
#include "upload.h"
#include "readers.h"
#include <stdatomic.h>
#include "upload_pins.h"
#include "hash.h"
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

#define MIB (UINT64_C(1) << 20)

static const struct {
    enum loyal_buffer id;
    const char *name;
    uint32_t bytes;
} files[] = {
    {LG_SHARED, "source/shared.safetensors", 1806824480u},
    {LG_SMALL, "source/small.safetensors", 58710536u},
    {LG_HEAD, "emb/head.bin", 516505600u}
};

static int fail(bnr_error *e, int status, const char *name, const char *reason) {
    if (e) {
        *e = (bnr_error){.status = status};
        snprintf(e->message, sizeof(e->message), "Pup upload %s: %s", name, reason);
    }
    return status;
}

/* Validate all mappings before writing. The GPU span child list need not
 * follow file order. The arena resource array does, checked by GPU VA. */
static int layout(struct loyal_arena *a, size_t i, bnr_error *e) {
    unsigned id = files[i].id, k = id - 1;
    const bne_buffer *b = &a->buffers[k];
    size_t start = a->first[k], count = a->parts[k];
    uint64_t base = 0, pos = 0, padded = (b->bytes + 4095) & ~UINT64_C(4095);
    const char *name = files[i].name;
    if (b->id != id || b->offset || b->bytes != files[i].bytes ||
        b->bytes != loyal_graph_bytes(id, 0) ||
        !count || start >= a->count || count > a->count - start ||
        (!!b->bo == !!b->span))
        return fail(e, BNR_GATE_FAILED, name, "invalid binding");
    if (b->span) {
        int rc = bnr_va_span_address(b->span, 0, padded, &base, e);
        if (!rc)
            rc = bnr_va_span_resources(b->span, 0, padded, a->resources + start, count, e);
        if (rc)
            return rc;
    } else {
        if (count != 1 || b->bo != a->resources[start])
            return fail(e, BNR_GATE_FAILED, name, "wrong backing object");
        base = b->bo->gpu_va;
    }
    for (size_t j = 0; j < count; ++j) {
        bnr_bo *bo = a->resources[start + j];
        bool local = id == LG_SHARED && pos < 896 * MIB;
        if (!bo || bo->usage != BNR_WEIGHTS || bo->gpu_va != base + pos ||
            bo->domain != (local ? BNR_VRAM : BNR_GTT_USWC) ||
            !bo->size || bo->size % 4096 || bo->size > 256 * MIB ||
            bo->size > padded - pos || (local && pos + bo->size > 896 * MIB))
            return fail(e, BNR_GATE_FAILED, name, "unexpected placement or extent");
        int rc = bnr_bo_cpu_write_begin(bo, e);
        if (rc)
            return rc;
        pos += bo->size;
    }
    return pos == padded ? 0 : fail(e, BNR_GATE_FAILED, name, "short backing");
}

static void finish(bnr_sha256 *h, char out[65]) {
    uint8_t digest[32];
    bnr_sha256_final(h, digest);
    bnr_sha256_hex(digest, out);
}

/* Keep one owner per physical BO. The existing reader pool reserves each
 * destination exactly once and joins all workers before GPU visibility.
 * Authenticated receipts include the final zero-padded page. */
struct job {
    int fd;
    struct loyal_arena *a;
    unsigned file;
    size_t pin;
    uint8_t *small;
    int (*stop)(void *);
    void *ctx;
    atomic_int failed;
};

static int abort_job(struct job *job, int status) {
    int expected = 0;
    atomic_compare_exchange_strong(&job->failed, &expected, status);
    return status;
}

static int read_piece(void *arg, uint32_t j, void *out) {
    struct job *job = arg;
    size_t pin = job->pin + j;
    unsigned id = files[job->file].id;
    bnr_bo *bo = job->a->resources[job->a->first[id - 1] + j];
    bne_piece_receipt *p = out;
    uint64_t pos = upload_pins[pin].offset, bytes = files[job->file].bytes;
    *p = (bne_piece_receipt){.file_offset = pos, .bytes = bo->size,
                             .mixed_sum = upload_pins[pin].mixed_sum,
                             .mixed_xor = upload_pins[pin].mixed_xor};
    uint8_t *scratch = malloc(MIB);
    if (!scratch)
        return abort_job(job, BNR_INFRA);
    bnr_sha256 piece;
    bnr_sha256_init(&piece);
    int rc = 0;
    for (size_t off = 0; off < bo->size;) {
        if ((rc = atomic_load(&job->failed))) break;
        size_t n = bo->size - off;
        if (n > MIB) n = MIB;
        size_t data = n < bytes - pos ? n : bytes - pos;
        if (job->stop(job->ctx)) {
            rc = abort_job(job, BNR_GOVERNOR_STOP);
            break;
        }
        if (pread(job->fd, scratch, data, (off_t)pos) != (ssize_t)data) {
            rc = abort_job(job, BNR_INFRA);
            break;
        }
        if ((rc = atomic_load(&job->failed))) break;
        if (job->stop(job->ctx)) {
            rc = abort_job(job, BNR_GOVERNOR_STOP);
            break;
        }
        if (id == LG_SMALL)
            memcpy(job->small + pos, scratch, data);
        memset(scratch + data, 0, n - data);
        bnr_sha256_update(&piece, scratch, n);
        memcpy((uint8_t *)bo->cpu + off, scratch, n);
        off += n;
        pos += data;
    }
    bnr_cpu_write_complete();
    free(scratch);
    if (rc) return rc;
    finish(&piece, p->sha256);
    if (strcmp(p->sha256, upload_pins[pin].sha))
        return abort_job(job, BNR_GATE_FAILED);
    return 0;
}

static int read_file(struct loyal_arena *a, size_t i, int fd, uint8_t *small,
                     int (*stop)(void *), void *ctx, bne_piece_receipt *pieces,
                     size_t *next, bnr_error *e) {
    unsigned id = files[i].id, k = id - 1;
    const char *name = files[i].name;
    struct stat st;
    if (fstat(fd, &st) || !S_ISREG(st.st_mode) || st.st_size != (off_t)files[i].bytes)
        return fail(e, BNR_GATE_FAILED, name, "expected exact regular file");
    struct job job = {.fd = fd, .a = a, .file = (unsigned)i, .pin = *next,
                      .small = small, .stop = stop, .ctx = ctx};
    atomic_init(&job.failed, 0);
    uint32_t ids[8];
    size_t parts = a->parts[k], pos = 0;
    if (parts > 8)
        return fail(e, BNR_GATE_FAILED, name, "unexpected part count");
    for (size_t j = 0; j < parts; ++j) {
        size_t pin = (*next)++;
        bnr_bo *bo = a->resources[a->first[k] + j];
        if (pin >= sizeof(upload_pins) / sizeof(upload_pins[0]) ||
            upload_pins[pin].id != id || upload_pins[pin].offset != pos ||
            upload_pins[pin].bytes != bo->size)
            return fail(e, BNR_GATE_FAILED, name, "unexpected physical weight layout");
        ids[j] = (uint32_t)j;
        pos += bo->size;
    }
    struct loyal_readers *pool = loyal_readers_create(parts >= 4 ? 4 : parts >= 2 ? 2 : 1,
                                                       read_piece, &job);
    if (!pool)
        return fail(e, BNR_INFRA, name, "reader creation failed");
    int rc = loyal_read_many_strided(pool, ids, parts, pieces + a->first[k],
                                     sizeof(*pieces), (uint32_t)parts);
    loyal_readers_destroy(pool);
    int status = atomic_load(&job.failed);
    if (status)
        return fail(e, status, name, status == BNR_GOVERNOR_STOP ? "cancelled" :
                    status == BNR_GATE_FAILED ? "padded weight digest mismatch" : "read failed");
    return rc ? fail(e, BNR_INFRA, name, "reader batch failed") : 0;
}

int loyal_upload(struct loyal_arena *a, const char *prepared, int (*stop)(void *),
                 void *ctx, uint8_t **small, bne_visibility *visibility, bnr_error *e) {
    if (small)
        *small = NULL;
    if (!a || !prepared || !*prepared || !stop || !small || !visibility || a->count > LG_BO_MAX ||
        a->executor.active || a->executor.poisoned || a->executor.fence.private_data ||
        a->executor.resources != a->resources || a->executor.resource_count != a->count ||
        a->executor.table.buffers != a->buffers || a->executor.table.count != LG_LAST)
        return fail(e, BNR_GATE_FAILED, "arena", "incomplete or busy");
    const size_t count = sizeof(files) / sizeof(files[0]);
    for (size_t i = 0; i < count; ++i) {
        int rc = layout(a, i, e);
        if (rc)
            return rc;
    }
    size_t next = 0;
    bne_piece_receipt pieces[LG_BO_MAX] = {0};
    uint8_t *copy = malloc(loyal_graph_bytes(LG_SMALL, 0));
    int rc = 0;
    if (!copy)
        rc = fail(e, BNR_INFRA, "staging", "allocation failed");
    for (size_t i = 0; !rc && i < count; ++i) {
        const char *name = files[i].name;
        char path[4096];
        int n = snprintf(path, sizeof(path), "%s/%s", prepared, name);
        if (stop(ctx)) {
            rc = fail(e, BNR_GOVERNOR_STOP, name, "cancelled");
            break;
        }
        int fd = n > 0 && (size_t)n < sizeof(path)
                     ? open(path, O_RDONLY | O_CLOEXEC | O_NOFOLLOW | O_NONBLOCK) : -1;
        if (fd < 0) {
            rc = fail(e, BNR_INFRA, name, "open failed");
            break;
        }
        rc = read_file(a, i, fd, copy, stop, ctx, pieces, &next, e);
        if (close(fd) && !rc)
            rc = fail(e, BNR_INFRA, name, "close failed");
    }
    if (!rc && next != sizeof(upload_pins) / sizeof(upload_pins[0]))
        rc = fail(e, BNR_GATE_FAILED, "manifest", "unconsumed weight digest");
    for (size_t i = 0; !rc && i < count; ++i) {
        unsigned k = files[i].id - 1;
        for (size_t j = 0; !rc && j < a->parts[k]; ++j) {
            size_t index = a->first[k] + j;
            if (stop(ctx))
                rc = fail(e, BNR_GOVERNOR_STOP, files[i].name, "cancelled");
            else
                rc = bne_visibility_verify(visibility, a->resources[index], &pieces[index], e);
        }
    }
    if (!rc && stop(ctx))
        rc = fail(e, BNR_GOVERNOR_STOP, "completion", "cancelled");
    if (rc)
        free(copy);
    else
        *small = copy;
    return rc;
}
