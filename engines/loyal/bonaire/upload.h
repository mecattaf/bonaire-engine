/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef BONAIRE_LOYAL_UPLOAD_H
#define BONAIRE_LOYAL_UPLOAD_H
#include "arena.h"
#include "visibility.h"

/* Fresh, idle arena only. prepared contains source/ and emb/. Each physical
 * BO must pass Linux GPU checksum readback, including its zeroed page tail.
 * stop must be thread-safe. At most four 1 MiB scratch buffers coexist.
 * On success free(*small) after loyal_host_open. On failure discard the
 * entire arena, retiring any retained visibility fence before cleanup. */
int loyal_upload(struct loyal_arena *arena, const char *prepared, int (*stop)(void *),
                 void *ctx, uint8_t **small, bne_visibility *visibility, bnr_error *error);
#endif
