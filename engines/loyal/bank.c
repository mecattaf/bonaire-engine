#define _POSIX_C_SOURCE 200809L
#define _FILE_OFFSET_BITS 64
#include "bank.h"
#include "cache.h"
#include "hash.h"

#include <fcntl.h>
#include <stdlib.h>
#include <stdatomic.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

#define SLOT_COUNT (40u * 256u)

/* prepare.py output bound to LoyalAI/Pack-of-Pups revision 0fd0bfd5. */
static const char table_sha256[] =
    "6aeee35e3a24b8aace7ca263b78edc44ee3590c4a6daf5b690e261cf65c37540";

struct loyal_bank {
    int fd;
    _Atomic uint64_t reads, verified_slots;
    unsigned char digests[SLOT_COUNT][32];
};

static int open_exact(int dir, const char *name, off_t bytes) {
    int fd = openat(dir, name, O_RDONLY | O_CLOEXEC | O_NOFOLLOW | O_NONBLOCK);
    struct stat st;
    if (fd >= 0 && (fstat(fd, &st) || !S_ISREG(st.st_mode) || st.st_size != bytes)) {
        close(fd);
        return -1;
    }
    return fd;
}

static void digest(const void *src, size_t bytes, unsigned char out[32]) {
    bnr_sha256 state;
    bnr_sha256_init(&state);
    bnr_sha256_update(&state, src, bytes);
    bnr_sha256_final(&state, out);
}

struct loyal_bank *loyal_bank_open(const char *directory) {
    if (!directory)
        return NULL;
    int dir = open(directory, O_RDONLY | O_DIRECTORY | O_CLOEXEC);
    if (dir < 0)
        return NULL;
    struct loyal_bank *bank = calloc(1, sizeof(*bank));
    int table = open_exact(dir, "slots.sha256", sizeof(bank->digests));
    if (bank && table >= 0 &&
        pread(table, bank->digests, sizeof(bank->digests), 0) == (ssize_t)sizeof(bank->digests)) {
        unsigned char sum[32];
        char hex[65];
        digest(bank->digests, sizeof(bank->digests), sum);
        bnr_sha256_hex(sum, hex);
        if (!strcmp(hex, table_sha256)) {
            bank->fd = open_exact(dir, "experts.bin", (off_t)SLOT_COUNT * LOYAL_SLOT_BYTES);
            if (bank->fd >= 0) {
                atomic_init(&bank->reads, 0);
                atomic_init(&bank->verified_slots, 0);
                close(table);
                close(dir);
                return bank;
            }
        }
    }
    if (table >= 0)
        close(table);
    close(dir);
    free(bank);
    return NULL;
}

void loyal_bank_close(struct loyal_bank *bank) {
    if (bank) {
        close(bank->fd);
        free(bank);
    }
}

int loyal_bank_verify(const struct loyal_bank *bank, uint32_t id, const void *data) {
    if (!bank || !data || id >= SLOT_COUNT)
        return -1;
    unsigned char sum[32];
    digest(data, LOYAL_SLOT_BYTES, sum);
    return memcmp(sum, bank->digests[id], sizeof(sum)) ? -1 : 0;
}

int loyal_bank_read(void *ctx, uint32_t id, void *dst) {
    return loyal_bank_read_run(ctx, id, 1, dst);
}

int loyal_bank_read_run(void *ctx, uint32_t first, uint32_t count, void *dst) {
    struct loyal_bank *bank = ctx;
    if (!bank || !dst || !count || count > LOYAL_MAX_RUN || first >= SLOT_COUNT ||
        count > SLOT_COUNT - first)
        return -1;
    size_t bytes = count * LOYAL_SLOT_BYTES;
    ++bank->reads;
    if (pread(bank->fd, dst, bytes, (off_t)first * LOYAL_SLOT_BYTES) != (ssize_t)bytes)
        return -1;
    for (uint32_t j = 0; j < count; ++j)
        if (loyal_bank_verify(bank, first + j, (unsigned char *)dst + j * LOYAL_SLOT_BYTES))
            return -1;
    bank->verified_slots += count;
    return 0;
}

uint64_t loyal_bank_verified_slots(const struct loyal_bank *bank) {
    return bank ? bank->verified_slots : 0;
}

uint64_t loyal_bank_reads(const struct loyal_bank *bank) {
    return bank ? bank->reads : 0;
}
