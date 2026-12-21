/* SPDX-License-Identifier: GPL-3.0-only
 * The driver double cannot execute shaders. Synthetic route/index data and
 * costs here are solely for verifying ownership and argument contracts.
 */
#include "arena.h"
#include "bonaire_mock.h"
#include "stream.h"
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define CHECK(expr) do { if (!(expr)) { fprintf(stderr,"line %d: %s (%s)\n",__LINE__,#expr,e.message); return 1; } } while (0)
#define MIB (UINT64_C(1)<<20)
struct fixture {
    bool full,stop,head;
    unsigned routes,selects,calls,finish,submits,seen;
    bnr_device *dev;
    struct loyal_arena arena;
    bne_stream stream;
    struct loyal_cache *cache;
};
static int policy(void *ctx,bne_submission_policy *p,bnr_error *e) {
    (void)e;
    *p=(bne_submission_policy){0,64,0};
    return ((struct fixture *)ctx)->stop ? BNR_GOVERNOR_STOP : 0;
}
static int lease(void *ctx) { return ((struct fixture *)ctx)->stop; }
static int fake_cost(void *ctx,const bne_call *call,uint64_t *ns,bnr_error *e) {
    (void)call;(void)e;
    if (!bnr_device_caps(((struct fixture *)ctx)->dev)->mock) return BNR_UNSUPPORTED;
    *ns=1000;
    return 0;
}
static int fake_read(void *ctx,uint32_t id,void *dst) {
    (void)ctx;
    memset(dst,0,LOYAL_SLOT_BYTES);
    memcpy(dst,&id,4);
    return 0;
}
static int emit(void *ctx,const bne_call *call,bnr_error *e) {
    struct fixture *f=ctx;
    f->calls++;
    if (f->stop) return BNR_GOVERNOR_STOP;
    for (unsigned j=0;j<call->argument_count;j++) if (call->arguments[j].kind==BNE_POINTER) {
        bne_ref r=call->arguments[j].value.ref;
        if (r.buffer>LG_LAST || r.offset>=loyal_graph_bytes(r.buffer,1958)) return BNR_GATE_FAILED;
        f->seen|=1u<<r.buffer;
    }
    if (!f->full) return 0;
    if (!f->stream.current_calls) {
        const bne_cost_profile cost={
            "0000000000000000000000000000000000000000000000000000000000000000",fake_cost,f,100};
        bne_stream_options opts={500000000,1000000000,0,0};
        int rc=bne_stream_init(&f->stream,&f->arena.executor,&cost,&opts,false,e);
        if (rc) return rc;
    }
    return bne_stream_emit(&f->stream,call,e);
}
static int boundary(void *ctx,enum loyal_phase phase,int layer,unsigned pos,bnr_error *e) {
    struct fixture *f=ctx;
    if (phase==LG_SELECT) f->selects++;
    if (phase==LG_ROUTE) {
        if (layer!=(int)f->routes++) return BNR_GATE_FAILED;
    }
    if (phase==LG_FINISH) f->finish++;
    if (!f->full) return 0;
    f->stream.options.completed_tokens=phase==LG_FINISH;
    int rc=bne_stream_finish(&f->stream,e);
    if (rc) return rc;
    f->submits+=f->stream.stats.submissions;
    if (f->arena.executor.fence.private_data || f->arena.executor.active) return BNR_GATE_FAILED;
    struct loyal_input *in=f->arena.buffers[LG_INPUT-1].bo->cpu;
    rc=bnr_bo_cpu_write_begin(f->arena.buffers[LG_INPUT-1].bo,e);
    if (rc) return rc;
    if (phase==LG_ROUTE) {
        uint32_t ids[8];
        for (unsigned j=0;j<8;j++) ids[j]=(pos+31*j)%256;
        for (size_t j=0;j<f->arena.parts[LG_EXPERTS-1];j++) {
            rc=bnr_bo_cpu_write_begin(f->arena.resources[f->arena.first[LG_EXPERTS-1]+j],e);
            if (rc) return rc;
        }
        if (loyal_cache_route(f->cache,layer,ids,in->gate,in->down)) return BNR_GATE_FAILED;
        for (int j=0;j<8;j++) {
            unsigned off=in->gate[j][0],slot=off/LOYAL_SLOT_BYTES;
            if (slot>=1958 || off%LOYAL_SLOT_BYTES) return BNR_GATE_FAILED;
            const uint8_t *base=f->arena.experts[slot/256].base;
            uint32_t got;
            memcpy(&got,base+slot%256*LOYAL_SLOT_BYTES,4);
            if (got!=256*(unsigned)layer+ids[j]) return BNR_GATE_FAILED;
        }
    }
    if (phase==LG_SELECT) {
        unsigned n=LOYAL_INDEX_BUDGET+(pos+1)%4;
        for (unsigned i=0;i<n;i++) in->ids[i]=pos+1-n+i;
    }
    bnr_cpu_write_complete();
    return 0;
}
int main(int argc,char **argv) {
    bnr_error e={0};
    struct fixture f={0};
    CHECK(argc==2 || (argc==3 && !strcmp(argv[2],"--full")));
    f.full=argc==3;
    bnr_caps caps={.pci_id=0x9923,.gfx_major=7,.gfx_minor=2,.active_cu=16,
        .gtt_total=3623415808ull,.vram_total=1055588352,.visible_vram=1055588352,
        .timestamp_khz=100000,.ib_start_alignment=256,.ib_size_alignment=32};
    bnr_gate gate={.expected_gtt_bytes=caps.gtt_total,.memtotal_bytes=7260979200ull,
        .os_reserve_bytes=432*MIB,.lease_check=lease,.lease_userdata=&f,.placement_aware=true,
        .gtt_package_bytes=caps.gtt_total,.vram_package_bytes=896*MIB,.vram_reserve_bytes=64*MIB,
        .host_package_bytes=3000*MIB};
    gate.package_bytes=gate.gtt_package_bytes+gate.vram_package_bytes+gate.host_package_bytes;
    CHECK(!bnr_mock_open(&caps,&gate,&f.dev,&e));
    loyal_bindings *b=NULL;
    CHECK(!loyal_bindings_create(f.dev,argv[1],&b,&e));
    struct loyal_graph graph={b,{emit,&f},boundary,&f};
    CHECK(loyal_graph_emit(&graph,16384,true,&e)==BNR_GATE_FAILED);
    CHECK(!f.calls);
    f.stop=true;
    CHECK(loyal_graph_emit(&graph,0,true,&e)==BNR_GOVERNOR_STOP);
    f.stop=false;
    if (f.full) {
        CHECK(!loyal_arena_open(&f.arena,f.dev,b,1958,policy,&f,&e));
        CHECK(f.arena.vram_bytes==896*MIB && f.arena.gtt_bytes+65536<=caps.gtt_total);
        CHECK(f.arena.parts[LG_EXPERTS-1]==8);
        f.cache=loyal_cache_create_spans(f.arena.experts,8,NULL,0,fake_read,NULL,&f);
        CHECK(f.cache);
    }
    const unsigned positions[]={0,1,3,2047,2048,2049,2050,2051,2052,2053,2054,16383};
    for (size_t j=0;j<sizeof(positions)/sizeof(*positions);j++) {
        unsigned p=positions[j];
        f.routes=f.selects=f.finish=f.calls=f.submits=f.seen=0;
        f.head=j!=1;
        CHECK(!loyal_graph_emit(&graph,p,f.head,&e));
        CHECK(f.routes==40 && f.selects==(p>=2051 ? 10u : 0u) && f.finish==1);
        CHECK(f.seen==((2u<<LG_LAST)-2u-(f.head?0u:1u<<LG_HEAD)));
        CHECK(!f.full || f.submits==f.routes+f.selects+1);
        printf("{\"position\":%u,\"head\":%u,\"calls\":%u,\"routes\":%u,\"index_fences\":%u,"
               "\"mock_submissions\":%u,\"gtt_bytes\":%" PRIu64 ",\"vram_bytes\":%" PRIu64
               ",\"gpu_execution\":false,\"console_qualified\":false}\n",p,f.head,f.calls,
               f.routes,f.selects,f.submits,f.arena.gtt_bytes,f.arena.vram_bytes);
    }
    loyal_cache_destroy(f.cache);
    CHECK(!loyal_arena_close(&f.arena,&e));
    CHECK(!loyal_bindings_destroy(b,&e));
    bnr_mock_stats stats;
    CHECK(!bnr_mock_get_stats(f.dev,&stats) && !stats.live_bos && !stats.live_vas &&
          !stats.live_cpu_maps && !stats.live_gpu_maps);
    CHECK(!bnr_device_close(f.dev,&e));
    return 0;
}
