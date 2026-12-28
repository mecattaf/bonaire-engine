/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef BONAIRE_ENGRAM_LOOKUP_H
#define BONAIRE_ENGRAM_LOOKUP_H
#include "engines/loyal/storage/records.h"
#include <stddef.h>
#include <stdint.h>

enum engram_format { ENGRAM_PUPS = 0, ENGRAM_QWEN = 1 };
struct engram;
struct engram_stats {
    uint64_t tokens, pair_hits, triple_hits, pages, batches, spans, joins;
};
/* Bind exactly one immutable, admitted model per cache. The guard checks
 * liveness/admission even on hits. read_pages supplies a sorted batch of
 * up to eight 4096-byte pages into aligned temporary storage. Context and
 * callbacks stay valid until destroy. A single thread owns each cache. */
struct engram *engram_create(enum engram_format format, void *ctx, int (*guard)(void *),
                             int (*read_pages)(void *, const uint32_t *, size_t, void *),
                             int cache);
size_t engram_bytes(const struct engram *e);
int engram_stats(const struct engram *e, struct engram_stats *dst);
void engram_destroy(struct engram *e);
/* At most 64 contiguous positions already known. dst is 512 B per Pups
 * position or 1408 B per Qwen position. Inputs never alias output. History
 * commits atomically on success. A speculative caller owns a private history
 * copy. Never submit the result on failure. */
int engram_fetch(struct engram *e, struct loyal_history *history, const uint32_t *tokens,
                 size_t count, unsigned char *dst, size_t capacity);
#endif
