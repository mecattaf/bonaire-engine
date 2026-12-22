/* SPDX-License-Identifier: GPL-3.0-or-later
 * CPU-only driver double. It never opens DRM, executes shaders, or claims GPU
 * parity. Distinct GPU VAs and fault injection exercise lifetime guarantees.
 */
#define _POSIX_C_SOURCE 200809L
#include "bonaire_mock.h"
#include "internal.h"
#include <errno.h>
#include <stdlib.h>
#include <string.h>

struct mock {
    bnr_mock_stats stats;
    unsigned fail_at;
    int failure;
    uint64_t next_va, sequence;
    bool complete;
    uint32_t reset, hangs;
    uint32_t *last_ib;
    size_t last_dw;
    struct mock_bo *bos;
    struct mock_va *vas;
    void **list;
    size_t list_count;
};
struct mock_bo {
    struct mock *owner;
    void *cpu;
    uint64_t size, gpu_va;
    bool mapped, gpu_mapped;
    struct mock_bo *next;
};
struct mock_va {
    struct mock *owner;
    uint64_t address, size;
    struct mock_va *next;
};
static int operation(struct mock *m) {
    m->stats.operations++;
    return m->fail_at && m->stats.operations == m->fail_at ? -m->failure : 0;
}
static int alloc_bo(void *opaque, uint64_t bytes, uint64_t alignment, enum bnr_domain domain,
                    uint64_t flags, void **out) {
    (void)domain;
    (void)flags;
    struct mock *m = opaque;
    int rc = operation(m);
    if (rc)
        return rc;
    struct mock_bo *b = calloc(1, sizeof(*b));
    if (!b)
        return -ENOMEM;
    rc = posix_memalign(&b->cpu, (size_t)alignment, (size_t)bytes);
    if (rc) {
        free(b);
        return -rc;
    }
    memset(b->cpu, 0, (size_t)bytes);
    b->size = bytes;
    b->owner = m;
    b->next = m->bos;
    m->bos = b;
    m->stats.live_bos++;
    *out = b;
    return 0;
}
static int map_bo(void *opaque, void **out) {
    struct mock_bo *b = opaque;
    int rc = operation(b->owner);
    if (rc)
        return rc;
    if (b->mapped)
        return -EBUSY;
    b->mapped = true;
    b->owner->stats.live_cpu_maps++;
    *out = b->cpu;
    return 0;
}
static int unmap_bo(void *opaque) {
    struct mock_bo *b = opaque;
    int rc = operation(b->owner);
    if (rc)
        return rc;
    if (!b->mapped)
        return -EINVAL;
    b->mapped = false;
    b->owner->stats.live_cpu_maps--;
    return 0;
}
static int alloc_va(void *opaque, uint64_t bytes, uint64_t alignment, uint64_t *address,
                    void **out) {
    struct mock *m = opaque;
    int rc = operation(m);
    if (rc)
        return rc;
    struct mock_va *v = calloc(1, sizeof(*v));
    if (!v)
        return -ENOMEM;
    v->owner = m;
    m->next_va = (m->next_va + alignment - 1) & ~(alignment - 1);
    *address = m->next_va;
    v->address = *address;
    v->size = bytes;
    v->next = m->vas;
    m->vas = v;
    m->next_va += bytes;
    m->stats.live_vas++;
    *out = v;
    return 0;
}
static int map_va(void *opaque, uint64_t bytes, uint64_t address) {
    struct mock_bo *b = opaque;
    int rc = operation(b->owner);
    if (rc)
        return rc;
    if (b->gpu_mapped)
        return -EBUSY;
    if (bytes != b->size || (address & 4095))
        return -EINVAL;
    bool reserved = false;
    for (struct mock_va *v = b->owner->vas; v; v = v->next)
        if (address >= v->address && address - v->address <= v->size &&
            bytes <= v->size - (address - v->address)) {
            reserved = true;
            break;
        }
    if (!reserved)
        return -ERANGE;
    for (struct mock_bo *other = b->owner->bos; other; other = other->next)
        if (other->gpu_mapped && address < other->gpu_va + other->size &&
            other->gpu_va < address + bytes)
            return -EINVAL;
    b->gpu_va = address;
    b->gpu_mapped = true;
    b->owner->stats.live_gpu_maps++;
    return 0;
}
static int unmap_va(void *opaque, uint64_t bytes, uint64_t address) {
    struct mock_bo *b = opaque;
    for (size_t i = 0; i < b->owner->list_count; i++)
        if (b->owner->list[i] == b)
            return -EBUSY;
    int rc = operation(b->owner);
    if (rc)
        return rc;
    if (!b->gpu_mapped || bytes != b->size || address != b->gpu_va)
        return -EINVAL;
    b->gpu_mapped = false;
    b->owner->stats.live_gpu_maps--;
    return 0;
}
static int free_va(void *opaque) {
    struct mock_va *v = opaque;
    int rc = operation(v->owner);
    if (rc)
        return rc;
    for (struct mock_bo *b = v->owner->bos; b; b = b->next)
        if (b->gpu_mapped && b->gpu_va < v->address + v->size && v->address < b->gpu_va + b->size)
            return -EBUSY;
    struct mock_va **link = &v->owner->vas;
    while (*link && *link != v)
        link = &(*link)->next;
    if (*link != v)
        return -EINVAL;
    *link = v->next;
    v->owner->stats.live_vas--;
    free(v);
    return 0;
}
static int free_bo(void *opaque) {
    struct mock_bo *b = opaque;
    int rc = operation(b->owner);
    if (rc)
        return rc;
    if (b->mapped || b->gpu_mapped)
        return -EBUSY;
    struct mock_bo **link = &b->owner->bos;
    while (*link && *link != b)
        link = &(*link)->next;
    if (*link != b)
        return -EINVAL;
    *link = b->next;
    b->owner->stats.live_bos--;
    free(b->cpu);
    free(b);
    return 0;
}
static int list_create(void *opaque, void *const *handles, size_t count, void **out) {
    struct mock *m = opaque;
    int rc = operation(m);
    if (rc)
        return rc;
    if (m->list || !count)
        return -EINVAL;
    m->list = calloc(count, sizeof(*handles));
    if (!m->list)
        return -ENOMEM;
    memcpy(m->list, handles, count * sizeof(*handles));
    m->list_count = count;
    m->stats.list_creates++;
    *out = m;
    return 0;
}
static int list_destroy(void *opaque) {
    struct mock *m = opaque;
    int rc = operation(m);
    if (rc)
        return rc;
    if (!m->list)
        return -EINVAL;
    free(m->list);
    m->list = NULL;
    m->list_count = 0;
    m->stats.list_destroys++;
    return 0;
}
static int submit(void *opaque, void *ib, uint64_t address, uint32_t dw, void *const *handles,
                  size_t count, void *reserved, uint64_t *sequence) {
    (void)address;
    struct mock *m = opaque;
    int rc = operation(m);
    if (rc)
        return rc;
    if (reserved && (reserved != m || count != m->list_count ||
                     memcmp(m->list, handles, count * sizeof(*handles))))
        return -EINVAL;
    for (size_t i = 0; i < count; i++) {
        struct mock_bo *b = handles[i];
        if (b->owner != m || !b->gpu_mapped)
            return -EINVAL;
    }
    struct mock_bo *command = ib;
    if (dw > command->size / 4)
        return -EINVAL;
    uint32_t *copy = malloc((size_t)dw * 4);
    if (!copy)
        return -ENOMEM;
    memcpy(copy, command->cpu, (size_t)dw * 4);
    free(m->last_ib);
    m->last_ib = copy;
    m->last_dw = dw;
    m->stats.submissions++;
    *sequence = ++m->sequence;
    return 0;
}
static int wait(void *opaque, uint64_t sequence, uint64_t timeout, bool *complete) {
    (void)sequence;
    (void)timeout;
    struct mock *m = opaque;
    int rc = operation(m);
    if (rc)
        return rc;
    *complete = m->complete;
    return 0;
}
static int reset(void *opaque, uint32_t *state, uint32_t *hangs) {
    struct mock *m = opaque;
    int rc = operation(m);
    if (rc)
        return rc;
    *state = m->reset;
    *hangs = m->hangs;
    return 0;
}
static void close_mock(void *opaque) {
    struct mock *m = opaque;
    free(m->last_ib);
    free(m);
}
static const struct bnr_ops mock_ops = {.alloc = alloc_bo,
                                        .cpu_map = map_bo,
                                        .cpu_unmap = unmap_bo,
                                        .va_alloc = alloc_va,
                                        .va_map = map_va,
                                        .va_unmap = unmap_va,
                                        .va_free = free_va,
                                        .free = free_bo,
                                        .list_create = list_create,
                                        .list_destroy = list_destroy,
                                        .submit = submit,
                                        .wait = wait,
                                        .reset = reset,
                                        .close = close_mock};
int bnr_mock_open(const bnr_caps *caps, const bnr_gate *gate, bnr_device **out, bnr_error *e) {
    if (!out)
        return bnr_error_set(e, BNR_INFRA, EINVAL, "mock device output required");
    *out = NULL;
    bnr_device *d = calloc(1, sizeof(*d));
    struct mock *m = calloc(1, sizeof(*m));
    if (!d || !m) {
        free(d);
        free(m);
        return bnr_error_set(e, BNR_INFRA, ENOMEM, "allocating mock driver");
    }
    d->caps = caps ? *caps
                   : (bnr_caps){.pci_id = 0x9923,
                                .gfx_major = 7,
                                .gfx_minor = 2,
                                .active_cu = 16,
                                .gtt_total = UINT64_C(1900544) * 4096,
                                .vram_total = UINT64_C(128) << 20,
                                .visible_vram = UINT64_C(128) << 20,
                                .timestamp_khz = 100000,
                                .ib_start_alignment = 256,
                                .ib_size_alignment = 32};
    d->caps.mock = true;
    m->next_va = UINT64_C(0x100000000);
    m->complete = true;
    d->backend = m;
    d->ops = &mock_ops;
    int rc = gate ? bnr_device_set_gate(d, gate, e) : 0;
    if (rc) {
        free(d);
        free(m);
        return rc;
    }
    *out = d;
    return BNR_OK;
}
int bnr_mock_fail_after(bnr_device *d, unsigned nth, int err) {
    if (!d || d->ops != &mock_ops || err < 0)
        return BNR_GATE_FAILED;
    struct mock *m = d->backend;
    m->fail_at = nth ? m->stats.operations + nth : 0;
    m->failure = err ? err : EIO;
    return BNR_OK;
}
int bnr_mock_get_stats(const bnr_device *d, bnr_mock_stats *s) {
    if (!d || d->ops != &mock_ops || !s)
        return BNR_GATE_FAILED;
    *s = ((struct mock *)d->backend)->stats;
    return BNR_OK;
}
int bnr_mock_set_completion(bnr_device *d, bool complete, uint32_t state, uint32_t hangs) {
    if (!d || d->ops != &mock_ops)
        return BNR_GATE_FAILED;
    struct mock *m = d->backend;
    m->complete = complete;
    m->reset = state;
    m->hangs = hangs;
    return BNR_OK;
}
int bnr_mock_last_ib(const bnr_device *d, const uint32_t **words, size_t *dw) {
    if (!d || d->ops != &mock_ops || !words || !dw)
        return BNR_GATE_FAILED;
    const struct mock *m = d->backend;
    *words = m->last_ib;
    *dw = m->last_dw;
    return BNR_OK;
}
