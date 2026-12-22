/* SPDX-License-Identifier: GPL-3.0-only */
#include "records.h"
#include "row_cache.h"

#include <stdlib.h>
#include <string.h>

enum {
    VOCAB = 248320,
    EOS = 248044,
    HEADS = 16,
    WIDTH = 128,
    GROUP = 148,
    ROWS = 1250028,
    PAGES = 8447,
    SCALES = LOYAL_PAGE_BYTES - 2 * GROUP
};
_Static_assert((ROWS + GROUP - 1) / GROUP == PAGES && PAGES * 128 == LOYAL_PAGE_COUNT,
               "wrong Engram layout");

/* layers.1.ple.ple_embedding in the pinned small.safetensors, v2.
 * Offsets are cumulative head sizes. See verify_records.py for parity against
 * the actual tensors, including lookup offsets and the original packed data. */
int loyal_ngram_ids(struct loyal_history *h, uint32_t tok, uint32_t ids[16]) {
    static const uint32_t sizes[HEADS] = {
        10000019, 10000079, 10000103, 10000121, 10000139, 10000141, 10000169, 10000189,
        10000223, 10000229, 10000247, 10000253, 10000261, 10000271, 10000303, 10000339};
    if (!ids || !h || tok >= VOCAB || h->prev >= VOCAB || h->older >= VOCAB ||
        (h->prev == EOS && h->older != EOS))
        return -1;
    /* All three products fit below 2^63 even with the highest token ID.
     * Their XOR therefore has the same remainder as NumPy signed int64. */
    uint64_t pair = (tok * UINT64_C(23703573157769)) ^ (h->prev * UINT64_C(20109073645365));
    uint64_t tri = pair ^ (h->older * UINT64_C(8052911324071));
    uint32_t offset = 0;
    for (unsigned j = 0; j < HEADS; ++j) {
        ids[j] = offset + (uint32_t)((j < 8 ? pair : tri) % sizes[j]);
        offset += sizes[j];
    }
    h->older = tok == EOS ? EOS : h->prev;
    h->prev = tok;
    return 0;
}

struct job {
    uint32_t page, row, index;
};

/* Cache the exact 32-byte packet, including its phase and original scale.
 * A full ID check disambiguates collisions. No history or activation state
 * is shared. Round-robin replacement affects read counts only. */
static unsigned row_set(uint32_t row) {
    return (row * UINT32_C(2654435761)) >> (32 - ROW_BITS);
}

static const unsigned char *find_row(const struct loyal_row_cache *cache, uint32_t row) {
    unsigned set = row_set(row);
    for (unsigned w = 0; w < ROW_WAYS; ++w)
        if (cache->set[set].tag[w] == row + 1)
            return cache->set[set].record[w];
    return NULL;
}

static void remember(struct loyal_row_cache *cache, uint32_t row, const unsigned char *record) {
    if (find_row(cache, row))
        return;
    unsigned set = row_set(row);
    unsigned w = cache->next[set];
    cache->next[set] = (unsigned char)((w + 1) % ROW_WAYS);
    memcpy(cache->set[set].record[w], record, 32);
    cache->set[set].tag[w] = row + 1;
}

static int compare_pages(const void *a, const void *b) {
    const struct job *x = a, *y = b;
    return (x->page > y->page) - (x->page < y->page);
}

static void scatter(const unsigned char *page, const struct job *job, unsigned char *dst) {
    uint32_t row = job->row % ROWS;
    unsigned local = row % GROUP;
    /* Each shard restarts trit packing. The first byte of a page may
     * contain trits from the previous page. Keep those exact bits. */
    unsigned phase = (row * WIDTH) % 5;
    unsigned start = ((row - local) * WIDTH % 5 + local * WIDTH) / 5;
    unsigned bytes = (phase + WIDTH + 4) / 5;
    unsigned char *record = dst + job->index * 32;
    memset(record, 0, 32);
    memcpy(record, page + start, bytes);
    record[27] = (unsigned char)phase;
    memcpy(record + 28, page + SCALES + 2 * local, 2);
}

#ifdef PUPS_SWEEP_LAB
static int gather(struct loyal_storage *pages, struct loyal_history *history,
                  const uint32_t *tokens, size_t count, unsigned char *dst, struct job *jobs) {
    if (!loyal_storage_is_pages(pages) || !history || !tokens || !dst || !count ||
        count > 16384 || !jobs)
        return -1;
#else
int loyal_records(struct loyal_storage *pages, struct loyal_history *history,
                  const uint32_t *tokens, size_t count, unsigned char *dst) {
    if (!loyal_storage_is_pages(pages) || !history || !tokens || !dst || !count ||
        count > LOYAL_RECORD_TOKENS)
        return -1;
#endif
    for (size_t t = 0; t < count; ++t)
        if (tokens[t] >= VOCAB)
            return -1;
    struct loyal_row_cache *cache;
    if (loyal_storage_rows(pages, &cache))
        return -1;
    struct loyal_history next = *history;
#ifndef PUPS_SWEEP_LAB
    struct job jobs[LOYAL_RECORD_TOKENS * HEADS];
#endif
    unsigned total = 0;
    for (size_t t = 0; t < count; ++t) {
        uint32_t rows[HEADS];
        if (loyal_ngram_ids(&next, tokens[t], rows))
            return -1;
        for (unsigned j = 0; j < HEADS; ++j) {
            uint32_t index = (uint32_t)t * HEADS + j;
            const unsigned char *hit = cache ? find_row(cache, rows[j]) : NULL;
            if (hit) {
                memcpy(dst + index * 32, hit, 32);
                continue;
            }
            uint32_t row = rows[j] % ROWS;
            uint32_t page = (rows[j] / ROWS) * PAGES + row / GROUP;
            jobs[total] = (struct job){page, rows[j], index};
            ++total;
        }
    }

    qsort(jobs, total, sizeof(*jobs), compare_pages);
    unsigned char data[8 * LOYAL_PAGE_BYTES];
    for (unsigned i = 0; i < total;) {
        uint32_t ids[8];
        unsigned n = 0, first = i;
        while (i < total && n < 8) {
            ids[n++] = jobs[i].page;
            do {
                ++i;
            } while (i < total && jobs[i].page == ids[n - 1]);
        }
        if (loyal_storage_read_many(pages, ids, n, data)) {
            memset(dst, 0, count * LOYAL_PACKET_BYTES);
            return -1;
        }
        unsigned slot = 0;
        for (unsigned j = first; j < i; ++j) {
            if (jobs[j].page != ids[slot])
                ++slot;
            scatter(data + slot * LOYAL_PAGE_BYTES, jobs + j, dst);
        }
    }
    if (loyal_storage_rows(pages, &cache)) {
        memset(dst, 0, count * LOYAL_PACKET_BYTES);
        return -1;
    }
    if (cache)
        for (unsigned j = 0; j < total; ++j)
            remember(cache, jobs[j].row, dst + jobs[j].index * 32);
    *history = next;
    return 0;
}

#ifdef PUPS_SWEEP_LAB
/* Private link only. The normal interface keeps the same stack and limit. */
int loyal_records(struct loyal_storage *pages, struct loyal_history *history,
                  const uint32_t *tokens, size_t count, unsigned char *dst) {
    struct job jobs[LOYAL_RECORD_TOKENS * HEADS];
    if (count > LOYAL_RECORD_TOKENS)
        return -1;
    return gather(pages,history,tokens,count,dst,jobs);
}

int loyal_sweep(struct loyal_storage *pages, struct loyal_history *history,
                const uint32_t *tokens, size_t count, unsigned char *dst) {
    if (!count || count > 16384)
        return -1;
    _Static_assert(sizeof(struct job) == 12, "packet planning allowance");
    struct job *jobs = malloc(count * HEADS * sizeof(*jobs));
    if (!jobs)
        return -1;
    int status = gather(pages,history,tokens,count,dst,jobs);
    free(jobs);
    return status;
}
#endif
