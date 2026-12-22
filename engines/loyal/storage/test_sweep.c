/* SPDX-License-Identifier: GPL-3.0-only */
/* Standalone, verified storage comparisons. No inference and no tool calls. */
#ifndef PUPS_SWEEP_LAB
#error isolated Engram reader test only
#endif
#include "records.h"
#include "storage.h"
#include "hash.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

struct guard {
    struct loyal_storage *pages;
    int cancel;
};

static int stop(void *opaque) {
    struct guard *g = opaque;
    return g->cancel && g->pages && loyal_storage_stats(g->pages)->reads >= 8;
}

int main(int argc, char **argv) {
    if (argc != 4) return 2;
    char *end;
    long n = strtol(argv[2], &end, 10);
    if (*end || n < 1 || n > 16384) return 2;
    long block = strtol(argv[3], &end, 10);
    if (*end || block < 0 || block > 16384) return 2;
    uint32_t ids[16385];
    size_t bytes = fread(ids, 1, sizeof(ids), stdin);
    if (!feof(stdin) || ferror(stdin) || bytes % 4 || bytes / 4 < (size_t)n || bytes / 4 > 16384)
        return 2;
    size_t width = block > 0 && block < n ? block : n;
    struct guard g = {0};
    g.pages = loyal_storage_open_checked(argv[1],1,LOYAL_IO_POSIX,LOYAL_IO_RANDOM,4,stop,&g);
    if (!g.pages || loyal_storage_enable_row_cache(g.pages)) return 3;
    struct loyal_history h = LOYAL_HISTORY_INIT;
    unsigned char *data = malloc(width * LOYAL_PACKET_BYTES);
    if (!data) return 4;
    if (block == 0) {
        struct loyal_history old = h;
        if (n < 65 || !loyal_records(g.pages,&h,ids,65,data) ||
            !loyal_sweep(g.pages,&h,ids,0,data) || !loyal_sweep(g.pages,&h,ids,16385,data)) return 6;
        uint32_t last = ids[n-1];
        ids[n-1] = 248320;
        if (!loyal_sweep(g.pages,&h,ids,n,data) || loyal_storage_stats(g.pages)->reads ||
            h.prev != old.prev || h.older != old.older) return 7;
        ids[n-1] = last;
        g.cancel = 1;
        memset(data,0x55,n*LOYAL_PACKET_BYTES);
        if (!loyal_sweep(g.pages,&h,ids,n,data) || h.prev != old.prev || h.older != old.older ||
            !stop(&g)) return 8;
#ifdef PUPS_SWEEP_RETRY
        /* Disarm the callback so that the original failure must be sticky. */
        g.cancel = 0;
        if (stop(&g) || loyal_storage_stats(g.pages)->reads != 8) return 11;
        for (size_t i=0;i<width*LOYAL_PACKET_BYTES;i++) if (data[i]) return 12;
#endif
        if (!loyal_records(g.pages,&h,ids,1,data)) return 8;
#ifdef PUPS_SWEEP_RETRY
        if (loyal_storage_stats(g.pages)->reads != 8 ||
            h.prev != old.prev || h.older != old.older) return 13;
#endif
        for (size_t i=0;i<width*LOYAL_PACKET_BYTES;i++) if (data[i]) return 9;
        printf("{\"unchanged_history\":true,\"zeroed\":true,\"poisoned\":true,"
               "\"reads\":%llu}\n",(unsigned long long)loyal_storage_stats(g.pages)->reads);
    } else {
        bnr_sha256 digest;
        bnr_sha256_init(&digest);
        uint64_t before = 0;
        for (size_t i=0;i<bytes/4;) {
            size_t count = i<(size_t)n ? (size_t)n-i : 1;
            if (count > width) count = width;
            int extended = i < (size_t)n && block > LOYAL_RECORD_TOKENS;
            int rc = extended ? loyal_sweep(g.pages,&h,ids+i,count,data)
                              : loyal_records(g.pages,&h,ids+i,count,data);
            if (rc) return 5;
            bnr_sha256_update(&digest,data,count*LOYAL_PACKET_BYTES);
            i+=count;
            if (i==(size_t)n) before = loyal_storage_stats(g.pages)->reads;
        }
        unsigned char sum[32];
        char hex[65];
        bnr_sha256_final(&digest,sum);
        bnr_sha256_hex(sum,hex);
        printf("{\"width\":%zu,\"prompt_pages\":%llu,\"feedback_pages\":%llu,"
               "\"packets_sha256\":\"%s\",\"history\":[%u,%u]}\n",width,
               (unsigned long long)before,(unsigned long long)(loyal_storage_stats(g.pages)->reads-before),
               hex,h.prev,h.older);
    }
    free(data);
    return loyal_storage_close_checked(g.pages) ? 10 : 0;
}
