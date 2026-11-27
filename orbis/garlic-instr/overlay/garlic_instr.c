/* SPDX-License-Identifier: GPL-3.0-only
 * BGI1 transport instrumentation. No GPU arithmetic or model bytes change.
 * Derived protocol: Garlic fork 0dbdb782c57c2e686d8e2320cbd1dc78231a48ee.
 */
#include "garlic_instr.h"
#include "garlic_instr_hash.h"
#include <errno.h>
#include <fcntl.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>
extern int api_send(int fd, const char *p, size_t n);
extern void say(const char *fmt, ...);
static GarlicInstrRequest request;
static uint32_t positions[64];
static int active, output_fd, io_error;
static double gpu_seconds;
static char hashes[5][65];
static uint32_t fw;
static int fw_available;
static uint32_t submission_cap, last_captured_position;
static int have_captured_position;
static int loaded_tq,loaded_tq16,loaded_split,loaded_qwen35;
typedef struct {
    const char *kernel;
    GarlicInstrContext context;
    uint32_t groups, threads;
    uint64_t ordinal;
} ProfileRecord;
static ProfileRecord *profile_records;
static volatile uint64_t *profile_words;
static uint32_t profile_count, profile_submission;
static uint64_t profile_ordinal;
static int profile_error;
static GarlicInstrContext profile_context;
uint32_t garlic_instr_u32(const uint8_t *p) { return (uint32_t)p[0] | (uint32_t)p[1]<<8 | (uint32_t)p[2]<<16 | (uint32_t)p[3]<<24; }
int garlic_instr_parse(const void *body, size_t bytes, GarlicInstrRequest *r) {
    const uint8_t *b = body;
    if (!b || !r || bytes < 28 || memcmp(b, "GRW1", 4)) return 0;
    memset(r, 0, sizeof(*r));
    r->n = garlic_instr_u32(b+4); r->max_new = garlic_instr_u32(b+8);
    uint32_t f = garlic_instr_u32(b+12); memcpy(&r->temperature, &f, 4);
    r->seed = garlic_instr_u32(b+16); r->n_stop = garlic_instr_u32(b+20); r->flags = garlic_instr_u32(b+24);
    if (!r->n || r->n > 65536 || !r->max_new || r->max_new > 65536 || r->n_stop > 64 ||
        !isfinite(r->temperature) || r->temperature < 0 || (r->flags & ~GI_KNOWN) ||
        ((r->flags & GI_MTP_OFF) && (r->flags & GI_MTP_ON))) return 0;
    size_t at = 28;
    if (r->flags & GI_EXT) {
        if (bytes < at + 16 || memcmp(b+at, "BGI1", 4)) return 0;
        r->max_seq = garlic_instr_u32(b+at+4); r->run_key = garlic_instr_u32(b+at+8);
        r->n_positions = garlic_instr_u32(b+at+12); at += 16;
        if (!r->max_seq || r->max_seq > 24576 || r->n + r->max_new + 2 > r->max_seq || r->n_positions > 64 || bytes < at + 4*r->n_positions) return 0;
        r->positions = b+at;
        for (uint32_t i=0; i<r->n_positions; i++) {
            uint32_t pos=garlic_instr_u32(b+at+4*i);
            if (pos < r->n-1 || pos >= r->n+r->max_new-1) return 0;
            for (uint32_t j=0;j<i;j++) if (pos == garlic_instr_u32(b+at+4*j)) return 0;
        }
        at += 4*r->n_positions;
    } else if (r->flags & ~GI_NO_CACHE) return 0;
    if ((uint64_t)at + 4ull*(r->n+r->n_stop) != bytes) return 0;
    r->stops=b+at; r->tokens=b+at+4*r->n_stop;
    return 1;
}
static int emit(const char *s) {
    if (io_error) return -1;
    if (api_send(output_fd, s, strlen(s))) { io_error=1; return -1; }
    return 0;
}
int garlic_instr_begin(const GarlicInstrRequest *r, int fd, uint32_t max_seq, int mtp_ready,
                      volatile uint64_t *words) {
    active=0; output_fd=fd; io_error=0; gpu_seconds=0; have_captured_position=0;
    if (!(r->flags & GI_EXT)) return 0;
    if (r->flags & GI_CLOCKS) { emit("e unsupported SCLK probe is not implemented\n"); return -1; }
    if ((r->flags & GI_PROFILE) && (r->flags & (GI_DIGESTS|GI_FULL_ROWS))) {
        emit("e unsupported profile and logit capture must use separate requests\n"); return -1;
    }
    if ((r->flags & GI_PROFILE) && !words) { emit("e unsupported profile timestamp buffer is unavailable\n"); return -1; }
    if (r->max_seq != max_seq) { emit("e cache-layout max_seq differs; configure and restart the app\n"); return -1; }
    if ((r->flags & GI_MTP_ON) && !mtp_ready) { emit("e unsupported MTP head is unavailable\n"); return -1; }
    if ((r->flags & GI_FULL_ROWS) && !(r->flags & GI_DIGESTS)) { emit("e full rows require digest mode\n"); return -1; }
    request=*r;
    profile_count=profile_submission=0; profile_ordinal=0; profile_error=0;
    profile_words=words;
    profile_context=(GarlicInstrContext){-1,0,0,"unspecified"};
    if (r->flags & GI_PROFILE) {
        profile_records=calloc(GI_PROFILE_CAPACITY,sizeof(*profile_records));
        if (!profile_records) { emit("e instrumentation profile metadata allocation failed\n"); return -1; }
        memset((void*)words,0,(size_t)GI_PROFILE_BYTES);
    }
    for (uint32_t i=0;i<r->n_positions;i++) positions[i]=garlic_instr_u32(r->positions+4*i);
    active=1;
    int known_kernel=!strcmp(hashes[0],"5e06cd28a07f37ed858bf77c9e1feee079a5d5cf8f953f93c053a62cee8e20fa");
    const char *kv=(known_kernel && loaded_qwen35) ? (loaded_tq ? "\"tq4\"" : "\"k-f16_v-i8\"") : "null";
    const char *active_v_int8=(known_kernel && loaded_qwen35) ? (loaded_tq ? "false" : "true") : "null";
    char line[1600], fw_text[32];
    if (fw_available) snprintf(fw_text,sizeof(fw_text),"%u",fw); else strcpy(fw_text,"null");
    snprintf(line,sizeof(line), "i {\"protocol\":\"BGI1\",\"max_seq\":%u,\"run_key\":%u,\"capabilities\":[\"mtp_off\",%s\"no_stops\",\"digests\",\"full_rows\",\"profile\"],\"firmware\":%s,\"soc_temperature\":null,\"profile_capacity\":%u,\"tokens_per_submission\":%u,\"kv_codec\":%s,\"tq16_capable\":%s,\"tq_split_active\":%s,\"active_v_int8\":%s,\"eop_calibrated\":false,\"artifacts\":{\"kernels_sha256\":\"%s\",\"model_idx_sha256\":\"%s\",\"mtp_idx_sha256\":\"%s\",\"weights_sha256\":\"%s\",\"mtp_weights_sha256\":\"%s\"}}\n",
             max_seq,r->run_key,mtp_ready ? "\"mtp_on\"," : "",fw_text,GI_PROFILE_CAPACITY,submission_cap,kv,loaded_tq16?"true":"false",loaded_split?"true":"false",active_v_int8,hashes[0],hashes[1],hashes[2],hashes[3],hashes[4]);
    if (emit(line)) { garlic_instr_end(); return -1; }
    return 0;
}
void garlic_instr_end(void) {
    active=0;
    free(profile_records); profile_records=NULL; profile_words=NULL;
    profile_count=0;
}
int garlic_instr_flags(void) { return active ? (int)request.flags : 0; }
void garlic_instr_gpu(double seconds) { if (active) gpu_seconds+=seconds; }
int garlic_instr_row(uint32_t position, const float *logits, uint32_t vocab, const uint32_t *ids) {
    if (!active || !(request.flags & GI_DIGESTS) || position < request.n-1 || position >= request.n+request.max_new-1) return 0;
    if (!logits || vocab < 64 || (have_captured_position && position<=last_captured_position)) return -1;
    bnr_sha256 h; unsigned char digest[32]; char hex[65];
    bnr_sha256_init(&h); bnr_sha256_update(&h,logits,(size_t)vocab*4); bnr_sha256_final(&h,digest); bnr_sha256_hex(digest,hex);
    uint32_t top[64]; float value[64];
    for (uint32_t j=0;j<64;j++) { top[j]=0xffffffffu; value[j]=-INFINITY; }
    for (uint32_t i=0;i<vocab;i++) {
        float v=logits[i]; uint32_t id=ids?ids[i]:i;
        if (!isfinite(v)) return -1;
        if (v<value[63] || (v==value[63] && id>=top[63])) continue;
        uint32_t j=63;
        while (j && (v>value[j-1] || (v==value[j-1] && id<top[j-1]))) { top[j]=top[j-1]; value[j]=value[j-1]; j--; }
        top[j]=id; value[j]=v;
    }
    char dump[160]={0};
    for (uint32_t i=0;i<request.n_positions;i++) if (positions[i]==position && (request.flags & GI_FULL_ROWS)) {
        if (mkdir("/data/garlic_instr",0700) && errno!=EEXIST) return -1;
        char dir[96]; snprintf(dir,sizeof(dir),"/data/garlic_instr/%08x",request.run_key);
        if (mkdir(dir,0700) && errno!=EEXIST) return -1;
        snprintf(dump,sizeof(dump),"%s/logits.%u.f32",dir,position);
        int fd=open(dump,O_WRONLY|O_CREAT|O_EXCL,0600);
        if (fd<0) return -1;
        const unsigned char *p=(const unsigned char *)logits; size_t left=(size_t)vocab*4;
        while (left) { ssize_t n=write(fd,p,left); if(n<=0) { close(fd); return -1; } p+=n; left-=(size_t)n; }
        if (close(fd)) return -1;
    }
    char line[4096]; int n=snprintf(line,sizeof(line),"l {\"position\":%u,\"sha256\":\"%s\",\"top64\":[",position,hex);
    for (uint32_t j=0;j<64;j++) n+=snprintf(line+n,sizeof(line)-(size_t)n,"%s[%u,%.9g]",j?",":"",top[j],(double)value[j]);
    n+=snprintf(line+n,sizeof(line)-(size_t)n,"],\"dump_file\":%s",dump[0]?"\"":"null");
    if (dump[0]) n+=snprintf(line+n,sizeof(line)-(size_t)n,"%s\"",dump);
    snprintf(line+n,sizeof(line)-(size_t)n,"}\n");
    int status=emit(line);
    if (!status) { last_captured_position=position; have_captured_position=1; }
    return status;
}
int garlic_instr_metrics(uint64_t cycles,uint64_t proposed,uint64_t kept) {
    if (!active) return 0;
    char line[512],gpu_text[32];
    if (request.flags & GI_PROFILE) strcpy(gpu_text,"null"); else snprintf(gpu_text,sizeof(gpu_text),"%.9g",gpu_seconds);
    snprintf(line,sizeof(line),"m {\"gpu_busy_seconds\":%s,\"mtp\":{\"cycles\":%llu,\"proposed\":%llu,\"kept\":%llu,\"acceptance\":%.9g},\"firmware_numeric\":%u,\"sclk_before_mhz\":null,\"sclk_after_mhz\":null,\"peak_memory\":null}\n",
             gpu_text,(unsigned long long)cycles,(unsigned long long)proposed,(unsigned long long)kept,proposed?(double)kept/proposed:0.0,fw);
    return emit(line);
}
void garlic_instr_file(const char *name,const char *path) {
    static const char *names[5]={"kernels.bin","model.idx","mtp.idx","weights","mtp_weights"};
    char hex[65]={0}; int ok=bnr_sha256_file(path,hex)==0;
    for (unsigned i=0;i<5;i++) if(!strcmp(name,names[i])) memcpy(hashes[i],hex,65);
    say("instr: sha256 %s %s %s",name,ok?hex:"unavailable",ok?"":"(file unreadable)");
}
void garlic_instr_firmware(uint32_t firmware,int available) { fw=firmware; fw_available=available; }
void garlic_instr_submission_cap(uint32_t cap) { submission_cap=cap; }
void garlic_instr_kv(int tq,int tq16_capable,int tq_split_active,int qwen35) {
    loaded_tq=!!tq;loaded_tq16=!!tq16_capable;loaded_split=!!tq_split_active;loaded_qwen35=!!qwen35;
}
uint32_t garlic_instr_max_seq(uint32_t default_value) {
    FILE *f=fopen("/data/garlic_instr/max_seq.txt","r");
    if (!f) return default_value;
    unsigned value=0; char extra;
    int n=fscanf(f,"%u %c",&value,&extra); fclose(f);
    if (n!=1 || (value!=8192 && value!=16384) || value>default_value) return 0;
    return value;
}
void garlic_instr_context(int32_t layer,uint32_t position,uint32_t count,const char *phase) {
    if (!(garlic_instr_flags() & GI_PROFILE)) return;
    profile_context=(GarlicInstrContext){layer,position,count,phase};
}
GarlicInstrContext garlic_instr_context_get(void) { return profile_context; }
void garlic_instr_context_restore(GarlicInstrContext context) { profile_context=context; }
void garlic_instr_profile_submission(void) {
    if (!(garlic_instr_flags() & GI_PROFILE)) return;
    /* Every preceding submission must have completed and been drained. */
    if (profile_count) profile_error=1;
    profile_submission++;
}
uint64_t garlic_instr_profile_dispatch(const char *kernel,uint32_t groups,uint32_t threads) {
    if (!(garlic_instr_flags() & GI_PROFILE)) return 0;
    if (!profile_records || !profile_words || profile_count>=GI_PROFILE_CAPACITY || profile_error) {
        profile_error=1; return 0;
    }
    for (const char *p=kernel;*p;p++) {
        if (!((*p>='a' && *p<='z') || (*p>='A' && *p<='Z') || (*p>='0' && *p<='9') || *p=='_')) {
            profile_error=1; return 0;
        }
    }
    uint32_t slot=profile_count++;
    profile_records[slot]=(ProfileRecord){kernel,profile_context,groups,threads,profile_ordinal++};
    return (uint64_t)(uintptr_t)(profile_words+2*slot);
}
int garlic_instr_profile_error(void) { return (garlic_instr_flags() & GI_PROFILE) ? profile_error : 0; }
int garlic_instr_profile_flush(void) {
    if (!(garlic_instr_flags() & GI_PROFILE)) return 0;
    if (profile_error) return -1;
    for (uint32_t i=0;i<profile_count;i++) {
        ProfileRecord *r=profile_records+i;
        uint64_t start=profile_words[2*i],end=profile_words[2*i+1];
        if ((!start && !end) || end<start) { profile_error=1; return -1; }
        char line[768];
        snprintf(line,sizeof(line),"x {\"kernel\":\"%s\",\"layer\":%d,\"position\":%u,\"position_count\":%u,\"phase\":\"%s\",\"submission\":%u,\"dispatch\":%llu,\"groups\":[%u,1,1],\"local\":[%u,1,1],\"start_ticks\":%llu,\"end_ticks\":%llu,\"tick_hz\":100000000,\"calibrated\":false}\n",
                 r->kernel,r->context.layer,r->context.position,r->context.position_count,r->context.phase,
                 profile_submission,(unsigned long long)r->ordinal,r->groups,r->threads,
                 (unsigned long long)start,(unsigned long long)end);
        if (emit(line)) return -1;
        profile_words[2*i]=profile_words[2*i+1]=0;
    }
    profile_count=0;
    return 0;
}
