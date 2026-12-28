/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef BONAIRE_LOYAL_STRIP_JOBS_H
#define BONAIRE_LOYAL_STRIP_JOBS_H
#include "../strip.h"

/* Convert one trusted live cache ticket to checked kernel arguments.
 * The owner guarantees resident contents until retirement. The caller
 * supplies disjoint arrays and the same validated row-major IDs on every
 * stage of this layer. Zero covered[rows * 8] before the first stage.
 * GU and down each have rows * 8 entries of 16 words. For every run
 * (width, count, first), advance descriptors by first * 64 bytes.
 * Run count*1024 gate workgroups, one activation for all consumers,
 * then count*2048 down groups. Never mix until last.
 * Return total descriptor count on success, -1 on failure. No output
 * changes on rejection. Unused run entries have zero width. */
struct loyal_strip_run { uint32_t width, count, first; };
int loyal_strip_describe(const struct loyal_strip_work *w, const uint32_t *ids,
                         unsigned rows, unsigned slots, unsigned width,
                         uint8_t *covered, struct loyal_strip_run runs[4],
                         uint32_t (*gu)[16], uint32_t (*down)[16]);
#endif
