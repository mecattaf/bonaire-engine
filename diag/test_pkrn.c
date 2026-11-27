/* SPDX-License-Identifier: GPL-3.0-only */
#include "pkrn.h"
#include <stdio.h>
#include <string.h>
int main(int argc, char **argv) {
    if (argc != 2)
        return 1;
    bnr_bundle b;
    bnr_error e;
    int rc = bnr_bundle_load(argv[1], BNR_CONTROL_BUNDLE_SHA256, &b, &e);
    if (rc) {
        fprintf(stderr, "%s\n", e.message);
        return 1;
    }
    if (b.count != 130 || b.text_bytes != 411460 ||
        strcmp(b.text_sha256, BNR_CONTROL_TEXT_SHA256)) {
        bnr_bundle_free(&b);
        return 1;
    }
    uint32_t local[3] = {256, 1, 1};
    bnr_kernel k;
    rc = bnr_bundle_kernel(&b, "add", UINT64_C(0x400000000), 20, local, &k, &e);
    if (rc || k.gpu_entry < UINT64_C(0x400000000) || k.user_sgprs != 6 || k.kernarg_sgpr != 4) {
        bnr_bundle_free(&b);
        return 1;
    }
    if (bnr_bundle_kernel(&b, "absent", UINT64_C(0x400000000), 20, local, &k, &e) != 30) {
        bnr_bundle_free(&b);
        return 1;
    }
    bnr_bundle_free(&b);
    if (bnr_bundle_load(argv[1], "0000000000000000000000000000000000000000000000000000000000000000",
                        &b, &e) != 10)
        return 1;
    puts("control bundle hash, text, ABI, 64-bit binding and rejection gates pass");
    return 0;
}
