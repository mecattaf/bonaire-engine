#ifndef BONAIRE_LOYAL_BANK_H
#define BONAIRE_LOYAL_BANK_H

#include <stdint.h>

struct loyal_bank;
/* Open the read-only, prepared Pack of Pups v2 directory. Authentication of
 * the slot digest table precedes any read. The caller serializes access. */
struct loyal_bank *loyal_bank_open(const char *directory);
void loyal_bank_close(struct loyal_bank *bank);

/* loyal_read_fn callback. Only consume dst after a zero return. */
int loyal_bank_read(void *bank, uint32_t slot_id, void *dst);
int loyal_bank_verify(const struct loyal_bank *bank, uint32_t slot_id, const void *data);
/* Count expert pread calls, including errors. No claim about physical I/O. */
uint64_t loyal_bank_reads(const struct loyal_bank *bank);

#endif
