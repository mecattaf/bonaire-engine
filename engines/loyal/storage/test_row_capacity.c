/* SPDX-License-Identifier: GPL-3.0-only */
/* Standalone storage test only. Input is a verified prompt and feedback IDs on stdin. */
#ifndef PUPS_ROW_CACHE_TEST
#error compile only for isolated storage tests
#endif
#include "row_cache.h"
#include "records.h"
#include "hash.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int main(int argc, char **argv) {
    if (argc!=4 || (strcmp(argv[3],"off") && strcmp(argv[3],"on"))) return 2;
    char *end=NULL;
    long n=strtol(argv[2],&end,10);
    if (*end || n<1 || n>16384) return 2;
    uint32_t ids[16384];
    size_t count=fread(ids,1,sizeof(ids),stdin);
    if (count%4 || !feof(stdin) || ferror(stdin) || count/4<(size_t)n) return 2;
    int use=!strcmp(argv[3],"on");
    struct loyal_storage *s=loyal_storage_open_pages(argv[1],LOYAL_IO_POSIX,LOYAL_IO_RANDOM,4);
    if (!s || (use && loyal_storage_enable_row_cache(s))) return 3;
    struct loyal_history history=LOYAL_HISTORY_INIT;
    unsigned char data[LOYAL_RECORD_TOKENS*LOYAL_PACKET_BYTES],sum[32];
    bnr_sha256 digest;
    bnr_sha256_init(&digest);
    uint64_t prompt=0;
    for (size_t i=0;i<count/4;) {
        size_t rows=i<(size_t)n ? (size_t)n-i : 1;
        if (rows>LOYAL_RECORD_TOKENS) rows=LOYAL_RECORD_TOKENS;
        if (loyal_records(s,&history,ids+i,rows,data)) return 4;
        bnr_sha256_update(&digest,data,rows*LOYAL_PACKET_BYTES);
        i+=rows;
        if (i==(size_t)n) prompt=loyal_storage_stats(s)->logical_bytes;
    }
    uint64_t total=loyal_storage_stats(s)->logical_bytes;
    if (loyal_storage_close_checked(s)) return 5;
    char hex[65];
    bnr_sha256_final(&digest,sum);
    bnr_sha256_hex(sum,hex);
    printf("{\"sets\":%u,\"bytes\":%zu,\"prompt_pages\":%llu,\"feedback_pages\":%llu,\"packets_sha256\":\"%s\"}\n",
           use?ROW_SETS:0,use?sizeof(struct loyal_row_cache):0,
           (unsigned long long)(prompt/4096),(unsigned long long)((total-prompt)/4096),hex);
    return 0;
}
