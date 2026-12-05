/* SPDX-License-Identifier: GPL-3.0-only */
#define _POSIX_C_SOURCE 200809L
#include "bonaire_mock.h"
#include "hash.h"
#include "linux_vm_bundles.h"
#include "visibility.h"
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#define CHECK(c)                                                                                   \
    do {                                                                                           \
        if (!(c)) {                                                                                \
            fprintf(stderr, "%s:%d: %s\n", __FILE__, __LINE__, #c);                                \
            exit(1);                                                                               \
        }                                                                                          \
    } while (0)
static int lease(void *unused) {
    (void)unused;
    return 0;
}
typedef struct {
    uint64_t cost;
    unsigned level, seen_gtt, seen_vram;
    const char *bundle_sha;
} controls;
static int policy(void *userdata, bne_submission_policy *p, bnr_error *e) {
    (void)e;
    controls *c = userdata;
    *p = (bne_submission_policy){.level = c->level, .max_prefill_tokens = 32};
    return 0;
}
static int cost(void *userdata, const bne_call *call, uint64_t *ns, bnr_error *e) {
    (void)e;
    controls *c = userdata;
    CHECK(!strcmp(call->kernel->symbol, "checksum_u32"));
    CHECK(!strcmp(call->kernel->bundle_sha256, c->bundle_sha));
    CHECK(call->groups[0] == 64 && call->local[0] == 256 && call->argument_count == 3);
    if (call->arguments[0].value.ref.buffer == BNE_VISIBILITY_SOURCE_GTT)
        c->seen_gtt++;
    else {
        CHECK(call->arguments[0].value.ref.buffer == BNE_VISIBILITY_SOURCE_VRAM);
        c->seen_vram++;
    }
    *ns = c->cost;
    return 0;
}
int main(int argc, char **argv) {
    bool linux_vm = argc == 2 && !strcmp(argv[1], "--linux-vm");
    const char *bundle = linux_vm ? BNE_TEST_LINUX_BUNDLE : BNE_TEST_BUNDLE;
    int (*create)(bnr_device *, const char *, bne_policy_fn, void *, const bne_cost_profile *,
                  bne_visibility **, bnr_error *) =
        linux_vm ? bne_visibility_create_linux_vm : bne_visibility_create;
    bnr_gate gate = {.expected_gtt_bytes = UINT64_C(1900544) * 4096,
                     .memtotal_bytes = UINT64_C(7789) << 20,
                     .os_reserve_bytes = UINT64_C(400) << 20,
                     .package_bytes = UINT64_C(8) << 20,
                     .lease_check = lease};
    bnr_device *device = NULL;
    bnr_error e = {0};
    CHECK(!bnr_mock_open(NULL, &gate, &device, &e));
    controls control = {.cost = 1000000,
                        .bundle_sha =
                            linux_vm ? BNR_DIAG_LINUX_BUNDLE_SHA256 : BNE_VISIBILITY_BUNDLE_SHA256};
    bne_cost_profile profile = {
        .sha256 = "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef",
        .estimate = cost,
        .userdata = &control,
        .submission_overhead_ns = 1000};
    bne_visibility *context = NULL;
    CHECK(create(device, bundle, policy, &control, NULL, &context, &e) == 30 && !context);
    char badpath[] = "/tmp/bne-visibility-bundle-XXXXXX";
    int badfd = mkstemp(badpath);
    CHECK(badfd >= 0);
    unsigned char badbundle[3836] = {0};
    CHECK(write(badfd, badbundle, sizeof(badbundle)) == sizeof(badbundle));
    CHECK(!close(badfd));
    CHECK(create(device, badpath, policy, &control, &profile, &context, &e) == 10 && !context);
    CHECK(!unlink(badpath));
    CHECK(create(device, linux_vm ? BNE_TEST_BUNDLE : BNE_TEST_LINUX_BUNDLE, policy, &control,
                 &profile, &context, &e) == 10 &&
          !context);
    CHECK(!create(device, bundle, policy, &control, &profile, &context, &e));
    bnr_mock_stats stats;
    CHECK(!bnr_mock_get_stats(device, &stats));
    CHECK(stats.live_bos == 3);
    bnr_bo *source[2] = {0};
    CHECK(!bnr_bo_alloc(device, 4096, 4096, BNR_GTT_USWC, BNR_WEIGHTS, &source[0], &e));
    CHECK(!bnr_bo_alloc(device, 4096, 4096, BNR_VRAM, BNR_WEIGHTS, &source[1], &e));
    bne_piece_receipt expected = {
        .bytes = 4096,
        .mixed_sum = 0xffffffc0,
        .mixed_xor = 0,
        .sha256 = "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"};
    /* The untouched mock sentinel reduction deliberately matches this sum/xor.
     * Even that coincidence must never be promoted to GPU visibility. */
    for (unsigned i = 0; i < 2; ++i) {
        int verified = bne_visibility_verify(context, source[i], &expected, &e);
        if (verified != 30)
            fprintf(stderr, "visibility status%d: %s\n", verified, e.message);
        CHECK(verified == 30);
        const bne_visibility_receipt *r = bne_visibility_last_receipt(context);
        CHECK(r && r->mock && !r->gpu_verified && !r->fence_retained && r->stream.submissions == 1);
        CHECK(!strcmp(r->kernel_bundle_sha256, control.bundle_sha));
        CHECK(!strcmp(r->cost_profile_sha256, profile.sha256) &&
              !strcmp(r->piece_sha256, expected.sha256));
        CHECK(r->observed_sum == expected.mixed_sum && r->observed_xor == expected.mixed_xor);
        CHECK(!r->pieces_verified && !r->bytes_verified && r->source_domain == source[i]->domain);
    }
    CHECK(control.seen_gtt && control.seen_vram);
    CHECK(!bnr_mock_get_stats(device, &stats));
    unsigned submissions = stats.submissions;
    control.cost = 0;
    CHECK(bne_visibility_verify(context, source[0], &expected, &e) == 30);
    control.cost = 500000000;
    CHECK(bne_visibility_verify(context, source[0], &expected, &e) == 30);
    control.cost = 1000000;
    control.level = 3;
    CHECK(bne_visibility_verify(context, source[0], &expected, &e) == 40);
    CHECK(!bnr_mock_get_stats(device, &stats) && stats.submissions == submissions);
    control.level = 0;
    /* Load callback remains host-only when the backend cannot execute shaders. */
    char path[] = "/tmp/bne-visibility-XXXXXX";
    int fd = mkstemp(path);
    CHECK(fd >= 0);
    unsigned char bytes[4096];
    memset(bytes, 37, sizeof(bytes));
    CHECK(write(fd, bytes, sizeof(bytes)) == sizeof(bytes));
    char hex[65];
    CHECK(!bnr_sha256_file(path, hex));
    bne_load_piece piece = {source[0], 0};
    bne_load_receipt load;
    bne_piece_receipt loaded;
    CHECK(bne_load_fd(fd, sizeof(bytes), hex, &piece, 1, &loaded, &load, bne_visibility_verify,
                      context, &e) == 30);
    CHECK(load.file_hash_matched && load.pieces_written == 1 && !load.pieces_gpu_verified &&
          !loaded.gpu_verified);
    CHECK(!close(fd) && !unlink(path));
    /* Accepted timeout retains the source and all scratch/fence storage. */
    CHECK(!bnr_mock_set_completion(device, false, 0, 0));
    CHECK(bne_visibility_verify(context, source[0], &expected, &e) == 20);
    CHECK(bne_visibility_last_receipt(context)->fence_retained);
    CHECK(bne_visibility_destroy(context, &e) == 20);
    CHECK(bnr_bo_free(source[0], &e) == 20 && bnr_device_close(device, &e) == 20);
    CHECK(!bnr_mock_get_stats(device, &stats) && stats.live_bos == 6); /*3scratch+2source+IB*/
    CHECK(!bnr_mock_set_completion(device, true, 0, 0));
    CHECK(!bne_visibility_retire(context, 1000000, &e));
    CHECK(!bne_visibility_last_receipt(context)->gpu_verified);
    CHECK(bne_visibility_verify(context, source[0], &expected, &e) == 20);
    CHECK(!bnr_mock_fail_after(device, 1, EIO));
    CHECK(bne_visibility_destroy(context, &e) == 20);
    CHECK(bne_visibility_verify(context, source[0], &expected, &e) == 20);
    CHECK(!bne_visibility_destroy(context, &e));
    CHECK(!bnr_bo_free(source[0], &e) && !bnr_bo_free(source[1], &e));
    CHECK(!bnr_mock_get_stats(device, &stats) && !stats.live_bos && !stats.live_vas &&
          !stats.live_cpu_maps);
    CHECK(!bnr_device_close(device, &e));
    puts("visibility adapter: pinnedkernel/profile, GTT/VRAM, mock refusal, loadcallback, "
         "governor/cost and acceptedtimeout retention pass (CPU mock only)");
    return 0;
}
