/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef BONAIRE_ENGINE_LOAD_H
#define BONAIRE_ENGINE_LOAD_H
#include "bonaire_device.h"
#include <stddef.h>
typedef struct {
    bnr_bo *destination;
    uint64_t file_offset;
    /* A piece fills one complete, already allocated/mapped destination BO. */
} bne_load_piece;
typedef struct {
    uint64_t file_offset, bytes;
    char sha256[65];
    uint32_t mixed_sum, mixed_xor;
    bool gpu_verified;
} bne_piece_receipt;
typedef struct {
    uint64_t file_bytes, staging_bytes;
    char file_sha256[65];
    size_t pieces_written, pieces_gpu_verified;
    bool file_hash_matched;
} bne_load_receipt;
typedef int (*bne_verify_loaded_fn)(void *userdata, bnr_bo *bo, const bne_piece_receipt *expected,
                                    bnr_error *error);
/* Every destination must exist and be CPU-writable before the first read.
 * Reads through one bounded cached staging buffer; never O_DIRECT into GEM.
 * Gaps (e.g. CPU-only embeddings) enter the whole-file SHA but are not resident.
 * Verification callback runs only after the pinned whole-file hash matched.
 * No callback means host-loaded only; receipt never claims GPU visibility.
 * The caller retains the FD, permitting pread of CPU embedding rows afterward. */
int bne_load_fd(int fd, uint64_t expected_bytes, const char *expected_sha256,
                const bne_load_piece *pieces, size_t piece_count, bne_piece_receipt *piece_receipts,
                bne_load_receipt *receipt, bne_verify_loaded_fn verify, void *verify_userdata,
                bnr_error *error);
uint32_t bne_checksum_mix(uint32_t value, uint32_t word_index);
uint32_t bne_checksum_rotate(uint32_t value, uint32_t word_index);
#endif
