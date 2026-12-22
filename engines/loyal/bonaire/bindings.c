/* SPDX-License-Identifier: GPL-3.0-only */
#include "bindings.h"
#include "manifest.h"
#include "pkrn.h"
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>

#define COUNT(a) (sizeof(a) / sizeof((a)[0]))
struct loyal_bindings {
    bnr_bo *code;
    bool ready;
    bne_kernel kernels[COUNT(loyal_pins)];
};

static int fail(bnr_error *e, int status, const char *why) {
    if (e) {
        *e = (bnr_error){.status = status};
        snprintf(e->message, sizeof(e->message), "%s", why);
    }
    return status;
}

static int bind_one(loyal_bindings *b, size_t i, const bnr_bundle *pkg, uint64_t base,
                    size_t j, bnr_error *e) {
    const struct loyal_kernel_pin *p = &loyal_pins[j];
    bne_kernel *k = &b->kernels[j];
    const uint32_t local[3] = {p->threads, 1, 1};
    int rc = bnr_bundle_kernel(pkg, p->symbol, base, p->bytes, local, &k->device, e);
    if (rc)
        return rc;
    if (k->device.gpu_entry - base != p->entry || k->device.rsrc1 != p->rsrc1 ||
        k->device.rsrc2 != p->rsrc2 || k->device.user_sgprs != 6 || k->device.kernarg_sgpr != 4 ||
        k->device.scratch_bytes || strlen(p->symbol) >= sizeof(k->symbol) ||
        strlen(p->interface_name) >= sizeof(k->interface_name) ||
        strlen(p->spec) >= sizeof(k->argument_spec))
        return fail(e, BNR_GATE_FAILED, "Pups kernel descriptor mismatch");
    strcpy(k->symbol, p->symbol);
    strcpy(k->interface_name, p->interface_name);
    strcpy(k->argument_spec, p->spec);
    strcpy(k->bundle_sha256, pkg->sha256);
    strcpy(k->source_sha256, loyal_bundles[i].source_sha256);
    k->entry_offset = p->entry;
    return 0;
}

static int load(loyal_bindings *b, const char *dir, bnr_error *e) {
    size_t index = 0;
    for (size_t i = 0; i < COUNT(loyal_bundles); ++i) {
        char path[4096];
        int n = snprintf(path, sizeof(path), "%s/%s", dir, loyal_bundles[i].path);
        if (n < 0 || (size_t)n >= sizeof(path))
            return fail(e, BNR_INFRA, "Pups bundle path too long");
        /* Reject special files and unexpected lengths before the common
         * parser allocates memory. SHA256 binds the actual bytes read. */
        struct stat st;
        if (stat(path, &st))
            return fail(e, BNR_INFRA, "cannot stat Pups bundle");
        if (!S_ISREG(st.st_mode) ||
            (uint64_t)st.st_size != 12 + 52 * loyal_bundles[i].count + loyal_bundles[i].size)
            return fail(e, BNR_GATE_FAILED, "wrong Pups bundle type or length");
        bnr_bundle pkg;
        int rc = bnr_bundle_load(path, loyal_bundles[i].sha256, &pkg, e);
        if (rc)
            return rc;
        uint64_t base;
        uint32_t offset = loyal_bundles[i].offset;
        if (pkg.text_bytes != loyal_bundles[i].size || pkg.count != loyal_bundles[i].count ||
            pkg.count > COUNT(loyal_pins) - index ||
            strcmp(pkg.text_sha256, loyal_bundles[i].text_sha256))
            rc = fail(e, BNR_GATE_FAILED, "Pups bundle metadata mismatch");
        if (!rc)
            rc = bnr_bo_address(b->code, offset, pkg.text_bytes, &base, e);
        for (size_t j = 0; !rc && j < pkg.count; ++j)
            rc = bind_one(b, i, &pkg, base, index++, e);
        if (!rc)
            memcpy((unsigned char *)b->code->cpu + offset, pkg.text, pkg.text_bytes);
        bnr_bundle_free(&pkg);
        if (rc)
            return rc;
    }
    if (index != COUNT(loyal_pins))
        return fail(e, BNR_GATE_FAILED, "Pups symbol count mismatch");
    return 0;
}

int loyal_bindings_create(bnr_device *d, const char *dir, loyal_bindings **out, bnr_error *e) {
    if (out)
        *out = NULL;
    if (!d || !dir || !dir[0] || !out)
        return fail(e, BNR_INFRA, "invalid Pups bindings request");
    loyal_bindings *b = calloc(1, sizeof(*b));
    if (!b)
        return fail(e, BNR_INFRA, "cannot allocate Pups bindings");
    int rc = bnr_bo_alloc(d, LOYAL_CODE_BYTES, 4096, BNR_GTT_USWC, BNR_CODE, &b->code, e);
    if (!rc)
        rc = bnr_bo_cpu_write_begin(b->code, e);
    if (!rc) {
        rc = load(b, dir, e);
        bnr_cpu_write_complete();
    }
    if (rc) {
        bnr_error cleanup;
        int failed = loyal_bindings_destroy(b, &cleanup);
        if (failed) {
            *out = b;
            if (e)
                *e = cleanup;
            return failed;
        }
        return rc;
    }
    b->ready = true;
    *out = b;
    return 0;
}

int loyal_bindings_destroy(loyal_bindings *b, bnr_error *e) {
    if (!b)
        return 0;
    b->ready = false;
    if (b->code) {
        int rc = bnr_bo_free(b->code, e);
        if (rc)
            return rc;
    }
    free(b);
    return 0;
}

bnr_bo *loyal_bindings_code(const loyal_bindings *b) {
    return b && b->ready ? b->code : NULL;
}

uint64_t loyal_bindings_code_bytes(void) { return LOYAL_CODE_BYTES; }

const bne_kernel *loyal_bindings_find(const loyal_bindings *b, const char *symbol) {
    if (b && b->ready && symbol)
        for (size_t i = 0; i < COUNT(loyal_pins); ++i)
            if (!strcmp(loyal_pins[i].symbol, symbol))
                return &b->kernels[i];
    return NULL;
}

/* Every launch is a flattened 1D grid. Scalars follow all pointers. */
static bool valid_shape(const struct loyal_kernel_pin *p, const bne_call *c) {
    uint32_t g = c->groups[0], pos = c->position;
    if (p->groups && p->groups != g)
        return false;
    const bne_arg *last = &c->arguments[c->argument_count - 1];
    if (last->kind != BNE_U32)
        return p->groups != 0;
    uint32_t s = last->value.u32;
    const char *op = p->symbol + sizeof("loyal_") - 1;
    if (!strcmp(op, "u8_mv")) {
        switch (s) {
        case 8192: return g == 256;
        case 256: return g == 8192;
        case 4096:
        case 512: return g == 2048;
        case 2048:
            if (g == 10240) return c->layer == 1;    /* PLE key and value */
            if (g == 1024) return c->layer >= 0 && c->layer < 40; /* shared gate and up */
            return g == 8192 || g == 4096 || g == 2048 || g == 640 || g == 512 || g == 248320;
        default: return false;
        }
    }
    if (!strcmp(op, "bf16_mv")) {
        if (g == 64) /* recurrent A and B */
            return s == 2048 && c->layer >= 0 && c->layer < 40 && c->layer % 4 != 3;
        return (s == 8192 && g == 4) || (s == 2048 && (g == 256 || g == 1));
    }
    if (!strcmp(op, "fwht"))
        return (s == 4 && g == 4) || (s == 1 && g == 8);
    if (!strcmp(op, "conv"))
        return s == pos % 3 || (c->layer == 1 && s == (pos % 3) * 3 + pos / 3 % 3);
    if (!strcmp(op, "prepare_qkv"))
        return s == pos;
    if (!strcmp(op, "attention_score") || !strcmp(op, "attention_mix"))
        return s == pos + 1 && s <= 2051 && (p->groups || g == 16 * s);
    uint32_t selected = pos < 2048 ? pos + 1 : 2048 + (pos + 1) % 4;
    if (s != selected)
        return false;
    if (!strcmp(op, "index_score"))
        return g == 16 * s;
    if (!strcmp(op, "attn_part"))
        return g == 16 * ((s + 63) / 64);
    return !strcmp(op, "attn_merge");
}

int loyal_bindings_validate(const loyal_bindings *b, const bne_call *c, bnr_error *e) {
    if (!b || !b->ready || !c)
        return fail(e, BNR_GATE_FAILED, "missing Pups bindings or dispatch");
    size_t i = 0;
    while (i < COUNT(loyal_pins) && &b->kernels[i] != c->kernel)
        ++i;
    if (i == COUNT(loyal_pins))
        return fail(e, BNR_GATE_FAILED, "unbound Pups kernel");
    size_t bytes;
    int rc = bne_call_size(c, &bytes, e);
    if (rc)
        return rc;
    if (c->position_count != 1 || c->position >= 16384 || c->layer < -1 || c->layer > 40 ||
        !c->argument_count || c->groups[1] != 1 || c->groups[2] != 1 ||
        memcmp(c->local, c->kernel->device.local, sizeof(c->local)) ||
        bytes != loyal_pins[i].bytes || !valid_shape(&loyal_pins[i], c))
        return fail(e, BNR_GATE_FAILED, "invalid Pups dispatch dimensions or scalar");
    for (unsigned j = 0; j < c->argument_count; ++j) {
        const bne_arg *a = &c->arguments[j];
        if (a->allow_null || (a->kind == BNE_POINTER && !a->value.ref.buffer))
            return fail(e, BNR_GATE_FAILED, "Pups pointers must be bound");
    }
    return 0;
}
