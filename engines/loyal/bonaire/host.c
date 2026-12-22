/* SPDX-License-Identifier: GPL-3.0-only */
#define _POSIX_C_SOURCE 200809L
#include "host.h"
#include "hash.h"
#include "input_rows.h"
#include "layout.h"
#include <fcntl.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

struct loyal_host {
    struct loyal_storage *pages,*bank;
    struct loyal_cache *cache;
    struct loyal_history history;
    struct loyal_index index[10];
    float q[10][128],k[10][128];
    struct loyal_input init;
    uint8_t hashes[248320*32];
    struct loyal_input_rows rows;
    int inputs,layer,poison,active,selected;
    bool trace;
    unsigned position;
    int (*stop)(void *);
    void *ctx;
};

static int exact(const char *dir,const char *name,size_t bytes) {
    char path[4096];
    int n=snprintf(path,sizeof(path),"%s/%s",dir,name);
    if (n<0 || (size_t)n>=sizeof(path)) return -1;
    struct stat st;
    int fd=open(path,O_RDONLY|O_NOFOLLOW|O_NONBLOCK|O_CLOEXEC);
    if (fd>=0 && (!fstat(fd,&st) && S_ISREG(st.st_mode) && st.st_size==(off_t)bytes))
        return fd;
    if (fd>=0) close(fd);
    return -1;
}

static int asset(struct loyal_host *h,const char *dir,const char *name,const char *expected,
                 void *dst,size_t bytes) {
    int fd=exact(dir,name,bytes);
    if (fd<0) return -1;
    uint8_t digest[32];
    char hex[65];
    bnr_sha256 hash;
    bnr_sha256_init(&hash);
    for (size_t i=0;i<bytes;) {
        size_t n=bytes-i;
        if (n>1048576) n=1048576;
        uint8_t *ptr=(uint8_t *)dst+i;
        if (h->stop(h->ctx) || pread(fd,ptr,n,i)!=(ssize_t)n) {
            close(fd);
            return -1;
        }
        bnr_sha256_update(&hash,ptr,n);
        i+=n;
    }
    bnr_sha256_final(&hash,digest);
    bnr_sha256_hex(digest,hex);
    return close(fd) || strcmp(hex,expected) ? -1 : 0;
}

static float bf16_at(const uint8_t *ptr) {
    uint16_t u;
    memcpy(&u,ptr,2);
    uint32_t bits=(uint32_t)u<<16;
    float f;
    memcpy(&f,&bits,4);
    return f;
}

void loyal_host_close(struct loyal_host *h) {
    if (!h) return;
    if (h->inputs>=0) close(h->inputs);
    loyal_cache_destroy(h->cache);
    loyal_storage_close(h->bank);
    loyal_storage_close(h->pages);
    free(h);
}

struct loyal_host *loyal_host_open(const char *dir,const uint8_t *small,size_t small_bytes,
                                   const struct loyal_mapping *parts,size_t count,
                                   void *host,size_t host_bytes,enum loyal_io_mode mode,
                                   int (*stop)(void *),void *ctx) {
    if (!dir || !small || small_bytes!=loyal_graph_bytes(LG_SMALL,0) ||
        !stop || stop(ctx)) return NULL;
    struct loyal_host *h=calloc(1,sizeof(*h));
    if (!h) return NULL;
    h->inputs=-1;
    h->stop=stop;
    h->ctx=ctx;
    h->history=(struct loyal_history)LOYAL_HISTORY_INIT;
    char path[4096];
    int n=snprintf(path,sizeof(path),"%s/bank",dir);
    if (n<0 || (size_t)n>=sizeof(path)) goto fail;
    h->bank=loyal_storage_open_checked(path,0,LOYAL_IO_POSIX,mode,4,stop,ctx);
    if (!h->bank || (mode != LOYAL_IO_DIRECT && loyal_storage_enable_fused(h->bank))) goto fail;
    h->cache=loyal_cache_create_spans(parts,count,host,host_bytes,loyal_storage_read,
                                     loyal_storage_read_many,h->bank);
    if (!h->cache) goto fail;
    n=snprintf(path,sizeof(path),"%s/pages",dir);
    if (n<0 || (size_t)n>=sizeof(path)) goto fail;
    h->pages=loyal_storage_open_checked(path,1,LOYAL_IO_POSIX,mode,4,stop,ctx);
    if (!h->pages || (mode != LOYAL_IO_DIRECT && loyal_storage_enable_fused(h->pages)) ||
        loyal_storage_enable_row_cache(h->pages)) goto fail;
#define LOAD(name,sha,dst) if (asset(h,dir,name,sha,h->dst,sizeof(h->dst))) goto fail
    LOAD("bank/steps.f32","1d72f89d78fc7a0899c9bc90fbc276cd28bb0478f761641f866eea76db6e25a2",init.lut);
    LOAD("bank/signs-512.f32","da1e1126b36ce3d9b5cace27bf0e2e229cc2b2636020d848fb7176f75988a0ca",init.signs512);
    LOAD("bank/signs-2048.f32","654accd4e5a95f8fedbf82e1acad39645d867e2ffdbbeb492ad79bd12d4ebc0d",init.signs2048);
    LOAD("emb/inputs.sha256","36710076c3c52cd532bfbf5c78f7599aa5ea65aee3fddcd5a14cfcc3224239b0",hashes);
#undef LOAD
    h->inputs=exact(dir,"emb/inputs.bin",516505600);
    if (h->inputs<0 || posix_fadvise(h->inputs,0,0,POSIX_FADV_RANDOM)) goto fail;
    for (unsigned j=0;j<LOYAL_INDEX_MAX_IDS;j++) h->init.all[j]=j;
    for (int l=0;l<10;l++) {
        unsigned q=tensor[l*4+3][SELF_ATTN_INDEXER_Q_LAYERNORM].data;
        unsigned k=tensor[l*4+3][SELF_ATTN_INDEXER_K_LAYERNORM].data;
        if (!q || !k || q+256>small_bytes || k+256>small_bytes) goto fail;
        for (int j=0;j<128;j++) {
            h->q[l][j]=bf16_at(small+q+j*2);
            h->k[l][j]=bf16_at(small+k+j*2);
        }
    }
    if (stop(ctx)) goto fail;
    return h;
fail:
    loyal_host_close(h);
    return NULL;
}

int loyal_host_matches_experts(const struct loyal_host *h,
                               const struct loyal_mapping *parts, size_t count) {
    return h && loyal_cache_matches_spans(h->cache, parts, count);
}

void loyal_host_poison(struct loyal_host *h) { if (h) h->poison=1; }
static int reject(struct loyal_host *h) { loyal_host_poison(h); return -1; }

int loyal_host_begin(struct loyal_host *h,unsigned pos,uint32_t token,struct loyal_input *in) {
    if (!h || h->poison || h->active || h->position!=pos || pos>=LOYAL_INDEX_CONTEXT ||
        token>=248320 || !in || h->stop(h->ctx)) return reject(h);
    uint8_t row[2080];
    if (loyal_input_row(&h->rows,h->inputs,h->hashes,token,row)) return reject(h);
    uint8_t packet[LOYAL_PACKET_BYTES];
    if (loyal_records(h->pages,&h->history,&token,1,packet) || h->stop(h->ctx)) return reject(h);
    if (!pos) memcpy(in,&h->init,sizeof(*in));
    memcpy(in->scale,row,32);
    memcpy(in->codes,row+32,2048);
    memcpy(in->packet,packet,sizeof(packet));
    for (int j=0;j<32;j++) {
        float a=pos*powf(1e7f,-j/32.f);
        in->cs[j]=cosf(a);
        in->cs[j+32]=sinf(a);
    }
    h->active=1;
    h->layer=0;
    h->selected=0;
    return 0;
}

int loyal_host_after_wait(struct loyal_host *h,enum loyal_phase phase,int layer,unsigned pos,
                          const struct loyal_output *out,struct loyal_input *in) {
    if (!h || !in || !out || h->poison || !h->active || h->position!=pos ||
        h->layer!=layer || h->stop(h->ctx)) return reject(h);
    if (phase==LG_FINISH) {
        if (layer!=40 || h->selected) return reject(h);
        h->position++;
        h->active=0;
        return 0;
    }
    if (layer<0 || layer>=40) return reject(h);
    int full=layer%4==3,sparse=full && pos>=LOYAL_INDEX_MAX_IDS;
    if (sparse && !h->selected ? phase!=LG_SELECT : phase!=LG_ROUTE) return reject(h);
    if (full && !h->selected) {
        int l=layer/4;
        uint16_t ids[LOYAL_INDEX_MAX_IDS];
        int n=loyal_index_append(&h->index[l],pos,out->qk,h->q[l],h->k[l],ids);
        if (n!=(int)(sparse ? LOYAL_INDEX_BUDGET+(pos+1)%4 : pos+1)) return reject(h);
        if (sparse) {
            memcpy(in->ids,ids,n*sizeof(*ids));
            h->selected=1;
            return 0;
        }
    }
    if (h->trace && !pos) {
        fprintf(stderr, "route %d",layer);
        for (int j=0;j<8;j++) fprintf(stderr," %u",out->ids[j]);
        fputc('\n',stderr);
    }
    struct loyal_offsets planes;
    if (out->valid!=1 || loyal_cache_route(h->cache,layer,out->ids,planes.gate_up,planes.down) ||
        h->stop(h->ctx)) return reject(h);
    memcpy(in->gate,planes.gate_up,sizeof(in->gate));
    memcpy(in->down,planes.down,sizeof(in->down));
    h->selected=0;
    ++h->layer;
    return 0;
}
uint64_t loyal_host_expert_bytes(const struct loyal_host *h) {
    return h?loyal_storage_stats(h->bank)->logical_bytes:0;
}
uint64_t loyal_host_page_bytes(const struct loyal_host *h) {
    return h?loyal_storage_stats(h->pages)->logical_bytes:0;
}

int loyal_host_quarters(struct loyal_host *h, const char *path) {
    if (!h || h->poison || h->active || h->position || h->stop(h->ctx)) return -1;
    return loyal_storage_enable_quarters(h->bank, path);
}
int loyal_host_retention(struct loyal_host *h, unsigned age) {
    if (!h || h->poison || h->active || h->position || h->stop(h->ctx)) return -1;
    return loyal_cache_retention(h->cache, age);
}
int loyal_host_age32(struct loyal_host *h) { return loyal_host_retention(h, 32); }
int loyal_host_age64(struct loyal_host *h) { return loyal_host_retention(h, 64); }
const struct loyal_transfers *loyal_host_transfers(const struct loyal_host *h) {
    return h ? loyal_cache_transfers(h->cache) : NULL;
}

uint64_t loyal_host_input_reads(const struct loyal_host *h) { return h ? h->rows.reads : 0; }

void loyal_host_trace_first(struct loyal_host *h) { if (h) h->trace=true; }

int loyal_host_reset_sequence(struct loyal_host *h) {
    /* Only LG_FINISH closes a successful position. All ten indexers must
     * have appended that position, including the dense prefill prefix. */
    if (!h || h->poison || h->active || h->selected || h->layer != 40 ||
        !h->position || h->position > LOYAL_INDEX_CONTEXT || !h->stop || h->stop(h->ctx))
        return reject(h);
    for (unsigned i = 0; i < 10; ++i)
        if (h->index[i].count != h->position)
            return reject(h);
    memset(h->index, 0, sizeof(h->index));
    h->history = (struct loyal_history)LOYAL_HISTORY_INIT;
    h->layer = 0;
    h->position = 0;
    h->trace = false;
    return h->stop(h->ctx) ? reject(h) : 0;
}

const struct loyal_io_stats *loyal_host_bank_stats(const struct loyal_host *h) {
    return h ? loyal_storage_stats(h->bank) : NULL;
}
