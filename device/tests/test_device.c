/* SPDX-License-Identifier: GPL-3.0-or-later */
#include "bonaire_device.h"
#include "bonaire_mock.h"
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define CHECK(x) do { if (!(x)) { fprintf(stderr,"%s:%d: %s\n",__FILE__,__LINE__,#x); exit(1); } } while(0)
static int stopped;
static int lease(void *p) { return *(int *)p; }
static bnr_gate gate(void) {
    return (bnr_gate){.expected_gtt_bytes=UINT64_C(1900544)*4096,
        .memtotal_bytes=UINT64_C(7789)*1024*1024,.os_reserve_bytes=UINT64_C(400)*1024*1024,
        .package_bytes=UINT64_C(8)*1024*1024,.lease_check=lease,.lease_userdata=&stopped};
}
static bnr_device *open_mock(void) {
    bnr_device *d=NULL; bnr_error e={0}; bnr_gate g=gate(); stopped=0;
    CHECK(bnr_mock_open(NULL,&g,&d,&e)==0); return d;
}
static bnr_bo *bo(bnr_device *d,enum bnr_usage usage) {
    bnr_bo *b=NULL; bnr_error e={0};
    CHECK(bnr_bo_alloc(d,4096,256,usage==BNR_READBACK?BNR_GTT_CACHED:BNR_GTT_USWC,usage,&b,&e)==0);
    CHECK((uint64_t)(uintptr_t)b->cpu!=b->gpu_va); CHECK(!(b->gpu_va&4095)); return b;
}
static void clean(bnr_device *d,bnr_bo **buffers,size_t n) {
    bnr_error e={0};
    for (size_t i=0;i<n;i++) CHECK(bnr_bo_free(buffers[i],&e)==0);
    bnr_mock_stats s={0}; CHECK(bnr_mock_get_stats(d,&s)==0);
    CHECK(!s.live_bos&&!s.live_vas&&!s.live_cpu_maps&&!s.live_gpu_maps);
    CHECK(bnr_device_close(d,&e)==0);
}
static void packet_golden(void) {
    uint32_t data[256]={0}; bnr_pm4 ib={0}; bnr_error e={0};
    bnr_pm4_init(&ib,data,256);
    CHECK(bnr_pm4_begin(&ib,UINT64_C(0x123456780000),&e)==0);
    const uint32_t expected_begin[]={
        0xc0017600,0x215,0,
        0xc0027600,0x216,0xffffffff,0xffffffff,
        0xc0017600,0x218,0,
        0xc0037600,0x204,0,0,0,
        0xc0037600,0x21b,0,0,0,
        0xc0055800,0x28c00000,0xffffffff,0,0,0,10,
        0xc0044700,0x528,0x56780000,0x60001234,0,0};
    CHECK(ib.used_dw==sizeof(expected_begin)/4);
    CHECK(!memcmp(data,expected_begin,sizeof(expected_begin)));
    const size_t off=ib.used_dw;
    bnr_kernel k={.gpu_entry=UINT64_C(0x123456780100),.rsrc1=0x00af0080,
        .rsrc2=12,.user_sgprs=6,.kernarg_sgpr=4,.kernarg_size=20,.local={256,1,1}};
    uint32_t groups[]={64,1,1};
    CHECK(bnr_pm4_dispatch(&ib,&k,UINT64_C(0x234567890040),groups,&e)==0);
    const uint32_t expected_dispatch[]={
        0xc0027600,0x20c,0x34567801,0x12,
        0xc0027600,0x212,0x00af0080,12,
        0xc0037600,0x207,256,1,1,
        0xc0067600,0x240,0,0,0,0,0x67890040,0x2345,
        0xc0031502,64,1,1,1,
        0xc0004600,0x407,
        0xc0055800,0x08400000,0xffffffff,0,0,0,10};
    CHECK(ib.used_dw-off==sizeof(expected_dispatch)/4);
    CHECK(!memcmp(data+off,expected_dispatch,sizeof(expected_dispatch)));
    const size_t finish=ib.used_dw;
    CHECK(bnr_pm4_finish(&ib,UINT64_C(0x123456780008),UINT64_C(0x123456780010),0x600df00d,&e)==0);
    const uint32_t expected_finish[]={
        0xc0044700,0x514,0x56780008,0x60001234,0,0,
        0xc0044700,0x38514,0x56780010,0x20001234,0x600df00d,0};
    CHECK(ib.used_dw-finish==sizeof(expected_finish)/4);
    CHECK(!memcmp(data+finish,expected_finish,sizeof(expected_finish)));
    CHECK(bnr_pm4_dispatch(&ib,&k,UINT64_C(0x234567890040),groups,&e)==10);
    CHECK(bnr_pm4_finish(&ib,0,UINT64_C(0x123456780010),0,&e)==10);
}
static void packet_rejections(void) {
    uint32_t data[256]={0}; bnr_error e={0}; bnr_pm4 ib;
    bnr_pm4_init(&ib,data,26); CHECK(bnr_pm4_begin(&ib,0,&e)==10); CHECK(!ib.used_dw);
    bnr_pm4_init(&ib,data,256); CHECK(bnr_pm4_begin(&ib,0,&e)==0);
    bnr_kernel k={.gpu_entry=0x100000000,.rsrc1=0,.rsrc2=12,.user_sgprs=6,.kernarg_sgpr=4,.local={256,1,1}};
    uint32_t groups[]={64,1,1}; size_t mark=ib.used_dw;
    k.scratch_bytes=1; CHECK(bnr_pm4_dispatch(&ib,&k,0x100001000,groups,&e)==10);
    k.scratch_bytes=0; k.rsrc2=13; CHECK(bnr_pm4_dispatch(&ib,&k,0x100001000,groups,&e)==10);
    k.rsrc2=12; k.user_sgprs=7; CHECK(bnr_pm4_dispatch(&ib,&k,0x100001000,groups,&e)==10);
    k.user_sgprs=6; k.kernarg_sgpr=2; CHECK(bnr_pm4_dispatch(&ib,&k,0x100001000,groups,&e)==10);
    k.kernarg_sgpr=4; CHECK(bnr_pm4_dispatch(&ib,&k,0x100001004,groups,&e)==10);
    k.local[0]=1025; CHECK(bnr_pm4_dispatch(&ib,&k,0x100001000,groups,&e)==10);
    k.local[0]=256; k.lds_bytes=512; CHECK(bnr_pm4_dispatch(&ib,&k,0x100001000,groups,&e)==10);
    k.lds_bytes=0; groups[1]=0; CHECK(bnr_pm4_dispatch(&ib,&k,0x100001000,groups,&e)==10);
    CHECK(ib.used_dw==mark);
    groups[1]=1; ib.capacity_dw=mark+34; CHECK(bnr_pm4_dispatch(&ib,&k,0x100001000,groups,&e)==10);
    CHECK(ib.used_dw==mark); ib.capacity_dw=256;
    CHECK(bnr_pm4_finish(&ib,0,0x100000003,0,&e)==10); CHECK(ib.used_dw==mark);
    CHECK(bnr_pm4_finish(&ib,0,0x100000004,0,&e)==0);
}
static void allocation_failures(void) {
    for (unsigned stage=1;stage<=4;stage++) {
        bnr_device *d=open_mock(); bnr_bo *b=NULL; bnr_error e={0};
        CHECK(bnr_mock_fail_after(d,stage,EIO)==0);
        CHECK(bnr_bo_alloc(d,4096,256,BNR_GTT_USWC,BNR_WEIGHTS,&b,&e)==20);
        CHECK(!b); CHECK(e.system_errno==EIO);
        clean(d,NULL,0);
    }
    bnr_device *d=open_mock(); bnr_bo *b=bo(d,BNR_WEIGHTS); bnr_error e={0};
    CHECK(bnr_mock_fail_after(d,2,EIO)==0);
    CHECK(bnr_bo_free(b,&e)==20); /* GPU unmap succeeded; retry resumes at VA free */
    CHECK(bnr_bo_free(b,&e)==0); clean(d,NULL,0);
}
static void ledger_and_bindings(void) {
    bnr_device *d=open_mock(); const bnr_caps *caps=bnr_device_caps(d); bnr_error e={0};
    bnr_gate g=gate(); CHECK(bnr_check_ledger(caps,&g,&e)==0);
    g.expected_gtt_bytes--; CHECK(bnr_check_ledger(caps,&g,&e)==10);
    g=gate(); g.package_bytes=g.memtotal_bytes; CHECK(bnr_check_ledger(caps,&g,&e)==10);
    g=gate(); g.lease_check=NULL; CHECK(bnr_device_set_gate(d,&g,&e)==40);
    bnr_bo *b=NULL;
    CHECK(bnr_bo_alloc(d,4096,256,BNR_GTT_CACHED,BNR_WEIGHTS,&b,&e)==10);
    CHECK(bnr_bo_alloc(d,(UINT64_C(256)<<20)+1,256,BNR_GTT_USWC,BNR_WEIGHTS,&b,&e)==10);
    CHECK(bnr_bo_alloc(d,(UINT64_C(8)<<20)+4096,4096,BNR_GTT_USWC,BNR_WEIGHTS,&b,&e)==10);
    b=bo(d,BNR_WEIGHTS); uint64_t address=0;
    CHECK(bnr_bo_address(b,128,32,&address,&e)==0); CHECK(address==b->gpu_va+128);
    CHECK(bnr_bo_address(b,b->size,1,&address,&e)==10);
    CHECK(bnr_bo_address(b,UINT64_MAX,1,&address,&e)==10);
    CHECK(bnr_device_close(d,&e)==20); clean(d,&b,1);
}
static bnr_pm4 make_ib(uint32_t *words,size_t count,bnr_bo **buffers) {
    bnr_pm4 ib; bnr_error e={0}; bnr_pm4_init(&ib,words,count);
    CHECK(bnr_pm4_begin(&ib,buffers[2]->gpu_va,&e)==0);
    bnr_kernel k={.gpu_entry=buffers[0]->gpu_va,.rsrc2=12,.user_sgprs=6,.kernarg_sgpr=4,.local={256,1,1}};
    const uint32_t groups[]={64,1,1};
    CHECK(bnr_pm4_dispatch(&ib,&k,buffers[1]->gpu_va,groups,&e)==0);
    CHECK(bnr_pm4_finish(&ib,buffers[2]->gpu_va+8,buffers[2]->gpu_va+16,0x600df00d,&e)==0);
    return ib;
}
static void submission_lifetimes(void) {
    bnr_device *d=open_mock(); bnr_bo *buffers[]={bo(d,BNR_CODE),bo(d,BNR_KERNARGS),bo(d,BNR_READBACK)};
    uint32_t words[256]; bnr_pm4 ib=make_ib(words,256,buffers); bnr_error e={0}; bnr_fence f={0};
    CHECK(bnr_submit(d,&ib,buffers,3,11,1,&f,&e)==10);
    CHECK(bnr_submit(d,&ib,buffers,3,10,500000001,&f,&e)==10);
    stopped=1; CHECK(bnr_submit(d,&ib,buffers,3,10,500000000,&f,&e)==40); stopped=0;
    bnr_mock_stats s={0}; CHECK(bnr_mock_get_stats(d,&s)==0); CHECK(!s.submissions&&s.live_bos==3);
    CHECK(bnr_submit(d,&ib,buffers,3,10,500000000,&f,&e)==0);
    const uint32_t *accepted=NULL; size_t accepted_dw=0;
    CHECK(bnr_mock_last_ib(d,&accepted,&accepted_dw)==0);
    CHECK(accepted_dw>=ib.used_dw && !(accepted_dw&7));
    CHECK(!memcmp(accepted,words,ib.used_dw*4));
    CHECK(bnr_bo_free(buffers[0],&e)==20); CHECK(bnr_device_close(d,&e)==20);
    CHECK(bnr_fence_release(d,&f,&e)==20);
    CHECK(bnr_wait(d,&f,1000000,&e)==0);
    CHECK(bnr_fence_release(d,&f,&e)==0);
    CHECK(bnr_mock_get_stats(d,&s)==0); CHECK(s.submissions==1&&s.live_bos==3);
    /* A second submission reuses the same VAs after CPU rewrites. Mock driver
     * verifies lifecycle only; numerical selftest belongs to console A2. */
    memset(buffers[1]->cpu,0xaa,64); bnr_cpu_write_complete();
    CHECK(bnr_submit(d,&ib,buffers,3,1,1,&f,&e)==0);
    CHECK(bnr_wait(d,&f,1000000,&e)==0); CHECK(bnr_fence_release(d,&f,&e)==0);
    CHECK(!bnr_mock_get_stats(d,&s) && !s.list_creates && !s.list_destroys);
    clean(d,buffers,3);
}
static int expires_during_preparation(void *opaque) {
    unsigned *checks=opaque;
    return ++*checks>=2 ? 40 : 0;
}
static void lease_revoked_before_driver_submit(void) {
    unsigned checks=0;
    bnr_gate g=gate(); g.lease_check=expires_during_preparation; g.lease_userdata=&checks;
    bnr_device *d=NULL; bnr_error e={0};
    CHECK(bnr_mock_open(NULL,&g,&d,&e)==0);
    bnr_bo *buffers[]={bo(d,BNR_CODE),bo(d,BNR_KERNARGS),bo(d,BNR_READBACK)};
    uint32_t words[256]; bnr_pm4 ib=make_ib(words,256,buffers); bnr_fence f={0};
    CHECK(bnr_submit(d,&ib,buffers,3,1,1,&f,&e)==40);
    CHECK(checks==2 && !f.private_data && !f.sequence);
    bnr_mock_stats s={0}; CHECK(bnr_mock_get_stats(d,&s)==0);
    CHECK(!s.submissions && s.live_bos==3 && s.live_gpu_maps==3);
    clean(d,buffers,3);
}
static void failed_submit_and_timeout(void) {
    bnr_device *d=open_mock(); bnr_bo *buffers[]={bo(d,BNR_CODE),bo(d,BNR_KERNARGS),bo(d,BNR_READBACK)};
    uint32_t words[256]; bnr_pm4 ib=make_ib(words,256,buffers); bnr_error e={0}; bnr_fence f={0};
    CHECK(bnr_mock_fail_after(d,5,EIO)==0); /* internal IB alloc four operations, then CS */
    CHECK(bnr_submit(d,&ib,buffers,3,1,1,&f,&e)==20); CHECK(!f.private_data);
    bnr_mock_stats s={0}; CHECK(bnr_mock_get_stats(d,&s)==0); CHECK(s.live_bos==3&&s.live_gpu_maps==3);
    CHECK(bnr_submit(d,&ib,buffers,3,1,1,&f,&e)==0);
    CHECK(bnr_mock_set_completion(d,false,0,0)==0);
    CHECK(bnr_wait(d,&f,1,&e)==20); CHECK(e.system_errno==ETIMEDOUT);
    CHECK(bnr_fence_release(d,&f,&e)==20); CHECK(bnr_bo_free(buffers[0],&e)==20);
    CHECK(bnr_mock_set_completion(d,true,0,0)==0);
    CHECK(bnr_wait(d,&f,1,&e)==0); CHECK(bnr_fence_release(d,&f,&e)==0);
    CHECK(bnr_submit(d,&ib,buffers,3,1,1,&f,&e)==20); /* poisoned, no implicit retry */
    clean(d,buffers,3);
}
static void reset_evidence(void) {
    bnr_device *d=open_mock(); bnr_bo *buffers[]={bo(d,BNR_CODE),bo(d,BNR_KERNARGS),bo(d,BNR_READBACK)};
    uint32_t words[256]; bnr_pm4 ib=make_ib(words,256,buffers); bnr_error e={0}; bnr_fence f={0};
    CHECK(bnr_submit(d,&ib,buffers,3,1,1,&f,&e)==0);
    CHECK(bnr_mock_set_completion(d,true,2,1)==0);
    CHECK(bnr_wait(d,&f,1,&e)==20); CHECK(e.reset_state==2&&e.reset_hangs==1&&f.complete);
    CHECK(bnr_fence_release(d,&f,&e)==0); clean(d,buffers,3);
}
static void stream_binding_rejections(void) {
    bnr_device *d=open_mock(); bnr_bo *buffers[]={bo(d,BNR_CODE),bo(d,BNR_KERNARGS),bo(d,BNR_READBACK)};
    uint32_t words[256]; bnr_pm4 ib=make_ib(words,256,buffers); bnr_error e={0}; bnr_fence f={0};
    CHECK(bnr_submit(d,&ib,buffers,2,1,1,&f,&e)==10); /* missing EOP readback BO */
    uint32_t saved=words[34]; /* program low address in first dispatch */
    words[34]=0; CHECK(bnr_submit(d,&ib,buffers,3,1,1,&f,&e)==10); words[34]=saved;
    saved=words[0]; words[0]=0xc0016900; /* SET_CONTEXT_REG is outside compute-only audit */
    CHECK(bnr_submit(d,&ib,buffers,3,1,1,&f,&e)==10); words[0]=saved;
    saved=words[33]; words[33]|=1u; /* predicate bit never accepted */
    CHECK(bnr_submit(d,&ib,buffers,3,1,1,&f,&e)==10); words[33]=saved;
    bnr_mock_stats s={0}; CHECK(bnr_mock_get_stats(d,&s)==0); CHECK(!s.submissions);
    clean(d,buffers,3);
}
static void reserved_ib(void) {
    bnr_device *d=open_mock();
    bnr_bo *buffers[]={bo(d,BNR_CODE),bo(d,BNR_KERNARGS),bo(d,BNR_READBACK)};
    bnr_error e={0};
    uint32_t words[256];
    bnr_pm4 ib=make_ib(words,256,buffers);
    bnr_fence f={0}, concurrent={0};
    bnr_mock_stats before={0}, after={0};
    CHECK(bnr_device_reserve_ib(d,0,&e)==10);
    CHECK(bnr_device_reserve_ib(d,SIZE_MAX,&e)==10);
    CHECK(bnr_device_reserve_ib(d,(8u<<20)/4,&e)==10); /* ledger includes live buffers */
    CHECK(!bnr_device_reserve_ib(d,4096,&e));
    CHECK(bnr_device_reserve_ib(d,4096,&e)==10);
    CHECK(!bnr_mock_get_stats(d,&before) && before.live_bos==4);
    for (unsigned i=0;i<32;++i) {
        words[ib.used_dw-2]=100+i; /* distinct EOP label */
        CHECK(!bnr_submit(d,&ib,buffers,3,1,1,&f,&e));
        CHECK(bnr_submit(d,&ib,buffers,3,1,1,&concurrent,&e)==20);
        CHECK(bnr_device_close(d,&e)==20 && bnr_fence_release(d,&f,&e)==20);
        CHECK(!bnr_wait(d,&f,1000000,&e));
        CHECK(bnr_submit(d,&ib,buffers,3,1,1,&concurrent,&e)==20);
        CHECK(!bnr_fence_release(d,&f,&e));
        const uint32_t *accepted=NULL;
        size_t dw=0;
        CHECK(!bnr_mock_last_ib(d,&accepted,&dw) && dw>=ib.used_dw);
        CHECK(!memcmp(accepted,words,ib.used_dw*4));
        for(size_t j=ib.used_dw;j<dw;++j) CHECK(accepted[j]==0xffff1000);
    }
    CHECK(!bnr_mock_get_stats(d,&after) && after.live_bos==4 && after.submissions==32);
    CHECK(after.operations-before.operations==1+3*32); /* one list, then submit/wait/reset */
    CHECK(after.list_creates==1 && !after.list_destroys);
    CHECK(!bnr_mock_fail_after(d,1,EIO));
    CHECK(bnr_submit(d,&ib,buffers,3,1,1,&f,&e)==20 && !f.private_data);
    CHECK(!bnr_mock_get_stats(d,&after) && after.list_destroys==1);
    CHECK(!bnr_submit(d,&ib,buffers,3,1,1,&f,&e));
    CHECK(!bnr_mock_set_completion(d,false,0,0));
    CHECK(bnr_wait(d,&f,1,&e)==20 && e.system_errno==ETIMEDOUT);
    CHECK(bnr_fence_release(d,&f,&e)==20 && bnr_device_close(d,&e)==20);
    CHECK(bnr_bo_free(buffers[1],&e)==20 && e.system_errno==EBUSY);
    CHECK(!bnr_mock_get_stats(d,&after) && after.list_creates==2 && after.list_destroys==1);
    CHECK(!bnr_mock_set_completion(d,true,0,0));
    CHECK(!bnr_wait(d,&f,1,&e) && !bnr_fence_release(d,&f,&e));
    CHECK(bnr_submit(d,&ib,buffers,3,1,1,&f,&e)==20); /* still poisoned */
    for (unsigned i=0;i<3;++i) CHECK(!bnr_bo_free(buffers[i],&e));
    CHECK(!bnr_mock_get_stats(d,&after) && after.live_bos==1);
    CHECK(after.list_destroys==2);
    CHECK(!bnr_mock_fail_after(d,2,EIO));
    CHECK(bnr_device_close(d,&e)==20 && !bnr_device_close(d,&e));
}
static void reserved_ib_rejections(void) {
    for (unsigned reject=0; reject<2; ++reject) {
        unsigned checks=0;
        bnr_gate g=gate();
        g.lease_check=expires_during_preparation;
        g.lease_userdata=&checks;
        bnr_device *d=NULL;
        bnr_error e={0};
        CHECK(!bnr_mock_open(NULL,&g,&d,&e));
        bnr_bo *buffers[]={bo(d,BNR_CODE),bo(d,BNR_KERNARGS),bo(d,BNR_READBACK)};
        uint32_t words[256];
        bnr_pm4 ib=make_ib(words,256,buffers);
        bnr_fence f={0};
        CHECK(!bnr_device_reserve_ib(d,ib.used_dw-reject,&e));
        CHECK(bnr_submit(d,&ib,buffers,3,1,1,&f,&e)==(reject?10:40));
        CHECK(!f.private_data && !f.sequence && checks==2-reject);
        bnr_mock_stats s={0};
        CHECK(!bnr_mock_get_stats(d,&s) && !s.submissions && s.live_bos==4);
        CHECK(s.list_creates==1-reject && s.list_destroys==s.list_creates);
        for(unsigned i=0;i<3;i++) CHECK(!bnr_bo_free(buffers[i],&e));
        CHECK(!bnr_device_close(d,&e));
    }
}
static void reserved_list_changes(void) {
    bnr_device *d=open_mock();
    bnr_bo *buffers[]={bo(d,BNR_CODE),bo(d,BNR_KERNARGS),bo(d,BNR_READBACK),
                       bo(d,BNR_WEIGHTS),bo(d,BNR_WEIGHTS)};
    bnr_error e={0};
    uint32_t words[256];
    bnr_pm4 ib=make_ib(words,256,buffers);
    bnr_fence f={0};
    bnr_mock_stats s={0};
    CHECK(!bnr_device_reserve_ib(d,4096,&e));
    CHECK(!bnr_mock_fail_after(d,1,EIO)); /* first list creation */
    CHECK(bnr_submit(d,&ib,buffers,3,1,1,&f,&e)==20 && !f.private_data);
    CHECK(!bnr_mock_get_stats(d,&s) && !s.submissions && !s.list_creates);
    for (unsigned i=0;i<4;i++) {
        /* Grow, reorder, then change a member in the same caller array. */
        if (i==2) {
            bnr_bo *tmp=buffers[0]; buffers[0]=buffers[1]; buffers[1]=tmp;
        }
        if (i==3) {
            bnr_bo *tmp=buffers[3]; buffers[3]=buffers[4]; buffers[4]=tmp;
        }
        CHECK(!bnr_submit(d,&ib,buffers,i ? 4 : 3,1,1,&f,&e));
        CHECK(!bnr_wait(d,&f,1000000,&e) && !bnr_fence_release(d,&f,&e));
        CHECK(!bnr_mock_get_stats(d,&s) && s.list_creates==i+1 && s.list_destroys==i);
    }
    CHECK(!bnr_bo_free(buffers[4],&e)); /* not on the active list */
    CHECK(!bnr_mock_get_stats(d,&s) && s.list_destroys==3);
    CHECK(!bnr_bo_free(buffers[3],&e));
    CHECK(!bnr_mock_get_stats(d,&s) && s.list_destroys==4);
    buffers[3]=bo(d,BNR_WEIGHTS);
    CHECK(!bnr_submit(d,&ib,buffers,4,1,1,&f,&e));
    CHECK(!bnr_wait(d,&f,1000000,&e) && !bnr_fence_release(d,&f,&e));
    CHECK(!bnr_mock_fail_after(d,2,EIO)); /* drop succeeds, replacement fails */
    CHECK(bnr_submit(d,&ib,buffers,3,1,1,&f,&e)==20 && !f.private_data);
    CHECK(!bnr_mock_get_stats(d,&s) && s.list_creates==5 && s.list_destroys==5);
    CHECK(!bnr_submit(d,&ib,buffers,3,1,1,&f,&e));
    CHECK(!bnr_wait(d,&f,1000000,&e) && !bnr_fence_release(d,&f,&e));
    CHECK(!bnr_mock_fail_after(d,1,EIO)); /* destroy on replacement fails */
    CHECK(bnr_submit(d,&ib,buffers,4,1,1,&f,&e)==20 && !f.private_data);
    CHECK(bnr_submit(d,&ib,buffers,3,1,1,&f,&e)==20); /* no reuse after failure */
    CHECK(!bnr_mock_fail_after(d,1,EIO)); /* destroy on BO retirement fails */
    CHECK(bnr_bo_free(buffers[0],&e)==20);
    CHECK(!bnr_mock_get_stats(d,&s) && s.live_gpu_maps==5 && s.submissions==6);
    CHECK(s.list_creates==6 && s.list_destroys==5);
    for (unsigned i=0;i<4;i++) CHECK(!bnr_bo_free(buffers[i],&e));
    CHECK(!bnr_mock_get_stats(d,&s) && s.list_destroys==6 && s.live_gpu_maps==1);
    CHECK(!bnr_device_close(d,&e));
}
int main(void) {
    reserved_ib(); reserved_ib_rejections(); reserved_list_changes();
    packet_golden(); packet_rejections(); allocation_failures(); ledger_and_bindings();
    submission_lifetimes(); lease_revoked_before_driver_submit(); failed_submit_and_timeout();
    reset_evidence(); stream_binding_rejections();
    puts("PASS device PM4 golden packets, ABI/bounds, allocation rollback, ledger, lease, fence retention and reset evidence (CPU mock only)");
    return 0;
}
