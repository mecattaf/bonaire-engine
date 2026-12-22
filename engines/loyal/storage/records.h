/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef BONAIRE_LOYAL_RECORDS_H
#define BONAIRE_LOYAL_RECORDS_H
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

struct loyal_storage;
struct loyal_history {
    uint32_t prev, older;
};

#define LOYAL_HISTORY_INIT {248044u, 248044u}
#define LOYAL_PACKET_BYTES 512u
#define LOYAL_RECORD_TOKENS 64u

/* Qwen4 Pups v2, one unpadded sequence. Both routines update history only
 * after success. No overlap between input, history, and output buffers. */
int loyal_ngram_ids(struct loyal_history *history, uint32_t token, uint32_t ids[16]);
/* pages must be an authenticated Engram handle. Output is count * 512 bytes
 * in original token and head order, for loyal_ple_row. Count must be 1..64.
 * Do not consume any output if a read, hash check or input check failed. */
int loyal_records(struct loyal_storage *pages, struct loyal_history *history,
                  const uint32_t *tokens, size_t count, unsigned char *dst);

#ifdef PUPS_SWEEP_LAB
/* Known IDs only. 1..16384, 192 temporary bytes plus 512 output bytes per ID. */
int loyal_sweep(struct loyal_storage *pages, struct loyal_history *history,
                const uint32_t *tokens, size_t count, unsigned char *dst);
#endif

#ifdef __cplusplus
}
#endif
#endif
