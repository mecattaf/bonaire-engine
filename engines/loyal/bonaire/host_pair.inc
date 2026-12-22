/* SPDX-License-Identifier: GPL-3.0-only
 * Included at the end of host.c in the experimental paired target. */
#include "duo.h"

int loyal_host_group_prefetch(struct loyal_host *h, unsigned pos, const uint32_t ids[2],
                              const uint32_t *next) {
    if (!h || !ids || !loyal_duo_fits(pos) || h->checkpoint ||
        (next && (pos + 2 >= LOYAL_INDEX_CONTEXT || *next >= 248320)))
        return reject(h);
    if (loyal_host_prefetch(h, pos, ids[0], ids + 1)) return -1;
    h->ahead.group = true;
    h->ahead.has_after = next != NULL;
    if (next) h->ahead.after = *next;
    return 0;
}

#ifdef LOYAL_TENTATIVE
/* One row-zero mark. History advances at input preparation, while each
 * sparse index advances only at its own layer's retired boundary. */
int loyal_host_tentative_arm(struct loyal_host *h, unsigned pos) {
    if (!loyal_duo_fits(pos) || !at_boundary(h, pos) || h->checkpoint ||
        h->ahead.group || (h->ahead.pending && h->ahead.job.position != pos))
        return reject(h);
    h->tentative.position = pos + 1;
    h->tentative_layers = 0;
    h->checkpoint = &h->tentative;
    return 0;
}

int loyal_host_tentative_resolve(struct loyal_host *h, unsigned pos, bool accept) {
    if (!h || !loyal_duo_fits(pos) || h->checkpoint != &h->tentative ||
        h->tentative.position != pos + 1 || h->tentative_layers != 10 ||
        h->ahead.pending || h->ahead.has_next)
        return reject(h);
    return loyal_host_resolve(h, &h->tentative, pos + 2, !accept);
}
#endif

int loyal_duo_begin(struct loyal_host *h, unsigned pos, const uint32_t ids[2],
                    struct loyal_input in[2]) {
    if (!h || !ids || !in || !loyal_duo_fits(pos) || ids[0]>=248320 || ids[1]>=248320)
        return reject(h);
    if (h->ahead.group && (!h->ahead.has_next || h->ahead.next != ids[1]))
        return reject(h);
#ifdef LOYAL_TENTATIVE
    const bool armed = h->checkpoint == &h->tentative;
    if (armed && (h->tentative.position != pos + 1 || h->tentative_layers))
        return reject(h);
#endif
    if (begin_first(h,pos,ids[0],in)) return -1;
#ifdef LOYAL_TENTATIVE
    if (armed) h->tentative.history = h->history;
#endif
    /* A first pair may occur after a scalar prefix or a reset. Never rely
     * on initialized signs, tables or ascending indices in row one. */
    memcpy(in+1,&h->init,sizeof(*in));
    if (prepare_row(h,pos+1,ids[1],in+1)) return reject(h);
    h->active=2;
    /* A third prompt row can overlap all 40 layers. Keep the same single
     * worker and private staging. It cannot change published counters. */
    if (h->ahead.has_after) queue_input(h, pos + 2, h->ahead.after);
    clear_hints(&h->ahead);
    return 0;
}

int loyal_duo_wait(struct loyal_host *h, enum loyal_phase phase, int layer, unsigned pos,
                   const struct loyal_output out[2], struct loyal_input in[2]) {
    if (!h || !in || !out || h->poison || h->active!=2 || h->position!=pos ||
        h->layer!=layer || !loyal_duo_fits(pos) || h->stop(h->ctx)) return reject(h);
    if (phase==LG_FINISH) {
        if (layer!=40 || h->selected) return reject(h);
        h->position+=2;
        h->active=0;
        return 0;
    }
    if (layer<0 || layer>=40) return reject(h);
    const bool full=layer%4==3,sparse=full && pos>=LOYAL_INDEX_MAX_IDS;
    if (phase!=(sparse&&!h->selected ? LG_SELECT : LG_ROUTE)) return reject(h);
    if (full && !h->selected) {
        int l=layer/4;
        for (unsigned r=0;r<2;r++) {
            uint16_t ids[LOYAL_INDEX_MAX_IDS];
            unsigned at=pos+r;
            int n=loyal_index_append(&h->index[l],at,out[r].qk,h->q[l],h->k[l],ids);
            if (n!=(int)(sparse ? LOYAL_INDEX_BUDGET+(at+1)%4 : at+1)) return reject(h);
#ifdef LOYAL_TENTATIVE
            if (!r && h->checkpoint == &h->tentative) {
                if (h->tentative_layers != (unsigned)l || h->index[l].count != pos + 1)
                    return reject(h);
                memcpy(h->tentative.tail[l], h->index[l].tail, sizeof(h->index[l].tail));
                ++h->tentative_layers;
            }
#endif
            if (sparse) memcpy(in[r].ids,ids,n*sizeof(*ids));
        }
        if (sparse) {
            h->selected=1;
            return 0;
        }
    }
    struct loyal_offsets planes[2];
    uint32_t ids[16];
    for (unsigned r=0;r<2;r++) {
        if (out[r].valid!=1) return reject(h);
        memcpy(ids+8*r,out[r].ids,sizeof(out[r].ids));
    }
    if (loyal_cache_route_pair(h->cache,layer,ids,planes) || h->stop(h->ctx))
        return reject(h);
    if (h->trace && !pos) {
        fprintf(stderr,"route %d",layer);
        for (unsigned j=0;j<8;j++) fprintf(stderr," %u",ids[j]);
        fputc('\n',stderr);
    }
    for (unsigned r=0;r<2;r++) {
        memcpy(in[r].gate,planes[r].gate_up,sizeof(in[r].gate));
        memcpy(in[r].down,planes[r].down,sizeof(in[r].down));
    }
    h->selected=0;
    ++h->layer;
    return 0;
}
