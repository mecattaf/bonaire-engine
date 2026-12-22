/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef BONAIRE_LOYAL_HOST_H
#define BONAIRE_LOYAL_HOST_H
#include "graph.h"
#include "records.h"
#include "storage.h"

struct loyal_host;
#ifdef LOYAL_TENTATIVE
#ifndef LOYAL_PAIR
#error "LOYAL_TENTATIVE requires the paired graph and host"
#endif
/* Arm at a retired frontier, before the next two-position graph begins.
 * Resolve only after its fence (and, when accepted, journal commit) retires.
 * False keeps row zero. The execution owner separately commits the matching
 * session frontier, and poisons both owners on any failed transition. */
int loyal_host_tentative_arm(struct loyal_host *h, unsigned position);
int loyal_host_tentative_resolve(struct loyal_host *h, unsigned position, bool accept);
#endif
/* One unpadded sequence. small points to the authenticated small file.
 * The prepared directory holds bank/, emb/ and pages/. Cache memory
 * belongs to the caller. The stop hook must support cross-thread calls. */
struct loyal_host *loyal_host_open(const char *prepared, const uint8_t *small,
                                   size_t small_bytes,const struct loyal_mapping *parts,
                                   size_t count,void *host,size_t host_bytes,
                                   enum loyal_io_mode mode,int (*stop)(void *),void *ctx);
void loyal_host_close(struct loyal_host *h);
/* Slot descriptors are offsets relative to this exact ordered map. */
int loyal_host_matches_experts(const struct loyal_host *h,
                               const struct loyal_mapping *parts, size_t count);

/* Optional. Call just before executing position. next is copied immediately
 * and must be an exact, known prompt token, or NULL. The worker accesses
 * only private CPU staging. A position or token mismatch poisons the host.
 * The owner must close or poison on any abandoned execution. */
int loyal_host_prefetch(struct loyal_host *h, unsigned position, uint32_t token,
                        const uint32_t *next);
#ifdef LOYAL_PAIR
/* Known prompt pairs only, outside checkpoints. Follow with loyal_duo_begin
 * for these exact IDs. next is copied now and queued from the history after
 * both rows. Pass NULL before a checkpoint or at the end of the prompt. */
int loyal_host_group_prefetch(struct loyal_host *h, unsigned position,
                              const uint32_t ids[2], const uint32_t *next);
#endif
/* Cumulative worker service and owner wait at begin, in nanoseconds.
 * Only consumed inputs contribute to these and to page/input counters. */
uint64_t loyal_host_prefetch_ns(const struct loyal_host *h);
uint64_t loyal_host_prefetch_wait_ns(const struct loyal_host *h);

/* CPU access requires a retired fence. The first call fills signs, table,
 * and ascending positions. An error poisons this session. */
int loyal_host_begin(struct loyal_host *h,unsigned position,uint32_t token,
                     struct loyal_input *in);
int loyal_host_after_wait(struct loyal_host *h,enum loyal_phase phase,int layer,
                          unsigned position,const struct loyal_output *out,
                          struct loyal_input *in);
void loyal_host_poison(struct loyal_host *h);
const struct loyal_io_stats *loyal_host_bank_stats(const struct loyal_host *h);
uint64_t loyal_host_expert_bytes(const struct loyal_host *h);
uint64_t loyal_host_page_bytes(const struct loyal_host *h);
/* Optional. Select before the first position of a new streaming session. */
int loyal_host_quarters(struct loyal_host *h, const char *path);
int loyal_host_write_only(struct loyal_host *h, unsigned age);
int loyal_host_retention(struct loyal_host *ctx, unsigned age);
int loyal_host_age32(struct loyal_host *h);
int loyal_host_age64(struct loyal_host *h);
const struct loyal_transfers *loyal_host_transfers(const struct loyal_host *h);
uint64_t loyal_host_input_reads(const struct loyal_host *h);
void loyal_host_trace_first(struct loyal_host *h);
/* After a clean, committed, nonpending session only. The owner must
 * reset profile and host before bne_session_reset and discard the whole
 * session on any failure. Verified caches and I/O counters persist. */
int loyal_host_reset_sequence(struct loyal_host *h);
#endif
