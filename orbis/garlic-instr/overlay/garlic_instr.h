/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef GARLIC_INSTR_H
#define GARLIC_INSTR_H
#include <stddef.h>
#include <stdint.h>
#define GI_NO_CACHE 1u
#define GI_MTP_OFF 2u
#define GI_MTP_ON 4u
#define GI_NO_STOPS 8u
#define GI_DIGESTS 16u
#define GI_FULL_ROWS 32u
#define GI_PROFILE 64u
#define GI_CLOCKS 128u
#define GI_EXT 0x80000000u
#define GI_KNOWN (255u | GI_EXT)
#define GI_PROFILE_CAPACITY 32768u
#define GI_PROFILE_BYTES ((uint64_t)GI_PROFILE_CAPACITY * 16u)
typedef struct { int32_t layer; uint32_t position, position_count; const char *phase; } GarlicInstrContext;
typedef struct {
    uint32_t n, max_new, seed, n_stop, flags, max_seq, run_key, n_positions;
    float temperature;
    const uint8_t *positions, *stops, *tokens;
} GarlicInstrRequest;
int garlic_instr_parse(const void *body, size_t bytes, GarlicInstrRequest *out);
uint32_t garlic_instr_u32(const uint8_t *p);
int garlic_instr_begin(const GarlicInstrRequest *r, int fd, uint32_t max_seq, int mtp_ready,
                      volatile uint64_t *profile_words);
void garlic_instr_end(void);
int garlic_instr_flags(void);
int garlic_instr_row(uint32_t position, const float *logits, uint32_t vocab, const uint32_t *ids);
void garlic_instr_gpu(double seconds);
int garlic_instr_metrics(uint64_t cycles, uint64_t proposed, uint64_t kept);
void garlic_instr_file(const char *name, const char *path);
void garlic_instr_firmware(uint32_t firmware, int available);
void garlic_instr_submission_cap(uint32_t cap);
void garlic_instr_kv(int tq,int tq16_capable,int tq_split_active,int qwen35);
uint32_t garlic_instr_max_seq(uint32_t default_value);
void garlic_instr_context(int32_t layer, uint32_t position, uint32_t position_count, const char *phase);
GarlicInstrContext garlic_instr_context_get(void);
void garlic_instr_context_restore(GarlicInstrContext context);
void garlic_instr_profile_submission(void);
uint64_t garlic_instr_profile_dispatch(const char *kernel, uint32_t groups, uint32_t threads);
int garlic_instr_profile_error(void);
int garlic_instr_profile_flush(void);
#endif
