/* SPDX-License-Identifier: GPL-3.0-only */
#define _POSIX_C_SOURCE 200809L
#include "input_rows.h"
#include <stdio.h>
#include <stdlib.h>

#define CHECK(x) do { if (!(x)) { fprintf(stderr,"row test failed at %d\n",__LINE__); exit(1); } } while (0)
int main(void) {
    FILE *f = tmpfile();
    CHECK(f);
    int fd = fileno(f);
    static struct loyal_input_rows cache;
    uint8_t hashes[385*32] = {0}, out[2080];
    for (unsigned id = 0; id <= 384; id += 384) {
        memset(out,id == 0 ? 11 : 22,sizeof(out));
        CHECK(pwrite(fd,out,sizeof(out),id*2080) == 2080);
        bnr_sha256 h;
        bnr_sha256_init(&h);
        bnr_sha256_update(&h,out,sizeof(out));
        bnr_sha256_final(&h,hashes+id*32);
    }
    CHECK(loyal_input_row(&cache,fd,hashes,248320,out));
    CHECK(!loyal_input_row(&cache,fd,hashes,0,out) && out[2079]==11);
    CHECK(!loyal_input_row(&cache,fd,hashes,0,out) && cache.reads==1);
    cache.rows[0][17] ^= 1;
    CHECK(loyal_input_row(&cache,fd,hashes,0,out) && !cache.tag[0]);
    CHECK(!loyal_input_row(&cache,fd,hashes,384,out) && out[2079]==22);
    CHECK(!loyal_input_row(&cache,fd,hashes,0,out) && cache.reads==3);
    CHECK(!ftruncate(fd,384*2080+1));
    CHECK(loyal_input_row(&cache,fd,hashes,384,out) && !cache.tag[0]);
    CHECK(!loyal_input_row(&cache,fd,hashes,0,out) && cache.reads==5);
    CHECK(!fclose(f));
    return 0;
}
