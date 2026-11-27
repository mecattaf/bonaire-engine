/* SPDX-License-Identifier: GPL-3.0-only */
#include "tuning.h"
#include "hash.h"
#include <stdio.h>
#include <string.h>
enum { HEADER_BYTES = 68, SWAR_BYTES = 16, MM_BYTES = 84, MAX_BYTES = 1124 };
static int failure(bnr_error *e, int status, const char *msg) {
    if (e) {
        memset(e, 0, sizeof(*e));
        e->status = status;
        snprintf(e->message, sizeof(e->message), "%s", msg);
    }
    return status;
}
static uint32_t u32(const unsigned char *p) {
    return (uint32_t)p[0] | (uint32_t)p[1] << 8 | (uint32_t)p[2] << 16 | (uint32_t)p[3] << 24;
}
static uint64_t u64(const unsigned char *p) {
    return u32(p) | (uint64_t)u32(p + 4) << 32;
}
static bool hash_valid(const char *s) {
    if (!s || strlen(s) != 64)
        return false;
    for (unsigned i = 0; i < 64; ++i)
        if (!((s[i] >= '0' && s[i] <= '9') || (s[i] >= 'a' && s[i] <= 'f')))
            return false;
    return true;
}
static int name(const unsigned char *data, char out[32], uint32_t format, uint32_t rows,
                bnr_error *e) {
    const unsigned char *end = memchr(data, 0, 32);
    if (!end || end == data)
        return failure(e, 10, "BTUN kernel name is not bounded/NUL-terminated");
    for (const unsigned char *p = data; p < end; ++p)
        if (!((*p >= 'A' && *p <= 'Z') || (*p >= 'a' && *p <= 'z') || (*p >= '0' && *p <= '9') ||
              *p == '_'))
            return failure(e, 10, "BTUN kernel name contains unsupported characters");
    for (const unsigned char *p = end; p < data + 32; ++p)
        if (*p)
            return failure(e, 10, "BTUN kernel-name padding is nonzero");
    memcpy(out, data, 32);
    if (!bq_control_has_kernel(out))
        return failure(e, 30, "BTUN MM provider is absent from canonical bundle");
    const char *prefix = format == 5 ? "mm_q3i_" : "mm_q4i_";
    if (strncmp(out, prefix, 7))
        return failure(e, 10, "BTUN MM codec and provider name differ");
    const char *suffix = out + 7;
    uint32_t expected = !strcmp(suffix, "rows") || !strcmp(suffix, "w16")  ? 16
                        : !strcmp(suffix, "r8")                            ? 8
                        : !strcmp(suffix, "r32") || !strcmp(suffix, "w32") ? 32
                                                                           : 0;
    return expected && expected == rows
               ? 0
               : failure(e, 10, "BTUN MM row geometry differs from provider");
}
int bq_read_tuning_fixture(const char *path, const char *binary_sha, const char *source_sha,
                           bq_tuning_fixture *out, bnr_error *e) {
    if (!path || !out || !hash_valid(binary_sha) || !hash_valid(source_sha))
        return failure(e, 20, "BTUN path and both pinned hashes are required");
    memset(out, 0, sizeof(*out));
    FILE *f = fopen(path, "rb");
    if (!f)
        return failure(e, 20, "cannot open BTUN fixture");
    unsigned char data[MAX_BYTES];
    size_t n = fread(data, 1, sizeof(data), f);
    int extra = fgetc(f), bad = ferror(f);
    if (fclose(f))
        bad = 1;
    if (bad)
        return failure(e, 20, "BTUN fixture read/close failed");
    if (extra != EOF || n < HEADER_BYTES)
        return failure(e, 10, "BTUN fixture size outside bounds");
    bnr_sha256 sha;
    unsigned char digest[32];
    bnr_sha256_init(&sha);
    bnr_sha256_update(&sha, data, n);
    bnr_sha256_final(&sha, digest);
    bnr_sha256_hex(digest, out->binary_sha256);
    if (strcmp(binary_sha, out->binary_sha256))
        return failure(e, 10, "BTUN binary SHA256 mismatch");
    if (memcmp(data, "BTUN", 4) || u32(data + 8) != n)
        return failure(e, 10, "BTUN header magic/extent mismatch");
    if (u32(data + 4) != 1)
        return failure(e, 30, "unsupported BTUN version");
    bnr_sha256_hex(data + 12, out->source_sha256);
    if (strcmp(source_sha, out->source_sha256))
        return failure(e, 10, "BTUN source JSON hash differs from Orbis receipt");
    out->swar_fixed = (int32_t)u32(data + 44);
    out->prefill_rows = u32(data + 48);
    out->partial_rows = u64(data + 52);
    out->swar_count = u32(data + 60);
    out->mm_count = u32(data + 64);
    if (out->swar_count > 24 || out->mm_count > 8 ||
        HEADER_BYTES + (uint64_t)out->swar_count * SWAR_BYTES +
                (uint64_t)out->mm_count * MM_BYTES !=
            n)
        return failure(e, 10, "BTUN table counts/extent mismatch");
    if (out->swar_fixed < -1 || out->swar_fixed > 4 || !out->prefill_rows ||
        out->partial_rows < 128 || out->partial_rows % 128)
        return failure(e, 10, "BTUN tuning parameters invalid");
    if (out->swar_fixed == 2 || out->prefill_rows > 32 || out->partial_rows > 12416)
        return failure(e, 30, "BTUN recipe needs unavailable control providers or larger geometry");
    size_t offset = HEADER_BYTES;
    for (uint32_t i = 0; i < out->swar_count; ++i, offset += SWAR_BYTES) {
        bq_swar_tuning *t = &out->swar[i];
        const unsigned char *r = data + offset;
        t->rows = u32(r);
        t->columns = u32(r + 4);
        t->format = u32(r + 8);
        memcpy(t->variant, r + 12, 4);
        if (!t->rows || t->rows % 128 || !t->columns || t->columns % 32 ||
            (t->format != 6 && t->format != 8))
            return failure(e, 10, "BTUN SWAR shape invalid");
        for (unsigned j = 0; j < 4; ++j) {
            if (t->variant[j] > 4)
                return failure(e, 10, "BTUN SWAR variant invalid");
            if (t->format == 8 && t->variant[j] == 2)
                return failure(e, 30, "BTUN selects absent q3 w16 provider");
        }
        for (uint32_t j = 0; j < i; ++j)
            if (out->swar[j].rows == t->rows && out->swar[j].columns == t->columns &&
                out->swar[j].format == t->format)
                return failure(e, 10, "BTUN SWAR shape duplicated");
    }
    for (uint32_t i = 0; i < out->mm_count; ++i, offset += MM_BYTES) {
        bq_mm_tuning_record *t = &out->mm[i];
        const unsigned char *r = data + offset;
        t->rows = u32(r);
        t->columns = u32(r + 4);
        t->format = u32(r + 8);
        t->rows_per_group[0] = u32(r + 12);
        t->rows_per_group[1] = u32(r + 16);
        if (!t->rows || t->rows % 64 || !t->columns || t->columns % 32 ||
            (t->format != 3 && t->format != 5))
            return failure(e, 10, "BTUN MM shape invalid");
        for (unsigned j = 0; j < 2; ++j) {
            int rc = name(r + 20 + j * 32, t->kernels[j], t->format, t->rows_per_group[j], e);
            if (rc)
                return rc;
        }
        for (uint32_t j = 0; j < i; ++j)
            if (out->mm[j].rows == t->rows && out->mm[j].columns == t->columns &&
                out->mm[j].format == t->format)
                return failure(e, 10, "BTUN MM shape duplicated");
    }
    return 0;
}
