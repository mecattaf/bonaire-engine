/* SPDX-License-Identifier: GPL-3.0-only */
#include "hash.h"
#include <stdio.h>
#include <string.h>
static int check(const void *p, size_t n, const char *expected) {
    bnr_sha256 s;
    unsigned char d[32];
    char hex[65];
    bnr_sha256_init(&s);
    bnr_sha256_update(&s, p, n);
    bnr_sha256_final(&s, d);
    bnr_sha256_hex(d, hex);
    if (strcmp(hex, expected)) {
        fprintf(stderr, "%s != %s\n", hex, expected);
        return 1;
    }
    return 0;
}
int main(void) {
    if (check("", 0, "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855") ||
        check("abc", 3, "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad") ||
        check("abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq", 56,
              "248d6a61d20638b8e5c026930c3e6039a33ce45964ff2167f6ecedd419db06c1"))
        return 1;
    bnr_sha256 s;
    unsigned char d[32];
    char hex[65], block[1000];
    memset(block, 'a', sizeof(block));
    bnr_sha256_init(&s);
    for (unsigned i = 0; i < 1000; ++i)
        bnr_sha256_update(&s, block, sizeof(block));
    bnr_sha256_final(&s, d);
    bnr_sha256_hex(d, hex);
    return strcmp(hex, "cdc76e5c9914fb9281a1c7e284d73e67f1809a48a497200e046d39ccc7112cd0") != 0;
}
