/* SPDX-License-Identifier: GPL-3.0-only
 * Isolated HIP lab. Do not copy console mappings. The owner fences before
 * exposing metadata, before restoring and before destruction. No driver use.
 */
#include "engines/loyal/bank.h"
#include "engines/loyal/cache.c"

struct probe {
    struct loyal_cache *cache;
    struct loyal_bank *bank;
    struct loyal_readers *threads;
    size_t host_bytes, gpu_bytes;
    void *host, *gpu;
    unsigned char *snapshot;
};

static int verified(void *ctx, uint32_t id, void *dst) {
    return loyal_bank_read(((struct probe *)ctx)->bank, id, dst);
}
static int verified_many(void *ctx, const uint32_t *ids, size_t count, void *dst) {
    return loyal_read_many(((struct probe *)ctx)->threads, ids, count, dst);
}
void release(struct probe *p) {
    if (!p) return;
    free(p->snapshot);
    loyal_cache_destroy(p->cache);
    if (p->threads) loyal_readers_destroy(p->threads);
    free(p);
}
struct probe *attach(struct loyal_bank *bank, void *gpu, size_t ns,
                     void *host, size_t nh) {
    if (!bank || !gpu || !host || ns > 1958 || nh > 3625) return NULL;
    struct probe *p = calloc(1,sizeof(*p));
    if (!p) return NULL;
    p->bank = bank;
    p->gpu = gpu;
    p->host = host;
    p->gpu_bytes = ns*LOYAL_SLOT_BYTES;
    p->host_bytes = nh*LOYAL_SLOT_BYTES;
    p->threads = loyal_readers_create(4,loyal_bank_read,bank);
    struct loyal_mapping map = {gpu,ns};
    p->cache = loyal_cache_create_spans(&map,1,host,p->host_bytes,verified,verified_many,p);
    if (!p->threads || !p->cache || loyal_cache_write_only(p->cache,128)) {
        release(p);
        return NULL;
    }
    return p;
}
int inspect(const struct probe *p,uint32_t layer, unsigned char *tiers) {
    if (!p || layer>=40 || !tiers) return -1;
    const struct loyal_cache *c=p->cache;
    for (unsigned i=0;i<256;i++) {
        const struct pool *owner=c->entries[layer*256 + i].owner;
        tiers[i] = owner==&c->gpu ? 2 : owner ? 1 : 0;
    }
    return 0;
}
int route(struct probe *p,uint32_t layer,const uint32_t ids[8],
          uint32_t gu[8][4],uint32_t down[8][4]) {
    if (!p) return -1;
    return loyal_cache_route(p->cache,layer,ids,gu,down);
}
int traffic(const struct probe *p, struct loyal_transfers *out) {
    if (!p || !out) return -1;
    *out = *loyal_cache_transfers(p->cache);
    return 0;
}
/* Quiescent in-process snapshot. It refers back to the same allocations,
 * not a persistent model cache. The transient reader buffers get overwritten
 * on the next miss. Never apply this to another run or machine.
 */
int checkpoint(struct probe *p, int save) {
    if (!p || (!!p->snapshot)==(!!save)) return -1;
    struct loyal_cache *c=p->cache;
    size_t total = sizeof(*c) + sizeof(*c->write) + p->gpu_bytes + p->host_bytes;
    if (save && !(p->snapshot=malloc(total))) return -1;
    unsigned char *s = p->snapshot;
    void *ptrs[4] = {c, c->write, p->gpu, p->host};
    const size_t sizes[4] = {sizeof(*c), sizeof(*c->write), p->gpu_bytes, p->host_bytes};
    for (unsigned i=0; i<4; ++i) {
        if (save) memcpy(s,ptrs[i],sizes[i]);
        else memcpy(ptrs[i],s,sizes[i]);
        s += sizes[i];
    }
    return 0;
}
