/* SPDX-License-Identifier: GPL-3.0-only */
#include "strip_jobs.h"
#include <string.h>

int loyal_strip_describe(const struct loyal_strip_work *w, const uint32_t *ids,
                         unsigned rows, unsigned slots, unsigned width,
                         uint8_t *covered, struct loyal_strip_run runs[4],
                         uint32_t (*gu)[16], uint32_t (*down)[16]) {
    if (!w || !ids || !covered || !runs || !gu || !down || !rows || rows>256 ||
        slots<24 || slots>1958 || !width || width>8 || (width & (width-1)) ||
        !w->ticket || !w->count || w->count>16 || w->last>1 || w->start[0])
        return -1;

    uint16_t uses[256] = {0}, previous[256] = {0}, cursor[16];
    uint8_t taken[2048];
    unsigned n = rows*8, complete = 0;
    for (unsigned i=0; i<n; ++i) {
        unsigned e = ids[i];
        if (e>=256 || covered[i]>1) return -1;
        for (unsigned j=i & ~7u; j<i; ++j)
            if (ids[j]==e) return -1;
        ++uses[e];
        previous[e] += covered[i];
        complete += covered[i];
        taken[i] = covered[i];
    }
    for (unsigned e=0; e<256; ++e)
        if (previous[e] && previous[e]!=uses[e]) return -1;

    for (unsigned j=0; j<w->count; ++j) {
        uint32_t e = w->id[j];
        const uint32_t *g = w->gate_up[j], *d = w->down[j];
        uint32_t off = g[0];
        unsigned a = w->start[j], b = w->start[j+1];
        if (e>=256 || off%LOYAL_SLOT_BYTES || off/LOYAL_SLOT_BYTES>=slots ||
            g[1]!=(e%64)*2%5 || g[2]!=off+435968 || g[3]!=(off+419584)/2 ||
            d[0]!=off+567040 || d[1]!=e%64%5 || d[2]!=off+785152 || d[3]!=(off+776960)/2 ||
            a>=b || b>n || b-a!=uses[e] || previous[e]) return -1;
        for (unsigned k=0; k<j; ++k)
            if (w->id[k]==e || w->gate_up[k][0]==off) return -1;
        for (unsigned i=a; i<b; ++i) {
            unsigned index = w->occurrence[i];
            if (index>=n || ids[index]!=e || taken[index]) return -1;
            taken[index] = 1;
            ++complete;
        }
        cursor[j] = a;
    }
    if (w->last!=(complete==n)) return -1;

    unsigned out = 0, r = 0;
    memset(runs, 0, 4*sizeof(*runs));
    for (unsigned k=width; k; k/=2) {
        unsigned first = out;
        for (unsigned j=0; j<w->count; ++j) {
            while (cursor[j]+k<=w->start[j+1]) {
                uint32_t *g = gu[out], *d = down[out];
                memset(g, 0, 16*sizeof(*g));
                memcpy(g, w->gate_up[j], 4*sizeof(*g));
                g[4] = cursor[j];
                for (unsigned i=0; i<k; ++i)
                    g[5+i] = w->occurrence[cursor[j]+i];
                memcpy(d, g, 16*sizeof(*g));
                memcpy(d, w->down[j], 4*sizeof(*d));
                cursor[j] += k;
                ++out;
            }
        }
        if (first!=out) runs[r++] = (struct loyal_strip_run){k, out-first, first};
    }
    memcpy(covered, taken, n);
    return (int)out;
}
