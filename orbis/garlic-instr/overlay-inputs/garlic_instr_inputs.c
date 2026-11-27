/* SPDX-License-Identifier: GPL-3.0-only
 * Export the actual CPU-generated F32 table consumed by the control kernels.
 * Orbis and Linux libm need not round pow/cos/sin identically before F32 cast.
 */
#include "garlic_instr_inputs.h"
#include "garlic_instr_hash.h"
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdarg.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>
#ifndef GI_INPUT_DIR
#define GI_INPUT_DIR "/data/garlic_instr"
#endif
static char rope_json[512]="null",tuning_json[512]="null",inputs[1100];
extern int swar_fixed;
const char *garlic_instr_inputs_json(void) {
    snprintf(inputs,sizeof(inputs),"{\"rope\":%s,\"tuning\":%s}",rope_json,tuning_json);
    return inputs;
}
static int export_blob(const char *name,const char *suffix,const void *data,size_t bytes,char hex[65],char path[256]) {
    bnr_sha256 h;unsigned char digest[32];char disk[65];
    bnr_sha256_init(&h);bnr_sha256_update(&h,data,(size_t)bytes);bnr_sha256_final(&h,digest);bnr_sha256_hex(digest,hex);
    if (mkdir(GI_INPUT_DIR,0700) && errno!=EEXIST) return -1;
    int n=snprintf(path,256,GI_INPUT_DIR "/%s.%s.%s",name,hex,suffix);
    if (n<0 || n>=256) return -1;
    int fd=open(path,O_WRONLY|O_CREAT|O_EXCL,0600);
    if (fd<0 && errno!=EEXIST) return -1;
    if (fd>=0) {
        const unsigned char *p=data;size_t remaining=(size_t)bytes;
        while (remaining) {
            ssize_t count=write(fd,p,remaining);
            if (count<0 && errno==EINTR) continue;
            if (count<=0) { close(fd);return -1; }
            p+=(size_t)count;remaining-=(size_t)count;
        }
        if (close(fd)) return -1;
    }
    if (bnr_sha256_file(path,disk) || strcmp(hex,disk)) return -1;
    return 0;
}
int garlic_instr_export_rope(const void *data,uint32_t positions,uint32_t dimensions) {
    uint64_t bytes=(uint64_t)positions*dimensions*4;
    if (!data || !positions || !dimensions || bytes>16u*1024u*1024u) return -1;
    __asm__ volatile("sfence" ::: "memory");
    char hex[65],path[256];
    if (export_blob("rope","f32",data,(size_t)bytes,hex,path)) return -1;
    int n=snprintf(rope_json,sizeof(rope_json),"{\"sha256\":\"%s\",\"file\":\"%s\",\"bytes\":%llu,\"positions\":%u,\"dimensions\":%u}",
               hex,path,(unsigned long long)bytes,positions,dimensions);
    if (n<0 || (size_t)n>=sizeof(rope_json)) { strcpy(rope_json,"null");return -1; }
    return 0;
}
static int append(char *out,size_t capacity,size_t *used,const char *format,...) {
    if (*used>=capacity) return -1;
    va_list args;va_start(args,format);int n=vsnprintf(out+*used,capacity-*used,format,args);va_end(args);
    if (n<0 || (size_t)n>=capacity-*used) return -1;
    *used+=(size_t)n;return 0;
}
static int kernel_name_ok(const GpuKernel *kernel) {
    if (!kernel || !kernel->name[0]) return 0;
    unsigned i=0;
    for (;i<32 && kernel->name[i];i++) {
        char c=kernel->name[i];
        if (!((c>='a' && c<='z') || (c>='A' && c<='Z') || (c>='0' && c<='9') || c=='_')) return 0;
    }
    return i<32;
}
int garlic_instr_export_tuning(const Engine *e) {
    if (!e || e->swar_n<0 || e->swar_n>24 || e->pf_nmm<0 || e->pf_nmm>8 || swar_fixed < -1 || swar_fixed>4) return -1;
    char data[16384],hex[65],path[256];size_t used=0;
#define APPEND(...) do { if(append(data,sizeof(data),&used,__VA_ARGS__)) return -1; } while(0)
    APPEND("{\"schema_version\":1,\"swar_fixed\":%d,\"pf_rows\":%u,\"yp_rows\":%llu,\"swar\":[",swar_fixed,e->pf_rows,(unsigned long long)e->yp_rows);
    for(int i=0;i<e->swar_n;i++) {
        for(unsigned j=0;j<4;j++) if(e->swar_tab[i].v[j]>4) return -1;
        APPEND("%s{\"rows\":%u,\"cols\":%u,\"fmt\":%u,\"variants\":[%u,%u,%u,%u]}",i?",":"",e->swar_tab[i].rows,e->swar_tab[i].cols,e->swar_tab[i].fmt,
               e->swar_tab[i].v[0],e->swar_tab[i].v[1],e->swar_tab[i].v[2],e->swar_tab[i].v[3]);
    }
    APPEND("],\"mm\":[");
    for(int i=0;i<e->pf_nmm;i++) {
        if(!kernel_name_ok(e->pf_mm[i].k[0]) || !kernel_name_ok(e->pf_mm[i].k[1])) return -1;
        APPEND("%s{\"rows\":%u,\"cols\":%u,\"fmt\":%u,\"rows_per_group\":[%u,%u],\"kernels\":[\"%.31s\",\"%.31s\"]}",i?",":"",e->pf_mm[i].rows,e->pf_mm[i].cols,e->pf_mm[i].fmt,
               e->pf_mm[i].r[0],e->pf_mm[i].r[1],e->pf_mm[i].k[0]->name,e->pf_mm[i].k[1]->name);
    }
    APPEND("]}");
#undef APPEND
    if(export_blob("tuning","json",data,used,hex,path)) return -1;
    int n=snprintf(tuning_json,sizeof(tuning_json),"{\"sha256\":\"%s\",\"file\":\"%s\",\"bytes\":%llu}",hex,path,(unsigned long long)used);
    if(n<0 || (size_t)n>=sizeof(tuning_json)) { strcpy(tuning_json,"null");return -1; }
    return 0;
}
