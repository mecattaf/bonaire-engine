/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef BONAIRE_LOYAL_GRAPH_H
#define BONAIRE_LOYAL_GRAPH_H
#include "bindings.h"
#include "index.h"
#include "cache.h"

enum loyal_buffer {
    LG_SHARED=1, LG_SMALL, LG_HEAD, LG_EXPERTS, LG_STATE, LG_WORK, LG_READ, LG_INPUT,
    LG_LAST=LG_INPUT
};

/* Dedicated GTT write-combined and readback objects. Never alias EOP
 * timestamps with model data. The CPU writes LG_INPUT only between fences. */
struct loyal_input {
    uint16_t scale[16];
    uint8_t codes[2048], packet[16*32];
    float cs[64];
    uint32_t gate[8][4], down[8][4];
    uint16_t ids[2056], all[2056];
    float signs512[512], signs2048[2048], lut[4*81*4];
};
struct loyal_output {
    float qk[640];
    uint32_t ids[8], valid, padding[3];
    float logits[248320];
};
struct loyal_graph_state {
    float conv[30][3][8192], delta[30][32][128][128], ple[9][8192];
    uint16_t k[10][LOYAL_INDEX_CONTEXT][512], v[10][LOYAL_INDEX_CONTEXT][512];
};
struct loyal_work {
    float x[8192], h[2048], norm[8192], low[256], up[8192], inject[4];
    float emb[2048], key[8192], value[2048], kn[8192], qn[8192], pv[8192], pz[8192];
    float qkv[8192], a[32], b[32], z[4096], params[64], y[4096], attention[2048];
    float qg[8192], k[512], v[512], q[4096];
    float scores[16*LOYAL_INDEX_MAX_IDS], partial[16*((LOYAL_INDEX_MAX_IDS+63)/64)*260];
    float router[256], weights[8], sg[512], su[512], sh[512], shared[2048], scale[1], pad[3];
    float rotated[2048], tmp[8*1024], hidden[8*512], rows[8*2048], routed[2048];
};

enum loyal_phase { LG_SELECT, LG_ROUTE, LG_FINISH };
/* The owner must close, submit and wait for every preceding dispatch
 * before writing inputs. SELECT supplies sparse positions. ROUTE fills
 * both plane tables and also updates index history on early full layers.
 * FINISH commits only after the final successful wait. */
typedef int (*loyal_boundary)(void *ctx, enum loyal_phase phase, int layer,
                              unsigned pos, bnr_error *error);
struct loyal_graph {
    const loyal_bindings *bindings;
    bne_sink sink;
    loyal_boundary boundary;
    void *owner;
};
uint64_t loyal_graph_bytes(enum loyal_buffer id, unsigned slots);
int loyal_graph_emit(const struct loyal_graph *graph, unsigned position, bool head,
                     bnr_error *error);
#endif
