/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef BONAIRE_ENGRAM_GROUPS_H
#define BONAIRE_ENGRAM_GROUPS_H
#include "lookup.h"

struct engram_groups;
/* An optional read-only directory, bound to the exact pinned model and
 * the caller's independently authenticated root. Reject on every error.
 * Never use a root read from untrusted storage alongside the directory.
 * The bank and admission callbacks have the same contract as engram_create.
 * The caller owns ctx and keeps it live until engram_destroy. No reentry. */
int engram_attach_groups(struct engram *e, const void *index, size_t index_bytes, uint32_t count,
                         size_t bank_bytes, const unsigned char root[32], void *ctx,
                         int (*guard)(void *),
                         int (*read_pages)(void *, const uint32_t *, size_t, void *));
/* Internal interface to the sorted page planner. */
struct engram_groups *groups_create(enum engram_format format, const void *index,
                                    size_t index_bytes, uint32_t count, size_t bank_bytes,
                                    const unsigned char root[32], void *ctx, int (*guard)(void *),
                                    int (*read_pages)(void *, const uint32_t *, size_t, void *));
void groups_destroy(struct engram_groups *g);
size_t groups_bytes(const struct engram_groups *g);
int groups_guard(const struct engram_groups *g);
int groups_lookup(const struct engram_groups *g, struct loyal_history h, uint32_t tok,
                  unsigned half, uint32_t *page, uint16_t *offset);
int groups_read(const struct engram_groups *g, const uint32_t *pages, size_t n, void *dst);
#endif
