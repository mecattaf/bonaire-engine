/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef BONAIRE_LOYAL_BRANCH_HOST_H
#define BONAIRE_LOYAL_BRANCH_HOST_H
#include "host.h"

/* Private half of the device transaction. Completed index keys are append-only.
 * An incomplete group can be overwritten or zeroed while the draft is running. */
struct loyal_host_checkpoint {
    struct loyal_history history;
    unsigned position;
    float tail[10][LOYAL_INDEX_GROUP - 1][LOYAL_INDEX_WIDTH];
};
int loyal_host_mark(struct loyal_host *h, struct loyal_host_checkpoint *mark, unsigned position);
int loyal_host_resolve(struct loyal_host *h, const struct loyal_host_checkpoint *mark,
                       unsigned position, bool restore);
#endif
