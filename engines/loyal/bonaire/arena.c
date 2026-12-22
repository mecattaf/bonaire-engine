/* SPDX-License-Identifier: GPL-3.0-only */
#include "arena.h"
#include <string.h>

#define MIB (UINT64_C(1)<<20)
#define CHECK(x) do {int rc_=(x); if (rc_) return rc_;} while (0)
static uint64_t page(uint64_t bytes) { return (bytes+4095)&~UINT64_C(4095); }

/* Consecutive 256-slot blocks keep every physical expert page-aligned at
 * the split, without a gap in its shader-visible 850,688-byte stride. */
static int allocate(struct loyal_arena *a,bnr_device *d,unsigned slots,enum loyal_buffer id,
                    bne_policy_fn policy,void *ctx,
                    bnr_error *e) {
    bne_buffer *b=&a->buffers[id-1];
    b->id=id;
    b->bytes=loyal_graph_bytes(id,slots);
    if (!b->bytes) return BNR_GATE_FAILED;
    uint64_t total=page(b->bytes);
    uint64_t chunk=id==LG_EXPERTS ? 256*LOYAL_SLOT_BYTES : 256*MIB;
    if (total>chunk)
        CHECK(bnr_va_span_alloc(d,total,4096,&b->span,e));
    a->first[id-1]=a->count;
    for (uint64_t off=0;off<total;) {
        if (a->count>=LG_BO_MAX-2) return BNR_GATE_FAILED;
        uint64_t bytes=total-off<chunk?total-off:chunk;
        enum bnr_domain domain=BNR_GTT_USWC;
        enum bnr_usage usage=BNR_WEIGHTS;
        if (id==LG_SHARED && off<896*MIB) {
            domain=BNR_VRAM;
            if (off+bytes>896*MIB) bytes=896*MIB-off;
        }
        if (id==LG_STATE) usage=BNR_STATE;
        if (id==LG_WORK || id==LG_INPUT) usage=BNR_WORKSPACE;
        if (id==LG_READ) { usage=BNR_READBACK; domain=BNR_GTT_CACHED; }
        /* Some kernels retain idle TTM pages. Check before each bounded
         * allocation, rather than double-counting or assuming pool reuse. */
        if (!bnr_device_caps(d)->mock) {
            bne_submission_policy admission={0};
            CHECK(policy(ctx,&admission,e));
            if (admission.level) return BNR_GOVERNOR_STOP;
        }
        bnr_bo **bo=&a->resources[a->count];
        if (b->span)
            CHECK(bnr_bo_alloc_in_span(b->span,off,bytes,4096,domain,usage,bo,e));
        else {
            CHECK(bnr_bo_alloc(d,bytes,4096,domain,usage,bo,e));
            b->bo=*bo;
        }
        a->count++;
        if (domain==BNR_VRAM) a->vram_bytes+=bytes;
        else a->gtt_bytes+=bytes;
        size_t part=a->parts[id-1]++;
        if (id==LG_EXPERTS) {
            if (part>=LG_PARTS_MAX || off%LOYAL_SLOT_BYTES) return BNR_GATE_FAILED;
            a->experts[part]=(struct loyal_mapping){(*bo)->cpu,bytes/LOYAL_SLOT_BYTES};
        }
        if (usage==BNR_STATE || usage==BNR_READBACK || usage==BNR_WORKSPACE) {
            CHECK(bnr_bo_cpu_write_begin(*bo,e));
            memset((*bo)->cpu,0,bytes);
        }
        off+=bytes;
    }
    return 0;
}

int loyal_arena_open(struct loyal_arena *a,bnr_device *d,const loyal_bindings *bindings,
                     unsigned slots,bne_policy_fn policy,void *ctx,bnr_error *e) {
    if (!a || !d || !bindings || !policy || !loyal_graph_bytes(LG_EXPERTS,slots) ||
        !loyal_bindings_code(bindings)) return BNR_GATE_FAILED;
    memset(a,0,sizeof(*a));
    a->resources[a->count++]=loyal_bindings_code(bindings);
    a->gtt_bytes=a->resources[0]->size;
    for (unsigned id=LG_SHARED;id<=LG_LAST;id++)
        CHECK(allocate(a,d,slots,id,policy,ctx,e));
    struct loyal_input *input=a->buffers[LG_INPUT-1].bo->cpu;
    for (unsigned j=0;j<LOYAL_INDEX_MAX_IDS;j++) input->all[j]=j;
    bnr_cpu_write_complete();
    bnr_bo *args=NULL,*end=NULL;
    CHECK(bnr_bo_alloc(d,16384,4096,BNR_GTT_USWC,BNR_KERNARGS,&args,e));
    a->resources[a->count++]=args;
    CHECK(bnr_bo_alloc(d,4096,4096,BNR_GTT_CACHED,BNR_READBACK,&end,e));
    a->resources[a->count++]=end;
    a->gtt_bytes+=args->size+end->size;
    return bne_executor_init(&a->executor,d,(bne_buffer_table){a->buffers,LG_LAST},
                             args,end,a->resources,a->count,a->ib,sizeof(a->ib)/sizeof(a->ib[0]),policy,ctx,e);
}

int loyal_arena_close(struct loyal_arena *a,bnr_error *e) {
    if (!a || a->executor.fence.private_data || a->executor.active) return BNR_GATE_FAILED;
    while (a->count>1) {
        CHECK(bnr_bo_free(a->resources[a->count-1],e));
        a->resources[--a->count]=NULL;
    }
    for (unsigned i=0;i<LG_LAST;i++) if (a->buffers[i].span) {
        CHECK(bnr_va_span_free(a->buffers[i].span,e));
        a->buffers[i].span=NULL;
    }
    memset(a,0,sizeof(*a));
    return 0;
}
