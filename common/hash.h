/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef BNR_HASH_H
#define BNR_HASH_H
#include <stddef.h>
#include <stdint.h>
typedef struct {
    uint32_t h[8];
    uint64_t bytes;
    unsigned used;
    unsigned char block[64];
} bnr_sha256;
void bnr_sha256_init(bnr_sha256 *s);
void bnr_sha256_update(bnr_sha256 *s, const void *data, size_t bytes);
void bnr_sha256_final(bnr_sha256 *s, unsigned char digest[32]);
void bnr_sha256_hex(const unsigned char digest[32], char hex[65]);
int bnr_sha256_file(const char *path, char hex[65]);
#endif
