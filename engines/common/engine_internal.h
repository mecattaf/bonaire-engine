/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef BONAIRE_ENGINE_INTERNAL_H
#define BONAIRE_ENGINE_INTERNAL_H
#include "engine.h"
/* Private tail shared by direct and stream emission. Only valid immediately
 * after bne_call_pack against this executor, with unchanged bindings. */
int bne_append_packed(bne_executor *executor, const bne_call *call,
                      const unsigned char *packed, size_t bytes, bnr_error *error);
#endif
