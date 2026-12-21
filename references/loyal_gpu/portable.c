/* SPDX-License-Identifier: GPL-3.0-only
 * Numeric host-graph lab. Use the mock solely for PKRN metadata. Send
 * portable symbols, typed buffer offsets and counts to the HIP test sink.
 * No PM4 or console executable bytes cross this boundary.
 */
#include "host.h"
#include "bonaire_mock.h"
#include <stdlib.h>
#include <string.h>

#define API __attribute__((visibility("default")))
typedef int (*dispatch_fn)(const char *,unsigned,unsigned,unsigned,const uint32_t *,const uint64_t *);
typedef int (*drain_fn)(void);
struct lab {
    struct loyal_host *host;
    bnr_device *mock;
    loyal_bindings *bindings;
    struct loyal_input *input;
    struct loyal_output *output;
    dispatch_fn dispatch;
    drain_fn wait;
    uint32_t routes[40][8];
};
static int running(void *ctx) { (void)ctx; return 0; }
static int send_call(void *arg,const bne_call *call,bnr_error *e) {
    (void)e;
    struct lab *lab=arg;
    uint32_t buffers[BNE_MAX_ARGS]={0};
    uint64_t values[BNE_MAX_ARGS]={0};
    for (unsigned j=0;j<call->argument_count;j++) {
        const bne_arg *a=call->arguments+j;
        if (a->kind==BNE_POINTER) {
            buffers[j]=a->value.ref.buffer;
            values[j]=a->value.ref.offset;
        } else if (a->kind==BNE_U32) values[j]=a->value.u32;
        else return BNR_UNSUPPORTED;
    }
    return lab->dispatch(call->kernel->symbol,call->groups[0],call->local[0],call->argument_count,
                         buffers,values);
}
static int boundary(void *arg,enum loyal_phase phase,int layer,unsigned pos,bnr_error *e) {
    (void)e;
    struct lab *lab=arg;
    if (lab->wait()) return BNR_INFRA;
    if (phase==LG_ROUTE) memcpy(lab->routes[layer],lab->output->ids,32);
    return loyal_host_after_wait(lab->host,phase,layer,pos,lab->output,lab->input);
}
API uint64_t portable_bytes(unsigned id,unsigned slots) { return loyal_graph_bytes(id,slots); }
API int portable_close(struct lab *lab) {
    if (!lab) return 0;
    bnr_error e={0};
    if (lab->wait()) return -1;
    loyal_host_close(lab->host);
    if (loyal_bindings_destroy(lab->bindings,&e) ||
        (lab->mock && bnr_device_close(lab->mock,&e))) return -1;
    free(lab);
    return 0;
}
API struct lab *portable_open(const char *kernel_dir,const char *prepared,const uint8_t *small,
                              void *mapped,unsigned slots,void *host,size_t host_bytes,
                              void *input,void *output,dispatch_fn dispatch,drain_fn wait) {
    struct lab *lab=calloc(1,sizeof(*lab));
    if (!lab) return NULL;
    lab->dispatch=dispatch;
    lab->wait=wait;
    lab->input=input;
    lab->output=output;
    bnr_error e={0};
    bnr_gate gate={.expected_gtt_bytes=UINT64_C(1900544)*4096,.memtotal_bytes=UINT64_C(8)<<30,
        .os_reserve_bytes=UINT64_C(432)<<20,.package_bytes=1048576,.lease_check=running};
    struct loyal_mapping spans[8];
    size_t count=0;
    if (slots<8 || slots>1958) goto fail;
    for (unsigned i=0;i<slots;i+=256) {
        spans[count++]=(struct loyal_mapping){(uint8_t*)mapped+i*LOYAL_SLOT_BYTES,
                                              slots-i>256?256:slots-i};
    }
    if (bnr_mock_open(NULL,&gate,&lab->mock,&e) ||
        loyal_bindings_create(lab->mock,kernel_dir,&lab->bindings,&e)) goto fail;
    lab->host=loyal_host_open(prepared,small,loyal_graph_bytes(LG_SMALL,slots),spans,count,
                              host,host_bytes,LOYAL_IO_RANDOM,running,NULL);
    if (lab->host) return lab;
fail:
    portable_close(lab);
    return NULL;
}
API int portable_step(struct lab *lab,unsigned pos,unsigned token,uint32_t *routes,float *logits,
                      uint64_t *counters) {
    bnr_error e={0};
    struct loyal_graph graph={lab->bindings,{send_call,lab},boundary,lab};
    if (loyal_host_begin(lab->host,pos,token,lab->input)) return BNR_GATE_FAILED;
    if (loyal_graph_emit(&graph,pos,logits!=NULL,&e)) {
        loyal_host_poison(lab->host);
        return BNR_GATE_FAILED;
    }
    memcpy(routes,lab->routes,sizeof(lab->routes));
    if (logits) memcpy(logits,lab->output->logits,sizeof(lab->output->logits));
    counters[0]=loyal_host_expert_bytes(lab->host);
    counters[1]=loyal_host_page_bytes(lab->host);
    return 0;
}

API int portable_age32(struct lab *lab) {
    return loyal_host_age32(lab->host);
}
API int portable_counts(struct lab *lab, uint64_t *out) {
    const struct loyal_transfers *t=loyal_host_transfers(lab->host);
    if (!t) return -1;
    out[0]=t->routes;
    out[1]=t->file;
    out[2]=t->gpu_hit;
    out[3]=t->host_hit;
    out[4]=t->gpu_writes;
    out[5]=t->gpu_reads;
    return 0;
}
