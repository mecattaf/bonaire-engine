/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef BONAIRE_LOYAL_COLD_H
#define BONAIRE_LOYAL_COLD_H
#include <stddef.h>

#ifdef __cplusplus
extern "C" {
#endif

enum loyal_cold_id { LOYAL_COLD_SHARED, LOYAL_COLD_SMALL, LOYAL_COLD_HEAD };
struct loyal_cold_span {
    void *data;
    size_t bytes;
};

/* Direct verified load of a pinned v2 file. 1/2/4 threads including caller.
 * A non-null cancellation callback must be thread-safe and return a nonzero
 * value after cancellation. A blocked pread can delay return. All workers
 * drain on error. Use the resulting bytes only on zero return and only
 * after rechecking admission and satisfying GPU visibility requirements. */
int loyal_cold_load(const char *path, enum loyal_cold_id id, void *dst, size_t bytes,
                    unsigned threads, int (*cancelled)(void *), void *ctx);

/* Borrow fd without changing its file position. Supply 1..4096 disjoint,
 * nonempty, CPU-readable/writable spans in logical file order. Metadata
 * must remain valid, immutable and separate. Retire all users before entry.
 * For BOs, each span must also support direct kernel writes via pread. */
int loyal_cold_read(int fd, enum loyal_cold_id id, const struct loyal_cold_span *spans,
                    size_t count, unsigned threads, int (*cancelled)(void *), void *ctx);

#ifdef __cplusplus
}
#endif
#endif
