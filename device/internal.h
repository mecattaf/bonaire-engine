/* SPDX-License-Identifier: GPL-3.0-or-later */
#ifndef BONAIRE_INTERNAL_H
#define BONAIRE_INTERNAL_H
#include "bonaire_device.h"

struct bnr_ops {
    int (*alloc)(void *, uint64_t, uint64_t, enum bnr_domain, uint64_t, void **);
    int (*cpu_map)(void *, void **);
    int (*cpu_unmap)(void *);
    int (*va_alloc)(void *, uint64_t, uint64_t, uint64_t *, void **);
    int (*va_map)(void *, uint64_t, uint64_t);
    int (*va_unmap)(void *, uint64_t, uint64_t);
    int (*va_free)(void *);
    int (*free)(void *);
    int (*list_create)(void *, void *const *, size_t, void **);
    int (*list_destroy)(void *);
    int (*submit)(void *, void *, uint64_t, uint32_t, void *const *, size_t, void *, uint64_t *);
    int (*wait)(void *, uint64_t, uint64_t, bool *);
    int (*reset)(void *, uint32_t *, uint32_t *);
    void (*close)(void *);
};
struct bnr_device {
    bnr_caps caps;
    bnr_gate gate;
    const struct bnr_ops *ops;
    void *backend;
    uint64_t allocated_bytes, gtt_bytes, vram_bytes;
    size_t bo_count, fence_count, span_count;
    bool gated, poisoned;
    bnr_bo *reserved_ib;
    size_t reserved_ib_dw;
    void *reserved_list, **list_handles;
    size_t list_count;
};
struct bnr_bo_private {
    bnr_device *device;
    void *handle, *va_handle;
    size_t references;
    bool cpu_mapped, gpu_mapped;
    bnr_va_span *span;
    bnr_bo *span_next;
    uint64_t span_offset;
};
struct bnr_va_span {
    bnr_device *device;
    void *va_handle;
    uint64_t gpu_va, size;
    size_t bo_count;
    bnr_bo *children;
};
int bnr_error_set(bnr_error *, int, int, const char *, ...);
int bnr_backend_open(const char *, bnr_device *, bnr_error *);
#endif
