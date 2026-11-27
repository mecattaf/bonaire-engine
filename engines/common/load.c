/* SPDX-License-Identifier: GPL-3.0-only */
#define _POSIX_C_SOURCE 200809L
#include "load.h"
#include "hash.h"
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>
#define LOAD_CHUNK (64u << 20)
typedef struct {
    bnr_sha256 sha;
    uint64_t written;
    unsigned pending_bytes;
    uint32_t pending;
} piece_state;
static int failure(bnr_error *e, int status, const char *msg) {
    if (e) {
        memset(e, 0, sizeof(*e));
        e->status = status;
        snprintf(e->message, sizeof(e->message), "%s", msg);
    }
    return status;
}
static bool hash_valid(const char *s) {
    if (!s || strlen(s) != 64)
        return false;
    for (unsigned i = 0; i < 64; ++i)
        if (!((s[i] >= '0' && s[i] <= '9') || (s[i] >= 'a' && s[i] <= 'f')))
            return false;
    return true;
}
uint32_t bne_checksum_mix(uint32_t value, uint32_t index) {
    value ^= index * 0x85ebca6bu;
    value ^= value >> 16;
    value *= 0x7feb352du;
    value ^= value >> 15;
    value *= 0x846ca68bu;
    value ^= value >> 16;
    return value;
}
uint32_t bne_checksum_rotate(uint32_t value, uint32_t index) {
    unsigned shift = index & 31;
    return (value << shift) | (value >> ((32 - shift) & 31));
}
static void checksum_bytes(piece_state *state, bne_piece_receipt *r, const unsigned char *p,
                           size_t n) {
    size_t i = 0;
    while (i < n && state->pending_bytes) {
        state->pending |= (uint32_t)p[i] << (8 * state->pending_bytes);
        state->pending_bytes++;
        state->written++;
        ++i;
        if (state->pending_bytes == 4) {
            uint32_t index = (uint32_t)(state->written / 4 - 1),
                     mixed = bne_checksum_mix(state->pending, index);
            r->mixed_sum += mixed;
            r->mixed_xor ^= bne_checksum_rotate(mixed, index);
            state->pending = 0;
            state->pending_bytes = 0;
        }
    }
    for (; n - i >= 4; i += 4) {
        uint32_t value = (uint32_t)p[i] | (uint32_t)p[i + 1] << 8 | (uint32_t)p[i + 2] << 16 |
                         (uint32_t)p[i + 3] << 24;
        uint32_t index = (uint32_t)(state->written / 4), mixed = bne_checksum_mix(value, index);
        r->mixed_sum += mixed;
        r->mixed_xor ^= bne_checksum_rotate(mixed, index);
        state->written += 4;
    }
    for (; i < n; ++i) {
        state->pending |= (uint32_t)p[i] << (8 * state->pending_bytes);
        state->pending_bytes++;
        state->written++;
    }
}
int bne_load_fd(int fd, uint64_t expected_bytes, const char *expected_sha256,
                const bne_load_piece *pieces, size_t count, bne_piece_receipt *per_piece,
                bne_load_receipt *receipt, bne_verify_loaded_fn verify, void *userdata,
                bnr_error *e) {
    if (fd < 0 || !expected_bytes || !hash_valid(expected_sha256) || !pieces || !count ||
        count > 4096 || !per_piece || !receipt)
        return failure(e, 20, "invalid pinned load inputs");
    memset(receipt, 0, sizeof(*receipt));
    memset(per_piece, 0, count * sizeof(*per_piece));
    struct stat before, after;
    if (fstat(fd, &before) || !S_ISREG(before.st_mode) ||
        (uint64_t)before.st_size != expected_bytes)
        return failure(e, 10, "weights file size/type differs from pinned artifact");
    for (size_t i = 0; i < count; ++i) {
        bnr_bo *b = pieces[i].destination;
        if (!b || !b->cpu || !b->size || (b->size & 3) || b->size > (UINT64_C(256) << 20) ||
            pieces[i].file_offset > expected_bytes ||
            b->size > expected_bytes - pieces[i].file_offset)
            return failure(e, 10, "load piece exceeds source/destination extent");
        int rc = bnr_bo_cpu_write_begin(b, e);
        if (rc)
            return rc;
        for (size_t j = 0; j < i; ++j)
            if (pieces[j].destination == b ||
                (pieces[i].file_offset < pieces[j].file_offset + pieces[j].destination->size &&
                 pieces[j].file_offset < pieces[i].file_offset + b->size))
                return failure(e, 10, "load destinations or source extents overlap");
        per_piece[i].file_offset = pieces[i].file_offset;
        per_piece[i].bytes = b->size;
    }
    if (lseek(fd, 0, SEEK_SET) < 0)
        return failure(e, 20, "cannot rewind weights file");
    size_t staging_size = expected_bytes < LOAD_CHUNK ? (size_t)expected_bytes : LOAD_CHUNK;
    unsigned char *staging = malloc(staging_size);
    piece_state *states = calloc(count, sizeof(*states));
    if (!staging || !states) {
        free(staging);
        free(states);
        return failure(e, 20, "cannot allocate bounded load staging");
    }
    for (size_t i = 0; i < count; ++i)
        bnr_sha256_init(&states[i].sha);
    bnr_sha256 whole;
    bnr_sha256_init(&whole);
    uint64_t offset = 0;
    int rc = 0;
    receipt->staging_bytes = staging_size;
    while (offset < expected_bytes) {
        size_t wanted = expected_bytes - offset < staging_size ? (size_t)(expected_bytes - offset)
                                                               : staging_size;
        ssize_t n = read(fd, staging, wanted);
        if (n < 0 && errno == EINTR)
            continue;
        if (n <= 0) {
            rc = failure(e, 20, "weights stream ended or failed before pinned extent");
            break;
        }
        bnr_sha256_update(&whole, staging, (size_t)n);
        uint64_t end = offset + (uint64_t)n;
        for (size_t i = 0; i < count; ++i) {
            uint64_t a = pieces[i].file_offset, b = a + pieces[i].destination->size;
            uint64_t start = offset > a ? offset : a, stop = end < b ? end : b;
            if (start >= stop)
                continue;
            size_t bytes = (size_t)(stop - start);
            const unsigned char *src = staging + (size_t)(start - offset);
            memcpy((unsigned char *)pieces[i].destination->cpu + (size_t)(start - a), src, bytes);
            bnr_sha256_update(&states[i].sha, src, bytes);
            checksum_bytes(&states[i], &per_piece[i], src, bytes);
        }
        int advice = posix_fadvise(fd, (off_t)offset, (off_t)n, POSIX_FADV_DONTNEED);
        if (advice) {
            rc = failure(e, 20, "weights page-cache release hint failed");
            if (e)
                e->system_errno = advice;
            break;
        }
        offset = end;
    }
    if (!rc && (fstat(fd, &after) || before.st_size != after.st_size ||
                before.st_mtim.tv_sec != after.st_mtim.tv_sec ||
                before.st_mtim.tv_nsec != after.st_mtim.tv_nsec))
        rc = failure(e, 10, "weights file changed while loading");
    unsigned char digest[32];
    if (!rc) {
        bnr_sha256_final(&whole, digest);
        bnr_sha256_hex(digest, receipt->file_sha256);
        receipt->file_bytes = offset;
        if (strcmp(receipt->file_sha256, expected_sha256))
            rc = failure(e, 10, "weights file SHA256 mismatch; GPU verification not attempted");
        else
            receipt->file_hash_matched = true;
    }
    if (!rc)
        for (size_t i = 0; i < count; ++i) {
            if (states[i].written != pieces[i].destination->size || states[i].pending_bytes) {
                rc = failure(e, 20, "load piece was not fully initialized");
                break;
            }
            bnr_sha256_final(&states[i].sha, digest);
            bnr_sha256_hex(digest, per_piece[i].sha256);
            receipt->pieces_written++;
        }
    free(staging);
    free(states);
    if (rc)
        return rc;
    bnr_cpu_write_complete();
    if (verify)
        for (size_t i = 0; i < count; ++i) {
            rc = verify(userdata, pieces[i].destination, &per_piece[i], e);
            if (rc)
                return rc;
            per_piece[i].gpu_verified = true;
            receipt->pieces_gpu_verified++;
        }
    return 0;
}
