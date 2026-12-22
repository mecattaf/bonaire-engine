/* SPDX-License-Identifier: GPL-3.0-only */
/* Isolated post-open fixture. The external test checks real table admission. */
#include "storage.c"
#include <stdio.h>
#define CHECK(x) do { if (!(x)) { fprintf(stderr, "%d: %s\n", __LINE__, #x); exit(1); } } while (0)

static int cancel(void *ctx) { return ++*(unsigned *)ctx == 2; }

static void run(int corrupt, int short_read, int revoke) {
    FILE *f = tmpfile();
    struct loyal_storage *s = calloc(1, sizeof(*s));
    CHECK(s && f);
    s->fd = dup(fileno(f));
    CHECK(s->fd >= 0 && !fclose(f));
    s->record = s->stride = LOYAL_SLOT_BYTES;
    s->fused = 1;
    s->limit = 2;
    s->depth = 4;
    s->quarters = calloc(8, sizeof(*s->quarters));
    s->workers = loyal_readers_create(4, work, s);
    size_t size = 2 * LOYAL_SLOT_BYTES;
    unsigned char *dst = malloc(size + 2), *data = malloc(size);
    CHECK(s->quarters && s->workers && dst && data);
    for (int j = 0; j < 8; ++j) {
        bnr_sha256 hash;
        unsigned char *q = data + j * QUARTER;
        memset(q, j + 1, QUARTER);
        bnr_sha256_init(&hash);
        bnr_sha256_update(&hash, q, QUARTER);
        bnr_sha256_final(&hash, s->quarters[j]);
        if (corrupt == j) q[QUARTER - 1] ^= 1;
    }
    CHECK(write(s->fd, data, size - short_read) == (ssize_t)(size - short_read));
    unsigned calls = 0;
    if (revoke) {
        s->stop = cancel;
        s->ctx = &calls;
    }
    memset(dst, 0x7f, size + 2);
    int rc = loyal_storage_read_many(s, (uint32_t[]){1,0}, 2, dst + 1);
    CHECK(dst[0] == 0x7f && dst[size + 1] == 0x7f);
    if (corrupt >= 0 || short_read || revoke) {
        CHECK(rc && s->failed && !s->stats.batches);
        CHECK(errno == (revoke ? ECANCELED : EIO));
        for (size_t j = 1; j <= size; ++j) CHECK(!dst[j]);
        CHECK(loyal_storage_read(s, 0, dst + 1));
    } else {
        CHECK(!rc && s->stats.batches == 1 && s->stats.reads == 2);
        CHECK(!memcmp(data, dst + 1 + LOYAL_SLOT_BYTES, LOYAL_SLOT_BYTES));
        CHECK(!memcmp(data + LOYAL_SLOT_BYTES, dst + 1, LOYAL_SLOT_BYTES));
        CHECK(!loyal_storage_read(s, 0, dst + 1));
        CHECK(!memcmp(data, dst + 1, LOYAL_SLOT_BYTES));
        CHECK(pwrite(s->fd, "x", 1, QUARTER - 1) == 1);
        CHECK(loyal_storage_read_many(s, (uint32_t[]){1,0}, 2, dst + 1));
        CHECK(s->failed && errno == EIO && dst[0] == 0x7f && dst[size + 1] == 0x7f);
        for (size_t j = 1; j <= size; ++j) CHECK(!dst[j]);
    }
    CHECK(!loyal_storage_close_checked(s));
    free(data);
    free(dst);
}
int main(void) {
    for (int k = -1; k < 8; ++k) run(k, 0, 0);
    run(-1, 1, 0);
    run(-1, 0, 1);
    return 0;
}
