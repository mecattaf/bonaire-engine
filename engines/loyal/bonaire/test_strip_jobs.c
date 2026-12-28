/* SPDX-License-Identifier: GPL-3.0-only */
#include "strip_jobs.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

static struct loyal_strip_work w;
static uint32_t ids[2048], gu[2048][16], down[2048][16];
static struct loyal_strip_run runs[4];
static uint8_t covered[2048];
static unsigned trials, rejected;

static void build(unsigned rows) {
    memset(&w, 0, sizeof(w));
    memset(covered, 0, sizeof(covered));
    w.ticket = 1;
    w.count = 8;
    w.last = 1;
    for (unsigned j=0; j<8; ++j) {
        uint32_t e = j*31;
        w.id[j] = e;
        uint32_t off = (1957-j)*LOYAL_SLOT_BYTES;
        w.gate_up[j][0] = off;
        w.gate_up[j][1] = (e%64)*2%5;
        w.gate_up[j][2] = off+435968;
        w.gate_up[j][3] = (off+419584)/2;
        w.down[j][0] = off+567040;
        w.down[j][1] = e%64%5;
        w.down[j][2] = off+785152;
        w.down[j][3] = (off+776960)/2;
        for (unsigned r=0; r<rows; ++r) {
            unsigned i = r*8+((j+r)&7);
            ids[i] = e;
            w.occurrence[j*rows+r] = i;
        }
        w.start[j+1] = (j+1)*rows;
    }
}

static void check(unsigned rows, unsigned width) {
    build(rows);
    int count = loyal_strip_describe(&w, ids, rows, 1958, width, covered, runs, gu, down);
    assert(count>0 && count<=2048);
    unsigned jobs = 0, n = 0;
    for (unsigned j=0; j<4; ++j) {
        struct loyal_strip_run t = runs[j];
        if (!t.width) continue;
        assert(t.width<=width && t.count && t.first==jobs && !(t.width & (t.width-1)));
        for (unsigned k=0; k<t.count; ++k) {
            uint32_t *g = gu[jobs], *d = down[jobs];
            unsigned index = g[4]/rows;
            assert(g[4]==d[4] && index<8 && index==(g[4]+t.width-1)/rows);
            assert(!memcmp(g, w.gate_up[index], 16) && !memcmp(d, w.down[index], 16));
            for (unsigned i=0; i<t.width; ++i) {
                unsigned where = g[5+i];
                assert(d[5+i]==where && where<rows*8 && ids[where]==w.id[index]);
                assert(w.occurrence[g[4]+i]==where && covered[where]++==1);
                ++n;
            }
            for (unsigned i=5+t.width;i<16;++i) assert(!g[i] && !d[i]);
            ++jobs;
        }
    }
    assert(jobs==(unsigned)count && n==rows*8);
    ++trials;
}

static void reject(unsigned rows, unsigned slots, unsigned width) {
    memset(gu, 0xa5, sizeof(gu));
    memset(down, 0xa5, sizeof(down));
    memset(runs, 0xa5, sizeof(runs));
    uint8_t was[2048];
    memcpy(was, covered, sizeof(was));
    assert(loyal_strip_describe(&w,ids,rows,slots,width,covered,runs,gu,down)<0);
    for (unsigned i=0; i<2048; ++i)
        for (unsigned k=0; k<16; ++k) assert(gu[i][k]==0xa5a5a5a5 && down[i][k]==0xa5a5a5a5);
    for (size_t i=0; i<sizeof(runs); ++i) assert(((uint8_t*)runs)[i]==0xa5);
    assert(!memcmp(covered,was,sizeof(was)));
    ++rejected;
}

#define BAD(stmt) do {build(256); stmt; reject(256,1958,8);} while(0)

int main(void) {
    for (unsigned n=1; n<=256; ++n)
        for (unsigned width=1; width<=8; width*=2) check(n,width);
    build(256);
    reject(0,1958,8);
    reject(257,1958,8);
    reject(256,1957,8);
    reject(256,1958,3);
    BAD(w.ticket=0);
    BAD(w.count=17);
    BAD(w.last=0);
    BAD(w.start[0]=1);
    BAD(w.start[7]=65535);
    BAD(w.start[8]=2047);
    BAD(w.occurrence[12]=w.occurrence[13]);
    BAD(w.occurrence[47]=2048);
    BAD(ids[0]=ids[1]);
    BAD(ids[2047]=256);
    BAD(covered[67]=1);
    BAD(covered[67]=2);
    BAD(w.id[0]=w.id[1]);
    for (int k=0; k<4; ++k) {
        BAD(w.gate_up[7][k]++);
        BAD(w.down[7][k]++);
    }
    printf("%u valid descriptions and %u rejections passed\n", trials, rejected);
    return 0;
}
