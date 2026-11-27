/* SPDX-License-Identifier: GPL-3.0-only
 * PKRN wire records: Garlic e8263d9 pc/export_chat.py, GPL-3.0.
 * Independent bounded parser; raw HSA descriptors are not inferred from ISA.
 */
#include "pkrn.h"
#include "hash.h"
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static uint32_t u32(const unsigned char *p) {
    return (uint32_t)p[0] | (uint32_t)p[1] << 8 | (uint32_t)p[2] << 16 | (uint32_t)p[3] << 24;
}
static int fail(bnr_error *e, int code, const char *msg) {
    if (e) {
        memset(e, 0, sizeof(*e));
        e->status = code;
        snprintf(e->message, sizeof(e->message), "%s", msg);
    }
    return code;
}
void bnr_bundle_free(bnr_bundle *b) {
    free(b->data);
    memset(b, 0, sizeof(*b));
}
int bnr_bundle_load(const char *path, const char *expected, bnr_bundle *b, bnr_error *e) {
    memset(b, 0, sizeof(*b));
    if (!expected || strlen(expected) != 64)
        return fail(e, 20, "expected bundle SHA256 is mandatory");
    for (unsigned i = 0; i < 64; ++i)
        if (!((expected[i] >= '0' && expected[i] <= '9') ||
              (expected[i] >= 'a' && expected[i] <= 'f')))
            return fail(e, 20, "invalid expected SHA256");
    FILE *f = fopen(path, "rb");
    if (!f)
        return fail(e, 20, "cannot open kernel bundle");
    if (fseek(f, 0, SEEK_END)) {
        fclose(f);
        return fail(e, 20, "cannot size kernel bundle");
    }
    long bytes = ftell(f);
    if (bytes < 12 || bytes > 64 * 1024 * 1024 || fseek(f, 0, SEEK_SET)) {
        fclose(f);
        return fail(e, 20, "kernel bundle size outside bounded parser policy");
    }
    b->bytes = (size_t)bytes;
    b->data = malloc(b->bytes);
    if (!b->data) {
        fclose(f);
        return fail(e, 20, "kernel bundle allocation failed");
    }
    size_t got = fread(b->data, 1, b->bytes, f);
    int failed = ferror(f);
    if (fclose(f))
        failed = 1;
    if (got != b->bytes || failed) {
        bnr_bundle_free(b);
        return fail(e, 20, "kernel bundle read failed");
    }
    bnr_sha256 s;
    unsigned char d[32];
    bnr_sha256_init(&s);
    bnr_sha256_update(&s, b->data, b->bytes);
    bnr_sha256_final(&s, d);
    bnr_sha256_hex(d, b->sha256);
    if (strcmp(expected, b->sha256)) {
        bnr_bundle_free(b);
        return fail(e, 10, "kernel bundle SHA256 mismatch");
    }
    b->count = u32(b->data + 4);
    b->text_bytes = u32(b->data + 8);
    if (memcmp(b->data, "PKRN", 4) || !b->count || b->count > 4096 || !b->text_bytes ||
        12 + (uint64_t)b->count * 52 + b->text_bytes != b->bytes) {
        bnr_bundle_free(b);
        return fail(e, 10, "invalid PKRN header or payload extent");
    }
    b->text = b->data + 12 + (size_t)b->count * 52;
    bnr_sha256_init(&s);
    bnr_sha256_update(&s, b->text, b->text_bytes);
    bnr_sha256_final(&s, d);
    bnr_sha256_hex(d, b->text_sha256);
    for (uint32_t i = 0; i < b->count; ++i) {
        const unsigned char *r = b->data + 12 + (size_t)i * 52;
        if (!r[0] || !memchr(r, 0, 32) || u32(r + 32) >= b->text_bytes || (u32(r + 32) & 255) ||
            u32(r + 44) != 6 || u32(r + 48) != 4 || (u32(r + 40) & 1) ||
            ((u32(r + 40) >> 1) & 31) != 6) {
            bnr_bundle_free(b);
            return fail(e, 30, "PKRN entry violates six-user-SGPR no-scratch ABI");
        }
        for (uint32_t j = 0; j < i; ++j) {
            const unsigned char *p = b->data + 12 + (size_t)j * 52;
            if (!strncmp((const char *)r, (const char *)p, 32) || u32(r + 32) == u32(p + 32)) {
                bnr_bundle_free(b);
                return fail(e, 10, "duplicate PKRN symbol or entry");
            }
        }
    }
    return 0;
}
int bnr_bundle_kernel(const bnr_bundle *b, const char *symbol, uint64_t code_va, uint32_t nargs,
                      const uint32_t local[3], bnr_kernel *k, bnr_error *e) {
    if (!b->data || !symbol || !local || !k || (code_va & 255))
        return fail(e, 20, "invalid kernel binding");
    for (uint32_t i = 0; i < b->count; ++i) {
        const unsigned char *r = b->data + 12 + (size_t)i * 52;
        if (strcmp((const char *)r, symbol))
            continue;
        uint32_t entry = u32(r + 32);
        if (code_va > UINT64_MAX - entry)
            return fail(e, 20, "kernel GPU VA overflow");
        memset(k, 0, sizeof(*k));
        k->gpu_entry = code_va + entry;
        k->rsrc1 = u32(r + 36);
        k->rsrc2 = u32(r + 40);
        k->user_sgprs = u32(r + 44);
        k->kernarg_sgpr = u32(r + 48);
        k->kernarg_size = nargs;
        k->lds_bytes = ((k->rsrc2 >> 15) & 511) * 512;
        memcpy(k->local, local, 3 * sizeof(uint32_t));
        return 0;
    }
    return fail(e, 30, "required kernel symbol absent");
}
