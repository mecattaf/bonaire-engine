// SPDX-License-Identifier: GPL-3.0-only
#include "duo.h"
#include <stdlib.h>
#include <string.h>

/* The scalar lowering is the source of truth. Store one trace so changes
 * in that lowering cannot silently get out of step with the second row.
 * Only independent per-row scratch is rebased. State remains shared.
 * Every pair of dispatches issues in time order followed by the normal
 * flush/acquire dependency. Both rows are committed at one finish. */
enum { CALL_CAP = 1536, BOUNDARY_CAP = 51 };
struct stop_point {
    unsigned cursor;
    enum loyal_phase phase;
    int layer;
};
struct zip {
    const struct loyal_graph *graph;
    unsigned base, count, cursor, barriers, barrier;
    struct stop_point stops[BOUNDARY_CAP];
    bne_call first[CALL_CAP];
};

static int invalid(bnr_error *e, const char *why) {
    if (e) {
        *e = (bnr_error){.status=BNR_GATE_FAILED};
        snprintf(e->message,sizeof(e->message),"Pups paired graph: %s",why);
    }
    return BNR_GATE_FAILED;
}

static int record(void *ctx, const bne_call *c, bnr_error *e) {
    struct zip *z = ctx;
    if (z->count >= CALL_CAP || c->position != z->base || c->position_count != 1)
        return invalid(e,"unexpected scalar trace");
    z->first[z->count++] = *c;
    return 0;
}
static int mark(void *ctx, enum loyal_phase phase, int layer, unsigned pos, bnr_error *e) {
    struct zip *z = ctx;
    if (z->barriers >= BOUNDARY_CAP || pos != z->base)
        return invalid(e,"unexpected scalar boundary");
    z->stops[z->barriers++] = (struct stop_point){z->count, phase, layer};
    return 0;
}
static int join(void *ctx, enum loyal_phase phase, int layer, unsigned pos, bnr_error *e) {
    struct zip *z = ctx;
    if (pos != z->base+1 || z->barrier >= z->barriers)
        return invalid(e,"unexpected second boundary");
    const struct stop_point *s = &z->stops[z->barrier++];
    if (s->cursor != z->cursor || s->phase != phase || s->layer != layer)
        return invalid(e,"boundary mismatch");
    return z->graph->boundary(z->graph->owner,phase,layer,z->base,e);
}

static int checked(void *ctx, const bne_call *c, bnr_error *e) {
    const struct loyal_graph *g = ctx;
    int rc = loyal_bindings_validate(g->bindings,c,e);
    return rc ? rc : g->sink.emit(g->sink.userdata,c,e);
}

static int combine(void *ctx, const bne_call *right, bnr_error *e) {
    struct zip *z = ctx;
    if (z->cursor >= z->count || right->position != z->base+1 || right->position_count != 1)
        return invalid(e,"second row outside pair");
    const bne_call *a = &z->first[z->cursor++];
    bne_call b = *right;
    if (a->kernel != b.kernel || a->layer != b.layer || a->argument_count != b.argument_count)
        return invalid(e,"different dispatch order");
    for (unsigned j=0;j<b.argument_count;j++) {
        if (a->arguments[j].kind != b.arguments[j].kind) return invalid(e,"different ABI");
        if (b.arguments[j].kind != BNE_POINTER) continue;
        bne_ref *p = &b.arguments[j].value.ref;
        const bne_ref q = a->arguments[j].value.ref;
        if (q.buffer != p->buffer) return invalid(e,"different planes");
        uint64_t stride=0,bytes=0;
        switch (p->buffer) {
        case LG_WORK: stride=DUO_STRIDE; bytes=sizeof(struct loyal_work); break;
        case LG_INPUT: stride=bytes=sizeof(struct loyal_input); break;
        case LG_READ: stride=bytes=sizeof(struct loyal_output); break;
        default: break; /* select K/V offsets and shared weights as emitted */
        }
        if (stride) {
            if (p->offset != q.offset || p->offset >= bytes)
                return invalid(e,"invalid scratch reference");
            p->offset += stride;
        }
    }
    const struct loyal_graph *g=z->graph;
    if (!strcmp(a->kernel->symbol,"loyal_u8_mv") && a->argument_count==5 &&
        a->arguments[4].value.u32==2048 && b.arguments[4].value.u32==2048) {
        const bne_kernel *k=loyal_bindings_find(g->bindings,"loyal_u8_pair");
        const bne_arg *x=a->arguments, *y=b.arguments;
        if (!k || a->groups[0] != b.groups[0] ||
            x[0].value.ref.offset != y[0].value.ref.offset ||
            x[1].value.ref.offset != y[1].value.ref.offset ||
            (x[2].value.ref.offset & 15u) || (y[2].value.ref.offset & 15u))
            return invalid(e,"different projection or misaligned input");
        const bne_arg args[]={x[0],x[1],x[2],y[2],x[3],y[3]};
        return bne_call_emit_range((bne_sink){checked,(void *)g},k,a->layer,z->base,2,
                                   a->groups[0],k->device.local[0],args,6,e);
    }
    int rc=g->sink.emit(g->sink.userdata,a,e);
    return rc ? rc : checked((void *)g,&b,e);
}

int loyal_duo_emit(const struct loyal_graph *g, unsigned pos, bool head, bnr_error *e) {
    if (!g || !g->bindings || !g->boundary || !g->sink.emit || !loyal_duo_fits(pos))
        return invalid(e,"invalid pair or sparse-index transition");
    struct zip *z = malloc(sizeof(*z));
    if (!z) return BNR_INFRA;
    z->graph=g;
    z->base=pos;
    z->count=z->cursor=z->barriers=z->barrier=0;
    struct loyal_graph first={g->bindings,{record,z},mark,z};
    struct loyal_graph second={g->bindings,{combine,z},join,z};
    int rc=loyal_graph_emit(&first,pos,head,e);
    if (!rc) rc=loyal_graph_emit(&second,pos+1,head,e);
    if (!rc && (z->cursor!=z->count || z->barriers!=z->barrier))
        rc=invalid(e,"incomplete pair");
    free(z);
    return rc;
}
