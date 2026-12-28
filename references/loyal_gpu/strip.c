/* SPDX-License-Identifier: GPL-3.0-only */
#include "strip.h"
#include "bank.h"

size_t strip_work_bytes(void) { return sizeof(struct loyal_strip_work); }

/* Keep the HIP comparison independent of storage scheduling. Authenticate
 * each slot against the official prepared bank, with a serial local reader. */
int strip_read_many(void *bank, const uint32_t *ids, size_t count, void *dst) {
    if (!ids || !dst || count < 1 || count > 8) return -1;
    for (size_t j = 0; j < count; ++j)
        if (loyal_bank_read(bank, ids[j], (unsigned char *)dst + j * LOYAL_SLOT_BYTES))
            return -1;
    return 0;
}
