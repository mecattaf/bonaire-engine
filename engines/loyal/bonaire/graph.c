/* SPDX-License-Identifier: GPL-3.0-only
 * One causal step lowered to the standalone Bonaire BNE API. See also
 * references/loyal_gpu/step.py for the independently dispatched HIP graph.
 */
#include "graph.h"
#include "layout.h"
#ifdef LOYAL_PAIR
#include "duo.h"
#ifdef LOYAL_TENTATIVE
#include "tentative.h"
#endif
#endif

uint64_t loyal_graph_bytes(enum loyal_buffer id, unsigned slots) {
    switch (id) {
    case LG_SHARED: return 1806824480;
    case LG_SMALL: return 58710536;
    case LG_HEAD: return 516505600;
    case LG_EXPERTS: return slots>=8 && slots<=1958 ? (uint64_t)slots*LOYAL_SLOT_BYTES : 0;
    case LG_STATE: return sizeof(struct loyal_graph_state);
#ifdef LOYAL_PAIR
    #ifdef LOYAL_TENTATIVE
    case LG_WORK: return 2u*DUO_STRIDE+loyal_tentative_bytes();
#else
    case LG_WORK: return 2u*DUO_STRIDE;
#endif
    case LG_READ: return 2u*sizeof(struct loyal_output);
    case LG_INPUT: return 2u*sizeof(struct loyal_input);
#else
    case LG_WORK: return sizeof(struct loyal_work);
    case LG_READ: return sizeof(struct loyal_output);
    case LG_INPUT: return sizeof(struct loyal_input);
#endif
    default: return 0;
    }
}

struct step {
    const struct loyal_graph *graph;
    int layer;
    unsigned pos;
    bnr_error *error;
};

static int checked(void *arg, const bne_call *call, bnr_error *e) {
    const struct loyal_graph *g=arg;
    int rc=loyal_bindings_validate(g->bindings,call,e);
    return rc ? rc : g->sink.emit(g->sink.userdata,call,e);
}

static int launch(struct step *s,const char *op,unsigned groups,const bne_arg *args,unsigned n) {
    const bne_kernel *k=loyal_bindings_find(s->graph->bindings,op);
    if (!k) return BNR_GATE_FAILED;
    return bne_call_emit((bne_sink){checked,(void *)s->graph},k,s->layer,s->pos,groups,
                          k->device.local[0],args,n,s->error);
}

#define TRY(expr) do { int rc_=(expr); if (rc_) return rc_; } while (0)
#define RUN(op,groups,...) do { \
    const bne_arg a_[]={__VA_ARGS__}; \
    TRY(launch(s,"loyal_" #op,(groups),a_,sizeof(a_)/sizeof(*a_))); \
} while (0)
#define PTR(id,off) bne_ptr((bne_ref){(id),(off)})
#define W(name) PTR(LG_WORK,offsetof(struct loyal_work,name))
#define I(name) PTR(LG_INPUT,offsetof(struct loyal_input,name))
#define R(name) PTR(LG_READ,offsetof(struct loyal_output,name))
#define S(name) PTR(LG_STATE,offsetof(struct loyal_graph_state,name))
#define U(v) bne_u32(v)
#define PARAM(id) PTR(LG_SMALL,tensor[s->layer][id].data)
#define MV(id,in,out) TRY(project(s,(id),W(in),sizeof(((struct loyal_work *)0)->in), \
                                  W(out),sizeof(((struct loyal_work *)0)->out)))

static int project_rows(struct step *s,enum tensor_id id,enum tensor_id next,bne_arg in,
                        size_t input,bne_arg out,size_t output,size_t extra) {
    unsigned width=shape[id].width,rows=shape[id].rows;
    unsigned q=tensor[s->layer][id].data, d=tensor[s->layer][id].scales;
    uint64_t count=(uint64_t)rows*width;
    if (!q || width*4!=input || rows*4!=output ||
        (in.value.ref.buffer==out.value.ref.buffer && in.value.ref.offset==out.value.ref.offset))
    {
        if (s->error) {
            s->error->status=BNR_GATE_FAILED;
            snprintf(s->error->message,sizeof(s->error->message),
                     "layer %d tensor %d shape %u x %u, buffers %zu and %zu, off %u",
                     s->layer,id,rows,width,input,output,q);
        }
        return BNR_GATE_FAILED;
    }
    /* Each output workgroup still owns one independent dot product.
     * Combining matrices is valid only for an exact ordered concatenation
     * of the published data and scale planes. Check both row counts. */
    if (next!=TENSOR_COUNT) {
        uint64_t end=q+count*(shape[id].u8 ? 1u : 2u);
        uint64_t scales=shape[id].u8 ? d+count/64 : 0;
        if (width!=2048 || shape[next].width!=width || shape[next].u8!=shape[id].u8 ||
            (uint64_t)shape[next].rows*4!=extra || !extra ||
            tensor[s->layer][next].data!=end || tensor[s->layer][next].scales!=scales)
            return BNR_GATE_FAILED;
        rows+=shape[next].rows;
        count=(uint64_t)rows*width;
    }
    if (shape[id].u8) {
        if (!d || q+count>loyal_graph_bytes(LG_SHARED,0) ||
            d+count/64>loyal_graph_bytes(LG_SHARED,0))
            return BNR_GATE_FAILED;
        RUN(u8_mv,rows,PTR(LG_SHARED,q),PTR(LG_SHARED,d),in,out,U(width));
    } else {
        if (d || q+count*2>loyal_graph_bytes(LG_SMALL,0)) return BNR_GATE_FAILED;
        RUN(bf16_mv,rows,PTR(LG_SMALL,q),in,out,U(width));
    }
    return 0;
}

static int project(struct step *s,enum tensor_id id,bne_arg in,size_t input,bne_arg out,size_t output) {
    return project_rows(s,id,TENSOR_COUNT,in,input,out,output,0);
}

#define WORK_BYTES(f) sizeof(((struct loyal_work *)0)->f)
#define PAIR(first,next,src,a,b) do { \
    _Static_assert(offsetof(struct loyal_work,a)+WORK_BYTES(a)==offsetof(struct loyal_work,b), \
                   "paired projection output gap or reversed order"); \
    TRY(project_rows(s,first,next,W(src),WORK_BYTES(src),W(a),WORK_BYTES(a),WORK_BYTES(b))); \
} while (0)

static int mix(struct step *s,int kind) {
    static const enum tensor_id ids[][4]={
        {ATTN_HYPER_CONNECTION_HC_NORM,ATTN_HYPER_CONNECTION_INPUT_MIX_WEIGHT_DOWN,
         ATTN_HYPER_CONNECTION_INPUT_MIX_WEIGHT_UP,ATTN_HYPER_CONNECTION_BLOCK_INJECT_WEIGHT},
        {MLP_HYPER_CONNECTION_HC_NORM,MLP_HYPER_CONNECTION_INPUT_MIX_WEIGHT_DOWN,
         MLP_HYPER_CONNECTION_INPUT_MIX_WEIGHT_UP,MLP_HYPER_CONNECTION_BLOCK_INJECT_WEIGHT},
        {HYPER_CONNECTION_MIXER_HC_NORM,HYPER_CONNECTION_MIXER_INPUT_MIX_WEIGHT_DOWN,
         HYPER_CONNECTION_MIXER_INPUT_MIX_WEIGHT_UP,TENSOR_COUNT}
    };
    const enum tensor_id *m=ids[kind];
    RUN(hc_norm,4,W(x),PARAM(m[0]),W(norm));
    MV(m[1],norm,low);
    RUN(hc_silu,1,W(low));
    MV(m[2],low,up);
    RUN(hc_blend,8,W(norm),W(up),W(h));
    if (kind!=2) MV(m[3],norm,inject);
    return 0;
}

static int lookup(struct step *s) {
    RUN(ple_row,16,I(packet),W(emb));
    PAIR(PLE_KEY_PROJ,PLE_VALUE_PROJ,emb,key,value);
    RUN(hc_norm,4,W(key),PARAM(PLE_NORM_KEY),W(kn));
    RUN(hc_norm,4,W(x),PARAM(PLE_NORM_QUERY),W(qn));
    RUN(ple_gate,4,W(kn),W(qn),W(value),W(pv));
    RUN(hc_norm,4,W(pv),PARAM(PLE_NORM_CONV),W(pz));
    RUN(conv,32,W(pz),PARAM(PLE_CONV1D),S(ple),U(s->pos%3*3+s->pos/3%3));
    RUN(ple_add,32,W(x),W(pv),W(pz));
    return 0;
}

static int recurrent(struct step *s) {
    int l=s->layer-s->layer/4;
    MV(LINEAR_ATTN_IN_PROJ_QKV,h,qkv);
    RUN(conv,32,W(qkv),PARAM(LINEAR_ATTN_CONV1D),S(conv[l]),U(s->pos%3));
    PAIR(LINEAR_ATTN_IN_PROJ_A,LINEAR_ATTN_IN_PROJ_B,h,a,b);
    MV(LINEAR_ATTN_IN_PROJ_Z,h,z);
    RUN(delta_params,32,W(qkv),W(a),W(b),PARAM(LINEAR_ATTN_DT_BIAS),PARAM(LINEAR_ATTN_A_LOG),W(params));
    RUN(delta_step,4096,W(qkv),W(params),S(delta[l]),W(y));
    RUN(delta_out,32,W(y),W(z),PARAM(LINEAR_ATTN_NORM));
    MV(LINEAR_ATTN_OUT_PROJ,y,attention);
    return 0;
}

static int attend(struct step *s) {
    int l=s->layer/4;
    MV(SELF_ATTN_Q_PROJ,h,qg);
    MV(SELF_ATTN_K_PROJ,h,k);
    MV(SELF_ATTN_V_PROJ,h,v);
    RUN(prepare_qkv,18,W(qg),W(k),W(v),PARAM(SELF_ATTN_Q_NORM),PARAM(SELF_ATTN_K_NORM),
        I(cs),W(q),S(k[l]),S(v[l]),U(s->pos));
    TRY(project(s,SELF_ATTN_INDEXER_INDEX_QK_PROJ,W(h),2048*4,R(qk),640*4));
    /* Before the first omitted group, ascending positions are already
     * known. Consume the projected key at the router fence instead. */
    unsigned n=s->pos+1;
    bne_arg selected=I(all);
    if (n>LOYAL_INDEX_MAX_IDS) {
        TRY(s->graph->boundary(s->graph->owner,LG_SELECT,s->layer,s->pos,s->error));
        n=LOYAL_INDEX_BUDGET+n%4;
        selected=I(ids);
    }
    RUN(index_score,16*n,W(q),S(k[l]),selected,W(scores),U(n));
    RUN(attn_part,16*((n+63)/64),W(scores),S(v[l]),selected,W(partial),U(n));
    RUN(attn_merge,16,W(partial),W(qg),W(y),U(n));
    MV(SELF_ATTN_O_PROJ,y,attention);
    return 0;
}

static int experts(struct step *s) {
    MV(MLP_GATE,h,router);
    RUN(router,1,W(router),R(ids),W(weights),R(valid));
    TRY(s->graph->boundary(s->graph->owner,LG_ROUTE,s->layer,s->pos,s->error));
    PAIR(MLP_SHARED_EXPERT_GATE_PROJ,MLP_SHARED_EXPERT_UP_PROJ,h,sg,su);
    RUN(shared_mul,2,W(sg),W(su),W(sh));
    MV(MLP_SHARED_EXPERT_DOWN_PROJ,sh,shared);
    MV(MLP_SHARED_EXPERT_GATE,h,scale);
    RUN(fwht,4,W(h),I(signs2048),W(rotated),U(4));
    bne_arg p=PTR(LG_EXPERTS,0);
    RUN(gate_up,8192,p,p,p,I(gate),I(lut),W(rotated),W(tmp));
    RUN(silu_fwht,8,W(tmp),I(signs512),W(hidden));
    RUN(down,16384,p,p,p,I(down),I(lut),W(hidden),W(rows));
    RUN(mix,8,W(rows),W(weights),W(routed));
    RUN(mlp_add,8,W(x),W(inject),W(shared),W(scale),W(routed));
    return 0;
}

int loyal_graph_emit(const struct loyal_graph *g,unsigned pos,bool head,bnr_error *error) {
    if (!g || !g->bindings || !g->sink.emit || !g->boundary || pos>=LOYAL_INDEX_CONTEXT)
        return BNR_GATE_FAILED;
    struct step step={g,-1,pos,error}, *s=&step;
    RUN(embed,2,I(codes),I(scale),W(x));
    for (s->layer=0;s->layer<40;s->layer++) {
        if (s->layer==1) TRY(lookup(s));
        TRY(mix(s,0));
        TRY(s->layer%4==3 ? attend(s) : recurrent(s));
        RUN(residual,32,W(x),W(inject),W(attention));
        TRY(mix(s,1));
        TRY(experts(s));
    }
    if (head) {
        TRY(mix(s,2));
        RUN(u8_mv,248320,PTR(LG_HEAD,7946240),PTR(LG_HEAD,0),W(h),R(logits),U(2048));
    }
    return g->boundary(g->owner,LG_FINISH,40,pos,error);
}
