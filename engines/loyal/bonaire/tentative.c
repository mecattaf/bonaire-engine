/* SPDX-License-Identifier: GPL-3.0-only
 * One speculative successor. Keep the 40-layer order from duo.c. As in
 * Garlic 6b7dee7 shaders/q27.cl, save the speculative inputs and reapply
 * only the accepted recurrence. Pups retains its own full FP32 state. */
#include "tentative.h"
#include <stddef.h>
#include <string.h>

struct journal {
    float raw[31][8192]; /* 30 ordinary rings, then the dilated PLE ring */
    float qkv[30][8192];
    float params[30][64];
};
_Static_assert(sizeof(struct journal) == 2006528, "audit probe scratch and owner budget");
_Static_assert(DUO_STRIDE % 16 == 0, "aligned journal");
uint64_t loyal_tentative_bytes(void) { return sizeof(struct journal); }

#define J(field) bne_ptr((bne_ref){LG_WORK, 2u*DUO_STRIDE + offsetof(struct journal,field)})
#define S(field) bne_ptr((bne_ref){LG_STATE, offsetof(struct loyal_graph_state,field)})
#define W(field) bne_ptr((bne_ref){LG_WORK, DUO_STRIDE + offsetof(struct loyal_work,field)})

struct probe {
    const struct loyal_graph *graph;
    unsigned first;
    uint32_t conv, delta;
};

static int fail(bnr_error *e) {
    if (e) {
        *e = (bnr_error){.status=BNR_GATE_FAILED};
        snprintf(e->message,sizeof(e->message),"Invalid Pups tentative journal or dispatch");
    }
    return BNR_GATE_FAILED;
}

static int checked(void *ctx, const bne_call *c, bnr_error *e) {
    const struct loyal_graph *g = ctx;
    int rc = loyal_bindings_validate(g->bindings,c,e);
    return rc ? rc : g->sink.emit(g->sink.userdata,c,e);
}

static int issue(const struct loyal_graph *g, const char *name, int layer, unsigned pos,
                 unsigned groups, const bne_arg *args, unsigned count, bnr_error *e) {
    const bne_kernel *k = loyal_bindings_find(g->bindings,name);
    if (!k) return fail(e);
    return bne_call_emit((bne_sink){checked,(void *)g},k,layer,pos,groups,
                         k->device.local[0],args,count,e);
}

static bool ptr(bne_arg a, bne_arg b) {
    return a.kind == BNE_POINTER && a.value.ref.buffer == b.value.ref.buffer &&
           a.value.ref.offset == b.value.ref.offset;
}

static unsigned slot(unsigned index, unsigned pos) {
    return index == 30 ? pos%3*3 + pos/3%3 : pos%3;
}

static int replace(void *ctx, const bne_call *c, bnr_error *e) {
    struct probe *p = ctx;
    const struct loyal_graph *g = p->graph;
    bool conv = !strcmp(c->kernel->symbol,"loyal_conv");
    bool delta = !strcmp(c->kernel->symbol,"loyal_delta_step");
    if (c->position == p->first || (!conv && !delta))
        return g->sink.emit(g->sink.userdata,c,e);
    int layer = c->layer;
    if (layer < 0 || layer >= 40 || layer%4 == 3 || c->position != p->first+1 ||
        c->position_count != 1 || c->argument_count != 4)
        return fail(e);
    unsigned i = (unsigned)(layer-layer/4);
    const bne_arg *a = c->arguments;
    if (conv) {
        bool ple = layer == 1 && ptr(a[2],S(ple));
        if (ple) i = 30;
        if ((p->conv & (1u<<i)) || c->groups[0] != 32 ||
            !ptr(a[0],ple ? W(pz) : W(qkv)) || !ptr(a[2],ple ? S(ple) : S(conv[i])) ||
            a[3].kind != BNE_U32 || a[3].value.u32 != slot(i,c->position))
            return fail(e);
        p->conv |= 1u<<i;
        const bne_arg args[] = {a[0],a[1],a[2],J(raw[i]),a[3]};
        return issue(g,"loyal_conv_probe",layer,c->position,32,args,5,e);
    }
    if ((p->delta & (1u<<i)) || !(p->conv & (1u<<i)) || c->groups[0] != 4096 ||
        !ptr(a[0],W(qkv)) || !ptr(a[1],W(params)) || !ptr(a[2],S(delta[i])) || !ptr(a[3],W(y)))
        return fail(e);
    p->delta |= 1u<<i;
    const bne_arg args[] = {a[0],a[1],a[2],a[3],J(qkv[i]),J(params[i])};
    return issue(g,"loyal_delta_probe",layer,c->position,4096,args,6,e);
}

static int boundary(void *ctx, enum loyal_phase phase, int layer, unsigned pos, bnr_error *e) {
    struct probe *p = ctx;
    if (phase == LG_FINISH && (p->conv != 0x7fffffffu || p->delta != 0x3fffffffu))
        return fail(e);
    return p->graph->boundary(p->graph->owner,phase,layer,pos,e);
}

static bool valid(const struct loyal_graph *g, unsigned pos) {
    return g && g->bindings && g->sink.emit && loyal_duo_fits(pos) &&
           loyal_graph_bytes(LG_WORK,0) == 2u*DUO_STRIDE + sizeof(struct journal);
}

int loyal_tentative_emit(const struct loyal_graph *g, unsigned first_pos, bnr_error *e) {
    if (!valid(g,first_pos) || !g->boundary) return fail(e);
    struct probe p = {.graph=g, .first=first_pos};
    struct loyal_graph probe = {g->bindings,{replace,&p},boundary,&p};
    return loyal_duo_emit(&probe,first_pos,true,e);
}

int loyal_tentative_commit(const struct loyal_graph *g, unsigned first_pos, bnr_error *e) {
    if (!valid(g,first_pos)) return fail(e);
    unsigned pos = first_pos+1;
    for (unsigned i = 0; i < 31; ++i) {
        int layer = i == 30 ? 1 : (int)(i+i/3);
        unsigned j = slot(i,pos);
        const bne_arg args[] = {J(raw[i]), i == 30 ? S(ple[j]) : S(conv[i][j])};
        int rc = issue(g,"loyal_conv_commit",layer,pos,32,args,2,e);
        if (rc) return rc;
    }
    for (unsigned i = 0; i < 30; ++i) {
        /* Reuse the normal compiled recurrence and keep its disposable
         * output in row 1 scratch. Neither set of logits is overwritten. */
        const bne_arg args[] = {J(qkv[i]),J(params[i]),S(delta[i]),W(y)};
        int rc = issue(g,"loyal_delta_step",(int)(i+i/3),pos,4096,args,4,e);
        if (rc) return rc;
    }
    return 0;
}
