/* SPDX-License-Identifier: GPL-3.0-only
 * Exact chained-add inputs and schedule from Garlic e8263d9
 * chat/engine.c GPU self-test; re-expressed with BOs and separate GPU VAs.
 */
#include "selftest.h"
#include <stdio.h>
#include <string.h>
#include <inttypes.h>
enum { ELEMENTS=16384, COUNT=5 };
static void args(void *p,uint64_t a,uint64_t b,uint32_t n){memset(p,0,64);memcpy(p,&a,8);memcpy((char*)p+8,&b,8);memcpy((char*)p+16,&n,4);}
static int execute(bnr_device *d,bnr_pm4 *ib,bnr_bo **resources,bnr_error *e){
    bnr_fence f={0};int rc=bnr_submit(d,ib,resources,COUNT,0,UINT64_C(10000000),&f,e);
    if(rc)return rc;
    rc=bnr_wait(d,&f,UINT64_C(2000000000),e);
    if(rc){ /* release only if a signaled fence established completion */
        if(f.complete){bnr_error release_error={0};int release=bnr_fence_release(d,&f,&release_error);
            if(release)fprintf(stderr,"fence release after error: %s\n",release_error.message);}
        return rc;
    }
    return bnr_fence_release(d,&f,e);
}
int bnr_selftest_run(bnr_device *d,const bnr_bundle *bundle,bnr_selftest_result *result,bnr_error *e){
    memset(result,0,sizeof(*result));
    bnr_bo *bo[COUNT]={0};
    const uint64_t sizes[COUNT]={bundle->text_bytes,ELEMENTS*4,ELEMENTS*4,256,4096};
    const enum bnr_usage uses[COUNT]={BNR_CODE,BNR_WORKSPACE,BNR_WORKSPACE,BNR_KERNARGS,BNR_READBACK};
    int rc=0;
    for(unsigned i=0;i<COUNT;++i){rc=bnr_bo_alloc(d,sizes[i],4096,i==4?BNR_GTT_CACHED:BNR_GTT_USWC,uses[i],&bo[i],e);if(rc)goto cleanup;}
    memcpy(bo[0]->cpu,bundle->text,bundle->text_bytes);
    result->addresses_differ=true;
    for(unsigned i=0;i<COUNT;++i)if((uint64_t)(uintptr_t)bo[i]->cpu==bo[i]->gpu_va)result->addresses_differ=false;
    if(!result->addresses_differ){rc=20;snprintf(e->message,sizeof(e->message),"selftest requires deliberately distinct CPU and GPU addresses");goto cleanup;}
    float *a=bo[1]->cpu,*b=bo[2]->cpu;
    for(unsigned i=0;i<ELEMENTS;++i){a[i]=0.5f*i;b[i]=1.0f+(i&7);}
    args(bo[3]->cpu,bo[1]->gpu_va,bo[2]->gpu_va,ELEMENTS);
    args((char*)bo[3]->cpu+64,bo[2]->gpu_va,bo[1]->gpu_va,ELEMENTS);
    uint32_t local[3]={256,1,1},groups[3]={64,1,1},words[4096];bnr_kernel add,copy;
    rc=bnr_bundle_kernel(bundle,"add",bo[0]->gpu_va,20,local,&add,e);if(rc)goto cleanup;
    rc=bnr_bundle_kernel(bundle,"copy_f32",bo[0]->gpu_va,20,local,&copy,e);if(rc)goto cleanup;
    bnr_pm4 ib;bnr_pm4_init(&ib,words,4096);
    rc=bnr_pm4_begin(&ib,bo[4]->gpu_va,e);if(rc)goto cleanup;
    for(unsigned i=0;i<3;++i){rc=bnr_pm4_dispatch(&ib,&add,bo[3]->gpu_va+(i==1?64:0),groups,e);if(rc)goto cleanup;}
    rc=bnr_pm4_finish(&ib,bo[4]->gpu_va+8,bo[4]->gpu_va+16,1,e);if(rc)goto cleanup;
    bnr_cpu_write_complete();rc=execute(d,&ib,bo,e);if(rc)goto cleanup;bnr_cpu_read_begin();
    for(unsigned i=0;i<ELEMENTS;++i){float a0=0.5f*i,b0=1.0f+(i&7);result->mismatches+=(a[i]!=2*a0+3*b0)||(b[i]!=a0+2*b0);}
    result->checked_elements+=ELEMENTS*2;result->chained_add_pass=!result->mismatches;
    for(unsigned i=0;i<ELEMENTS;++i){a[i]=3.0f*(i&1023);b[i]=-0.25f*(i&15);}
    bnr_pm4_init(&ib,words,4096);rc=bnr_pm4_begin(&ib,bo[4]->gpu_va,e);if(rc)goto cleanup;
    rc=bnr_pm4_dispatch(&ib,&add,bo[3]->gpu_va,groups,e);if(rc)goto cleanup;
    rc=bnr_pm4_finish(&ib,bo[4]->gpu_va+8,bo[4]->gpu_va+16,2,e);if(rc)goto cleanup;
    bnr_cpu_write_complete();rc=execute(d,&ib,bo,e);if(rc)goto cleanup;bnr_cpu_read_begin();
    uint64_t before=result->mismatches;
    for(unsigned i=0;i<ELEMENTS;++i)result->mismatches+=a[i]!=3.0f*(i&1023)-0.25f*(i&15);
    result->checked_elements+=ELEMENTS;result->rewrite_pass=result->mismatches==before;
    /* Copy has its own dispatch, preserving all input bits including negatives. */
    bnr_pm4_init(&ib,words,4096);rc=bnr_pm4_begin(&ib,bo[4]->gpu_va,e);if(rc)goto cleanup;
    rc=bnr_pm4_dispatch(&ib,&copy,bo[3]->gpu_va,groups,e);if(rc)goto cleanup;
    rc=bnr_pm4_finish(&ib,bo[4]->gpu_va+8,bo[4]->gpu_va+16,3,e);if(rc)goto cleanup;
    bnr_cpu_write_complete();rc=execute(d,&ib,bo,e);if(rc)goto cleanup;bnr_cpu_read_begin();
    before=result->mismatches;
    for(unsigned i=0;i<ELEMENTS;++i){uint32_t x,y;memcpy(&x,a+i,4);memcpy(&y,b+i,4);result->mismatches+=x!=y;}
    result->checked_elements+=ELEMENTS;result->copy_pass=result->mismatches==before;
    if(result->mismatches){rc=10;snprintf(e->message,sizeof(e->message),"control selftest mismatches: %" PRIu64,result->mismatches);}
cleanup:
    for(unsigned i=COUNT;i>0;--i)if(bo[i-1]){bnr_error cleanup_error={0};int c=bnr_bo_free(bo[i-1],&cleanup_error);
        if(c){fprintf(stderr,"selftest cleanup: %s\n",cleanup_error.message);if(!rc){rc=c;*e=cleanup_error;}}}
    return rc;
}
