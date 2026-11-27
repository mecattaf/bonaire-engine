/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef GARLIC_INSTR_INPUTS_H
#define GARLIC_INSTR_INPUTS_H
#include <stdint.h>
#include "engine.h"
int garlic_instr_export_rope(const void *data,uint32_t positions,uint32_t dimensions);
int garlic_instr_export_tuning(const Engine *engine);
const char *garlic_instr_inputs_json(void);
#endif
