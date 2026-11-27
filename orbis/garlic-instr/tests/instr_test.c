/* SPDX-License-Identifier: GPL-3.0-only */
#include "garlic_instr.h"
#include <assert.h>
#include <math.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
int swar_fixed=-1;
static char wire[65536]; static size_t used;
int api_send(int fd,const char *p,size_t n) { (void)fd; if(used+n>=sizeof(wire)) return -1; memcpy(wire+used,p,n); used+=n; wire[used]=0; return 0; }
void say(const char *fmt,...) { (void)fmt; }
static void reset_wire(void) { used=0; wire[0]=0; }
static void put(uint8_t *p,uint32_t v) { for(int i=0;i<4;i++) p[i]=(uint8_t)(v>>(8*i)); }
int main(int argc,char **argv) {
    assert(argc==2);
    uint8_t body[60]={0}; memcpy(body,"GRW1",4);
    put(body+4,2); put(body+8,2); put(body+16,17); put(body+24,GI_EXT|GI_DIGESTS|GI_MTP_OFF|GI_NO_STOPS);
    memcpy(body+28,"BGI1",4); put(body+32,8192); put(body+36,7); put(body+40,0); put(body+44,12); put(body+48,13);
    GarlicInstrRequest r;
    assert(garlic_instr_parse(body,52,&r)); assert(r.n==2 && r.max_seq==8192 && r.run_key==7);
    for(size_t n=0;n<52;n++) assert(!garlic_instr_parse(body,n,&r));
    assert(!garlic_instr_parse(body,53,&r));
    put(body+24,GI_EXT|GI_MTP_OFF|GI_MTP_ON); assert(!garlic_instr_parse(body,52,&r));
    put(body+24,GI_EXT|GI_DIGESTS|GI_MTP_OFF|GI_NO_STOPS); assert(garlic_instr_parse(body,52,&r));
    reset_wire(); assert(garlic_instr_begin(&r,7,16384,1,NULL)==-1); assert(strstr(wire,"max_seq differs"));
    reset_wire(); r.flags|=GI_CLOCKS; assert(garlic_instr_begin(&r,7,8192,1,NULL)==-1); assert(strstr(wire,"unsupported SCLK")); r.flags&=~GI_CLOCKS;
    reset_wire(); assert(!garlic_instr_begin(&r,7,8192,1,NULL)); assert(strstr(wire,"\"protocol\":\"BGI1\""));
    float logits[64]; uint32_t ids[64]; for(uint32_t i=0;i<64;i++) { logits[i]=(float)i; ids[i]=1000+i; }
    assert(!garlic_instr_row(0,logits,64,ids));
    assert(!garlic_instr_row(1,logits,64,ids));
    assert(!garlic_instr_row(2,logits,64,ids));
    assert(!garlic_instr_row(3,logits,64,ids));
    assert(strstr(wire,"\"position\":1")); assert(strstr(wire,"\"position\":2"));
    assert(!strstr(wire,"\"position\":0")); assert(!strstr(wire,"\"position\":3"));
    assert(strstr(wire,"\"top64\":[[1063,63],[1062,62]"));
    assert(garlic_instr_row(2,logits,64,ids)==-1); /* no duplicate committed positions */
    assert(!garlic_instr_metrics(3,8,5)); assert(strstr(wire,"\"kept\":5"));
    garlic_instr_end(); assert(!garlic_instr_flags());
    puts(wire);
    reset_wire();
    r.flags=GI_EXT|GI_PROFILE|GI_MTP_OFF|GI_NO_STOPS;
    uint64_t *stamps=calloc(2*GI_PROFILE_CAPACITY,sizeof(uint64_t)); assert(stamps);
    garlic_instr_submission_cap(40);
    garlic_instr_file("kernels.bin",argv[1]);
    garlic_instr_kv(1,1,0,1);
    assert(!garlic_instr_begin(&r,7,8192,1,stamps));
    assert(strstr(wire,"\"tokens_per_submission\":40"));
    assert(strstr(wire,"\"kv_codec\":\"tq4\""));
    assert(strstr(wire,"\"tq16_capable\":true,\"tq_split_active\":false"));
    garlic_instr_profile_submission();
    garlic_instr_context(7,12,4,"prefill");
    uint64_t slot=garlic_instr_profile_dispatch("copy_f32",4,256);
    assert(slot==(uint64_t)(uintptr_t)stamps); stamps[0]=100;stamps[1]=120;
    assert(!garlic_instr_profile_flush());
    assert(strstr(wire,"\"position\":12,\"position_count\":4"));
    assert(strstr(wire,"\"start_ticks\":100,\"end_ticks\":120"));
    assert(strstr(wire,"\"calibrated\":false"));
    assert(!stamps[0] && !stamps[1]);
    garlic_instr_profile_submission();
    for(uint32_t i=0;i<GI_PROFILE_CAPACITY;i++) assert(garlic_instr_profile_dispatch("add",1,256));
    assert(!garlic_instr_profile_dispatch("add",1,256)); assert(garlic_instr_profile_error());
    assert(garlic_instr_profile_flush()==-1); /* overflow is an error, never a truncated profile */
    garlic_instr_end();free(stamps);assert(!garlic_instr_profile_error());
    reset_wire();r.flags=GI_EXT|GI_MTP_OFF|GI_NO_STOPS;garlic_instr_kv(0,1,0,1);
    assert(!garlic_instr_begin(&r,7,8192,1,NULL));assert(strstr(wire,"\"kv_codec\":\"k-f16_v-i8\""));
    assert(strstr(wire,"\"active_v_int8\":true"));garlic_instr_end();
    reset_wire();garlic_instr_file("kernels.bin","/bgi-fixture-missing-file");garlic_instr_kv(1,1,1,1);
    assert(!garlic_instr_begin(&r,7,8192,1,NULL));assert(strstr(wire,"\"kv_codec\":null"));garlic_instr_end();
    puts("instrumentation host checks pass");
    return 0;
}
