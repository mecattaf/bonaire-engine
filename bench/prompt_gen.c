/* SPDX-License-Identifier: GPL-3.0-or-later
 * Deterministic prompts adapted from Garlic's kv_case at 0dbdb78, main.c.
 * Link only with the pinned donor's tokenizer.c, never with its engine.
 */
#include "tokenizer.h"
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static Tokenizer tok;
static uint32_t ids[16384];
static int n;
static void text(const char *s) { n += tok_encode(&tok, s, ids + n, 16360 - n); }
static uint32_t special(const char *s) {
    size_t len = strlen(s);
    for (uint32_t i = 0; i < tok.n_vocab; i++)
        if (tok.special[i] && tok.raw_len[i] == len && !memcmp(tok.raw[i], s, len)) return i;
    fprintf(stderr, "missing special token %s\n", s); exit(20);
}
int main(int argc, char **argv) {
    if (argc != 4) { fprintf(stderr, "usage: prompt-gen tokenizer.bin short|4k|16k|generation out.u32\n"); return 20; }
    FILE *f = fopen(argv[1], "rb");
    if (!f || fseek(f, 0, SEEK_END)) return 20;
    long sz = ftell(f); rewind(f);
    if (sz <= 0 || sz > 64 * 1024 * 1024) return 20;
    unsigned char *data = malloc((size_t)sz);
    if (!data || fread(data, 1, (size_t)sz, f) != (size_t)sz) return 20;
    fclose(f);
    if (tok_load(&tok, data, (size_t)sz)) return 20;
    uint32_t im_start = special("<|im_start|>"), im_end = special("<|im_end|>");
    ids[n++] = im_start;
    if (!strcmp(argv[2], "generation")) {
        text("user\nWrite a detailed explanation of how a language model generates text, "
             "from tokenization through attention to sampling. Include concrete examples "
             "and explain the difference between training and inference. Write at least "
             "six paragraphs and do not stop after a short summary.");
        goto assistant;
    }
    text("user\nLee este texto con atención. El número secreto es 7351.\n");
    const char *filler = "La lluvia caía despacio sobre los tejados del pueblo mientras los vecinos conversaban en la plaza "
                         "sobre la cosecha, el precio del pan y las fiestas del verano que pronto llegarían. ";
    int target;
    if (!strcmp(argv[2], "short")) target = 0;
    else if (!strcmp(argv[2], "4k")) target = 3850;
    else if (!strcmp(argv[2], "16k")) target = 15700;
    else return 20;
    while (n < target && n < 4300) text(filler);
    text("La palabra secreta es GIRASOL. ");
    if (target > 4300) {
        while (n < 7600) text(filler);
        text("El color secreto es TURQUESA. ");
        while (n < 14500) text(filler);
        text("El animal secreto es PELÍCANO. ");
        while (n < target) text(filler);
    }
    text(target > 4300 ? "\n¿Cuál es el número secreto, cuál es la palabra secreta, cuál es el color secreto y cuál es el animal secreto? Responde en una línea."
                       : "\n¿Cuál es el número secreto y cuál es la palabra secreta? Responde en una línea.");
assistant:
    ids[n++] = im_end; text("\n"); ids[n++] = im_start; text("assistant\n");
    ids[n++] = special("<think>"); text("\n\n"); ids[n++] = special("</think>"); text("\n\n");
    f = fopen(argv[3], "wb");
    if (!f) return 20;
    for (int i = 0; i < n; i++) {
        unsigned char le[4] = {ids[i] & 255, (ids[i] >> 8) & 255, (ids[i] >> 16) & 255, ids[i] >> 24};
        if (fwrite(le, 1, 4, f) != 4) return 20;
    }
    if (fclose(f)) return 20;
    printf("%s %d\n", argv[2], n);
    return 0;
}
