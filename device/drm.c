/* SPDX-License-Identifier: GPL-3.0-or-later
 * Linux counterpart of Garlic e8263d9's BO/address/submission boundary.
 * Uses public libdrm APIs; no KFD, Vulkan, HIP, user MMIO or Sony state blob.
 */
#define _GNU_SOURCE
#include "internal.h"
#include <amdgpu.h>
#include <amdgpu_drm.h>
#include <errno.h>
#include <fcntl.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <xf86drm.h>

struct drm_backend {
    int fd, post_submit_error;
    amdgpu_device_handle device;
    amdgpu_context_handle context;
};
static void drm_close_backend(void *opaque) {
    struct drm_backend *b = opaque;
    if (!b)
        return;
    if (b->context)
        amdgpu_cs_ctx_free(b->context);
    if (b->device)
        amdgpu_device_deinitialize(b->device);
    if (b->fd >= 0)
        close(b->fd);
    free(b);
}
static int init(const char *node, struct drm_backend **out, bnr_caps *c, bnr_error *e) {
    struct drm_backend *b = calloc(1, sizeof(*b));
    if (!b)
        return bnr_error_set(e, BNR_INFRA, ENOMEM, "allocating DRM backend");
    b->fd = -1;
    *out = NULL;
    b->fd = open(node, O_RDWR | O_CLOEXEC);
    if (b->fd < 0) {
        int saved = errno;
        drm_close_backend(b);
        return bnr_error_set(e, BNR_INFRA, saved, "opening render node");
    }
    if (drmGetNodeTypeFromFd(b->fd) != DRM_NODE_RENDER) {
        drm_close_backend(b);
        return bnr_error_set(e, BNR_UNSUPPORTED, 0, "a DRM render node is required");
    }
    drmVersionPtr version = drmGetVersion(b->fd);
    bool amdgpu = version && version->name && !strcmp(version->name, "amdgpu");
    if (version)
        drmFreeVersion(version);
    if (!amdgpu) {
        drm_close_backend(b);
        return bnr_error_set(e, BNR_UNSUPPORTED, 0, "render node is not amdgpu");
    }
    int rc = amdgpu_device_initialize(b->fd, &c->drm_major, &c->drm_minor, &b->device);
    struct amdgpu_gpu_info gpu = {0};
    struct drm_amdgpu_info_hw_ip ip = {0};
    struct amdgpu_heap_info gtt = {0}, vram = {0}, visible = {0};
    if (!rc)
        rc = amdgpu_query_gpu_info(b->device, &gpu);
    if (!rc)
        rc = amdgpu_query_hw_ip_info(b->device, AMDGPU_HW_IP_GFX, 0, &ip);
    if (!rc)
        rc = amdgpu_query_heap_info(b->device, AMDGPU_GEM_DOMAIN_GTT, 0, &gtt);
    if (!rc)
        rc = amdgpu_query_heap_info(b->device, AMDGPU_GEM_DOMAIN_VRAM, 0, &vram);
    if (!rc)
        rc = amdgpu_query_heap_info(b->device, AMDGPU_GEM_DOMAIN_VRAM,
                                    AMDGPU_GEM_CREATE_CPU_ACCESS_REQUIRED, &visible);
    if (rc) {
        drm_close_backend(b);
        return bnr_error_set(e, BNR_INFRA, rc, "querying amdgpu capabilities (%d)", rc);
    }
    c->pci_id = gpu.asic_id;
    c->gfx_major = ip.hw_ip_version_major;
    c->gfx_minor = ip.hw_ip_version_minor;
    c->active_cu = gpu.cu_active_number;
    c->timestamp_khz = gpu.gpu_counter_freq;
    c->gtt_total = gtt.heap_size;
    c->vram_total = vram.heap_size;
    c->visible_vram = visible.heap_size;
    c->vram_used_snapshot = vram.heap_usage;
    c->ib_start_alignment = ip.ib_start_alignment;
    c->ib_size_alignment = ip.ib_size_alignment;
    c->mock = false;
    /* linux-psx 886e3514 platforms/ps4/patches/7.2-ps4/0011:
     * 9920 CUH-11xx, 9922 CUH-12xx, 9923 Slim are Liverpool. Neo/Gladius
     * (9924) needs a separate qualification and is intentionally excluded. */
    if ((c->pci_id != 0x9920 && c->pci_id != 0x9922 && c->pci_id != 0x9923) || c->gfx_major != 7 ||
        !(ip.available_rings & 1u) || !c->active_cu || c->active_cu > 18) {
        drm_close_backend(b);
        return bnr_error_set(
            e, BNR_UNSUPPORTED, 0,
            "requires Liverpool GFX7 and advertised GFX ring 0; got PCI %04x GFX%u CU%u", c->pci_id,
            c->gfx_major, c->active_cu);
    }
    *out = b;
    return BNR_OK;
}
int bnr_query_caps(const char *node, bnr_caps *caps, bnr_error *e) {
    if (!node || !caps)
        return bnr_error_set(e, BNR_INFRA, EINVAL, "render node and caps output required");
    memset(caps, 0, sizeof(*caps));
    struct drm_backend *b = NULL;
    int rc = init(node, &b, caps, e);
    if (b)
        drm_close_backend(b);
    return rc;
}
static int drm_alloc(void *opaque, uint64_t bytes, uint64_t alignment, enum bnr_domain domain,
                     uint64_t flags, void **handle) {
    struct drm_backend *b = opaque;
    struct amdgpu_bo_alloc_request r = {
        .alloc_size = bytes,
        .phys_alignment = alignment,
        .preferred_heap = domain == BNR_VRAM ? AMDGPU_GEM_DOMAIN_VRAM : AMDGPU_GEM_DOMAIN_GTT,
        .flags = flags};
    amdgpu_bo_handle h = NULL;
    int rc = amdgpu_bo_alloc(b->device, &r, &h);
    *handle = h;
    return rc;
}
static int drm_map(void *h, void **cpu) {
    return amdgpu_bo_cpu_map(h, cpu);
}
static int drm_unmap(void *h) {
    return amdgpu_bo_cpu_unmap(h);
}
static int drm_va_alloc(void *opaque, uint64_t bytes, uint64_t align, uint64_t *address,
                        void **handle) {
    struct drm_backend *b = opaque;
    amdgpu_va_handle h = NULL;
    int rc = amdgpu_va_range_alloc(b->device, amdgpu_gpu_va_range_general, bytes, align, 0, address,
                                   &h, 0);
    *handle = h;
    return rc;
}
static int drm_va_map(void *h, uint64_t bytes, uint64_t address) {
    return amdgpu_bo_va_op(h, 0, bytes, address,
                           AMDGPU_VM_PAGE_READABLE | AMDGPU_VM_PAGE_WRITEABLE |
                               AMDGPU_VM_PAGE_EXECUTABLE,
                           AMDGPU_VA_OP_MAP);
}
static int drm_va_unmap(void *h, uint64_t bytes, uint64_t address) {
    return amdgpu_bo_va_op(h, 0, bytes, address, 0, AMDGPU_VA_OP_UNMAP);
}
static int drm_va_free(void *h) {
    return amdgpu_va_range_free(h);
}
static int drm_free_bo(void *h) {
    return amdgpu_bo_free(h);
}
static int drm_list_create(void *opaque, void *const *handles, size_t count, void **out) {
    struct drm_backend *b = opaque;
    amdgpu_bo_list_handle list = NULL;
    int rc =
        amdgpu_bo_list_create(b->device, (uint32_t)count, (amdgpu_bo_handle *)handles, NULL, &list);
    if (!rc)
        *out = list;
    return rc;
}
static int drm_list_destroy(void *list) {
    return amdgpu_bo_list_destroy(list);
}
static int drm_submit(void *opaque, void *ib_handle, uint64_t address, uint32_t dw,
                      void *const *handles, size_t count, void *reserved, uint64_t *sequence) {
    (void)ib_handle;
    struct drm_backend *b = opaque;
    void *list = reserved;
    int rc = reserved ? 0 : drm_list_create(b, handles, count, &list);
    if (rc)
        return rc;
    struct amdgpu_cs_ib_info ib = {.ib_mc_address = address, .size = dw};
    struct amdgpu_cs_request request = {.ip_type = AMDGPU_HW_IP_GFX,
                                        .ip_instance = 0,
                                        .ring = 0,
                                        .resources = list,
                                        .number_of_ibs = 1,
                                        .ibs = &ib};
    rc = amdgpu_cs_submit(b->context, 0, &request, 1);
    if (!rc)
        *sequence = request.seq_no;
    if (reserved)
        return rc;
    /* The ioctl has consumed the list; fence retention belongs to runtime.c. */
    int cleanup = amdgpu_bo_list_destroy(list);
    /* A list-destroy failure after accepted GPU work must never cause runtime
     * to free submitted BOs. Retain it and report when the fence is observed. */
    if (cleanup && !rc)
        b->post_submit_error = cleanup;
    if (cleanup && rc)
        return cleanup;
    return rc;
}
static int drm_wait(void *opaque, uint64_t sequence, uint64_t timeout, bool *complete) {
    struct drm_backend *b = opaque;
    struct amdgpu_cs_fence f = {.context = b->context,
                                .ip_type = AMDGPU_HW_IP_GFX,
                                .ip_instance = 0,
                                .ring = 0,
                                .fence = sequence};
    uint32_t expired = 0;
    int rc = amdgpu_cs_query_fence_status(&f, timeout, 0, &expired);
    *complete = expired != 0;
    if (!rc && expired && b->post_submit_error)
        return b->post_submit_error;
    return rc;
}
static int drm_reset(void *opaque, uint32_t *state, uint32_t *hangs) {
    struct drm_backend *b = opaque;
    return amdgpu_cs_query_reset_state(b->context, state, hangs);
}
static const struct bnr_ops drm_ops = {.alloc = drm_alloc,
                                       .cpu_map = drm_map,
                                       .cpu_unmap = drm_unmap,
                                       .va_alloc = drm_va_alloc,
                                       .va_map = drm_va_map,
                                       .va_unmap = drm_va_unmap,
                                       .va_free = drm_va_free,
                                       .free = drm_free_bo,
                                       .list_create = drm_list_create,
                                       .list_destroy = drm_list_destroy,
                                       .submit = drm_submit,
                                       .wait = drm_wait,
                                       .reset = drm_reset,
                                       .close = drm_close_backend};
int bnr_backend_open(const char *node, bnr_device *device, bnr_error *e) {
    struct drm_backend *b = NULL;
    int rc = init(node, &b, &device->caps, e);
    if (rc)
        return rc;
    rc = amdgpu_cs_ctx_create(b->device, &b->context);
    if (rc) {
        drm_close_backend(b);
        return bnr_error_set(e, BNR_INFRA, rc, "creating GFX context");
    }
    device->backend = b;
    device->ops = &drm_ops;
    return BNR_OK;
}
