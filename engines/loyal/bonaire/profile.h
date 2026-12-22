/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef BONAIRE_LOYAL_PROFILE_H
#define BONAIRE_LOYAL_PROFILE_H
#include "arena.h"
#include "stream.h"

struct loyal_profile;
/* Fresh, idle, gated Linux device only. Caller has already verified the
 * uploads and same-boot EOP calibration (100 MHz). No host cache/session may
 * have used the arena. Calibration clears model state and scratch on success.
 * On failure respect outstanding executor fences and abandon the session. */
int loyal_profile_calibrate(struct loyal_profile **out, struct loyal_arena *arena,
                            const loyal_bindings *bindings, unsigned positions,
                            FILE *log, bnr_error *error);
uint64_t loyal_profile_hits(const struct loyal_profile *p);
const bne_cost_profile *loyal_profile_cost(const struct loyal_profile *p);
void loyal_profile_free(struct loyal_profile *p);
/* After a clean, committed, nonpending session only. The owner must
 * reset profile and host before bne_session_reset and discard the whole
 * session on any failure. Verified caches and I/O counters persist. */
int loyal_profile_reset_sequence(struct loyal_profile *p, bnr_error *error);
#endif
