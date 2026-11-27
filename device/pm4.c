/* SPDX-License-Identifier: GPL-3.0-or-later
 * Packet semantics derived from Garlic e8263d9 chat/engine.c; register offsets
 * cross-checked with linux gfx_7_2_d.h. No Sony default-state blob is retained.
 */
#include "bonaire_device.h"
#include <stdarg.h>
#include <stdio.h>
#include <string.h>

static int invalid(bnr_error *e, const char *why) {
    if (e) { memset(e,0,sizeof(*e)); e->status=BNR_GATE_FAILED;
        snprintf(e->message,sizeof(e->message),"%s",why); }
    return BNR_GATE_FAILED;
}
static uint32_t pkt(uint32_t op, uint32_t payload, bool compute) {
    return 0xc0000000u | ((payload-1u)<<16) | (op<<8) | (compute?2u:0u);
}
static void sh(bnr_pm4 *ib,uint32_t reg,const uint32_t *v,size_t n) {
    ib->words[ib->used_dw++]=pkt(0x76,(uint32_t)n+1,false);
    ib->words[ib->used_dw++]=reg-0x2c00;
    memcpy(ib->words+ib->used_dw,v,n*sizeof(*v)); ib->used_dw+=n;
}
static void acquire(bnr_pm4 *ib,uint32_t flags) {
    const uint32_t v[]={0xc0055800,flags,0xffffffff,0,0,0,10};
    memcpy(ib->words+ib->used_dw,v,sizeof(v)); ib->used_dw+=7;
}
static void eop(bnr_pm4 *ib,uint32_t event,uint64_t address,
                uint32_t selector,uint32_t value) {
    const uint32_t v[]={0xc0044700,event,(uint32_t)address,
        ((uint32_t)(address>>32)&0xffffu)|(selector<<29),value,0};
    memcpy(ib->words+ib->used_dw,v,sizeof(v)); ib->used_dw+=6;
}
static bool address_ok(uint64_t v,uint64_t alignment) {
    return v && v<(UINT64_C(1)<<48) && !(v&(alignment-1));
}
static bool room(const bnr_pm4 *ib,size_t n) {
    return ib && ib->words && ib->used_dw<=ib->capacity_dw &&
           n<=ib->capacity_dw-ib->used_dw;
}
void bnr_pm4_init(bnr_pm4 *ib,uint32_t *storage,size_t capacity_dw) {
    if (ib) *ib=(bnr_pm4){.words=storage,.capacity_dw=capacity_dw};
}
int bnr_pm4_begin(bnr_pm4 *ib,uint64_t timestamp_va,bnr_error *e) {
    /* resource limits + 2 CU masks + scratch + start/restart + acquire + EOP */
    if (!ib || ib->begun || ib->finished || ib->used_dw ||
        (timestamp_va&&!address_ok(timestamp_va,8)) ||
        !room(ib,27+(timestamp_va?6:0)))
        return invalid(e,"invalid/full PM4 begin or timestamp address");
    const uint32_t zero[]={0,0,0,0},all[]={0xffffffff,0xffffffff};
    sh(ib,0x2e15,zero,1);
    sh(ib,0x2e16,all,2); /* Liverpool has SE0/SE1, not Neo's SE2/SE3 */
    sh(ib,0x2e18,zero,1); /* scratch disabled, backing storage absent */
    sh(ib,0x2e04,zero,3); /* start XYZ */
    sh(ib,0x2e1b,zero,3); /* restart XYZ */
    acquire(ib,(1u<<22)|(1u<<23)|(1u<<27)|(1u<<29));
    if (timestamp_va) eop(ib,0x528,timestamp_va,3,0);
    ib->begun=true;
    return BNR_OK;
}
int bnr_pm4_barrier(bnr_pm4 *ib,bnr_error *e) {
    if (!ib || !ib->begun || ib->finished || !room(ib,9))
        return invalid(e,"invalid/full PM4 barrier");
    ib->words[ib->used_dw++]=pkt(0x46,1,false);
    ib->words[ib->used_dw++]=7u|(4u<<8); /* CS_PARTIAL_FLUSH, event index 4 */
    acquire(ib,(1u<<22)|(1u<<27));
    return BNR_OK;
}
int bnr_pm4_dispatch(bnr_pm4 *ib,const bnr_kernel *k,uint64_t args,
                     const uint32_t groups[3],bnr_error *e) {
    if (!ib || !k || !groups || !ib->begun || ib->finished ||
        !address_ok(k->gpu_entry,256) || !address_ok(args,64) ||
        k->user_sgprs!=6 || k->kernarg_sgpr!=4 || k->scratch_bytes ||
        (k->rsrc2&1u) || ((k->rsrc2>>1)&31u)!=6 || k->lds_bytes>32768 ||
        ((k->rsrc2>>15)&511u)*512u<k->lds_bytes ||
        !groups[0] || !groups[1] || !groups[2] ||
        !k->local[0] || !k->local[1] || !k->local[2] ||
        k->local[0]>1024 || k->local[1]>1024 || k->local[2]>1024 ||
        (uint64_t)k->local[0]*k->local[1]*k->local[2]>1024 || !room(ib,35))
        return invalid(e,"dispatch violates Bonaire six-SGPR/no-scratch ABI or IB bounds");
    const uint32_t pgm[]={(uint32_t)(k->gpu_entry>>8),(uint32_t)(k->gpu_entry>>40)};
    const uint32_t rsrc[]={k->rsrc1,k->rsrc2};
    const uint32_t user[]={0,0,0,0,(uint32_t)args,(uint32_t)(args>>32)};
    sh(ib,0x2e0c,pgm,2);
    sh(ib,0x2e12,rsrc,2);
    sh(ib,0x2e07,k->local,3);
    sh(ib,0x2e40,user,6);
    ib->words[ib->used_dw++]=pkt(0x15,4,true);
    for (size_t i=0;i<3;i++) ib->words[ib->used_dw++]=groups[i];
    ib->words[ib->used_dw++]=1; /* COMPUTE_SHADER_EN, dimensions are groups */
    return bnr_pm4_barrier(ib,e);
}
int bnr_pm4_finish(bnr_pm4 *ib,uint64_t timestamp_va,uint64_t label_va,
                   uint32_t label,bnr_error *e) {
    if (!ib || !ib->begun || ib->finished ||
        !address_ok(label_va,4) || (timestamp_va&&!address_ok(timestamp_va,8)) ||
        !room(ib,timestamp_va?12:6))
        return invalid(e,"invalid/full PM4 finish or EOP address");
    if (timestamp_va) eop(ib,0x514,timestamp_va,3,0);
    eop(ib,0x514|(0x38u<<12),label_va,1,label);
    ib->finished=true;
    return BNR_OK;
}
