/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef BONAIRE_LOYAL_ARENA_H
#define BONAIRE_LOYAL_ARENA_H
#include "graph.h"

enum { LG_BO_MAX=40, LG_PARTS_MAX=8 };
/* Static storage belongs to one device and one sequence. The owner
 * separately holds bindings, the host expert cache, and the index keys. */
struct loyal_arena {
    bne_buffer buffers[LG_LAST];
    bnr_bo *resources[LG_BO_MAX];
    size_t count, first[LG_LAST], parts[LG_LAST];
    struct loyal_mapping experts[LG_PARTS_MAX];
    uint64_t gtt_bytes,vram_bytes;
    /* Written only by the submitting thread in pre-submit gate callbacks. */
    uint64_t governor_sleep_ns;
    bne_executor executor;
    /* At 64 dwords per call plus start/end, the scalar IB holds 62
     * dispatches. A paired layer often needs more before its route fence. */
#ifdef LOYAL_PAIR
    uint32_t ib[8192];
#else
    uint32_t ib[4096];
#endif
};

/* Requires the existing gated device, policy, and loaded Linux VM code.
 * GPU weight visibility and the cost profile are separate gates. On
 * failure call close, including after a partially successful allocation. */
int loyal_arena_open(struct loyal_arena *a,bnr_device *dev,const loyal_bindings *bindings,
                     unsigned slots,bne_policy_fn policy,void *ctx,bnr_error *error);
int loyal_arena_close(struct loyal_arena *a,bnr_error *error);
#endif
