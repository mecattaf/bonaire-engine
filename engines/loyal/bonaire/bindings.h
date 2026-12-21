/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef BONAIRE_LOYAL_BINDINGS_H
#define BONAIRE_LOYAL_BINDINGS_H
#ifdef __cplusplus
extern "C" {
#endif

#include "engine.h"

typedef struct loyal_bindings loyal_bindings;

/* kernels_dir contains loyal-*-linux-vm/kernels.bin. Only the pinned
 * Linux VM artifacts are loaded. The caller retains device ownership.
 * On failure, destroy any nonnull output retained after a cleanup error. */
int loyal_bindings_create(bnr_device *device, const char *kernels_dir, loyal_bindings **out,
                          bnr_error *error);
const bne_kernel *loyal_bindings_find(const loyal_bindings *b, const char *symbol);
/* Include this borrowed code BO exactly once in the executor resources. */
bnr_bo *loyal_bindings_code(const loyal_bindings *b);
uint64_t loyal_bindings_code_bytes(void);

/* Validate ABI and launch shape before emitting. The graph owns buffer
 * extents, aliasing, dependencies and the identities of weights and roles. */
int loyal_bindings_validate(const loyal_bindings *b, const bne_call *call, bnr_error *error);
/* A failed destroy keeps the owner alive until GPU references retire. */
int loyal_bindings_destroy(loyal_bindings *b, bnr_error *error);

#ifdef __cplusplus
}
#endif
#endif
