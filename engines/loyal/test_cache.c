#include "cache.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define CHECK(expr)                                                                                \
    do {                                                                                           \
        if (!(expr)) {                                                                             \
            fprintf(stderr, "%s:%d: %s\n", __FILE__, __LINE__, #expr);                              \
            exit(1);                                                                               \
        }                                                                                          \
    } while (0)

struct source {
    uint32_t reads, fail_id, runs;
};

static int read_slot(void *ctx, uint32_t id, void *dst) {
    struct source *s = ctx;
    ++s->reads;
    if (id == s->fail_id) {
        memset(dst, 0xff, 1024);
        return -1;
    }
    memset(dst, (int)(id & 255), LOYAL_SLOT_BYTES);
    memcpy(dst, &id, sizeof(id));
    return 0;
}

static int read_many(void *ctx,const uint32_t *ids,size_t n,void *dst) {
    struct source *s=ctx;
    CHECK(n && n <= 8);
    ++s->runs;
    for (size_t j=0;j<n;j++)
        if (read_slot(s,ids[j],(unsigned char *)dst+j*LOYAL_SLOT_BYTES)) return -1;
    return 0;
}

static int read_run(void *ctx, uint32_t first, uint32_t count, void *dst) {
    struct source *s = ctx;
    CHECK(count > 1 && count <= LOYAL_MAX_RUN && first % 256 + count <= 256);
    ++s->runs;
    for (uint32_t j = 0; j < count; ++j)
        if (read_slot(s, first + j, (unsigned char *)dst + j * LOYAL_SLOT_BYTES))
            return -1;
    return 0;
}

static void check_route(struct loyal_cache *c, const unsigned char *gpu, uint32_t layer,
                        const uint32_t ids[8]) {
    uint32_t gate[8][4], down[8][4];
    CHECK(!loyal_cache_route(c, layer, ids, gate, down));
    for (unsigned i = 0; i < 8; ++i) {
        uint32_t offset = gate[i][0], id;
        CHECK(offset % LOYAL_SLOT_BYTES == 0 && offset / LOYAL_SLOT_BYTES < 8);
        memcpy(&id, gpu + offset, sizeof(id));
        CHECK(id == layer * 256 + ids[i]);
        CHECK(gpu[offset + LOYAL_SLOT_BYTES - 1] == ids[i]);
        CHECK(gate[i][1] == (ids[i] % 64) * 2097152u % 5);
        CHECK(gate[i][2] == offset + 435968 && gate[i][3] * 2 == offset + 419584);
        CHECK(down[i][0] == offset + 567040);
        CHECK(down[i][1] == (ids[i] % 64) * 1048576u % 5);
        CHECK(down[i][2] == offset + 785152 && down[i][3] * 2 == offset + 776960);
    }
}

/* The streaming store path needs line-aligned destinations. Also exercise
 * the generic fallback with unaligned mappings and unaligned CPU sources. */
static void check_staging(unsigned misalign) {
    size_t bytes = 8 * LOYAL_SLOT_BYTES;
    unsigned char *raw = malloc(2 * bytes + 66), *host = malloc(bytes + 1);
    unsigned char *expected = malloc(LOYAL_SLOT_BYTES);
    CHECK(raw && host && expected);
    unsigned char *gpu = raw + (64 - (uintptr_t)raw % 64) + misalign;
    gpu[-1] = gpu[2 * bytes] = 0xa5;
    struct loyal_mapping part = {gpu, 16};
    struct source s = {.fail_id = 7};
    struct loyal_cache *c = loyal_cache_create_spans(&part, 1, host + 1, bytes,
                                                      read_slot, read_many, &s);
    CHECK(c && !loyal_cache_age64(c));
    uint32_t ids[8] = {0, 1, 2, 3, 4, 5, 6, 7};
    uint32_t gate[8][4], down[8][4];
    CHECK(loyal_cache_route(c, 0, ids, gate, down));
    CHECK(!loyal_cache_transfers(c)->routes && gate[0][0] == UINT32_MAX);
    s.fail_id = UINT32_MAX;
    /* Warm host, promote to GPU, then fail a singleton in a vacant host
     * slot. Its retry and subsequent hit must use the newly verified data. */
    for (unsigned step = 0; step < 6; ++step) {
        if (step == 2) {
            s.fail_id = ids[3] = 8;
            CHECK(loyal_cache_route(c, 0, ids, gate, down));
            CHECK(loyal_cache_transfers(c)->routes == 2 && down[3][0] == UINT32_MAX);
            s.fail_id = UINT32_MAX;
        }
        if (step == 4) {
            ids[1] = 9;
            ids[2] = 10;
        }
        CHECK(!loyal_cache_route(c, 0, ids, gate, down));
        for (unsigned i = 0; i < 8; ++i) {
            CHECK(gate[i][0] <= 2 * bytes - LOYAL_SLOT_BYTES);
            memset(expected, ids[i], LOYAL_SLOT_BYTES);
            memcpy(expected, &ids[i], sizeof(ids[i]));
            CHECK(!memcmp(gpu + gate[i][0], expected, LOYAL_SLOT_BYTES));
        }
    }
    CHECK(gpu[-1] == 0xa5 && gpu[2 * bytes] == 0xa5);
    CHECK(s.runs == 5 && s.reads == 20 && loyal_cache_transfers(c)->file == 11);
    loyal_cache_destroy(c);
    free(expected);
    free(host);
    free(raw);
}

static void check_pair(struct loyal_cache *c, const struct loyal_mapping *parts,
                       const uint32_t ids[16], unsigned layer) {
    struct loyal_offsets out[2];
    CHECK(!loyal_cache_route_pair(c, layer, ids, out));
    for (unsigned i = 0; i < 16; ++i) {
        const uint32_t *g = out[i/8].gate_up[i%8], *d = out[i/8].down[i%8];
        uint32_t base = g[0], slot = base / LOYAL_SLOT_BYTES, id;
        CHECK(base % LOYAL_SLOT_BYTES == 0 && slot < 32);
        unsigned part = 0;
        while (part < 3 && slot >= parts[part].slots)
            slot -= parts[part++].slots;
        CHECK(part < 3);
        unsigned char *ptr = (unsigned char *)parts[part].base + slot * LOYAL_SLOT_BYTES;
        memcpy(&id, ptr, sizeof(id));
        CHECK(id == layer*256 + ids[i] && ptr[LOYAL_SLOT_BYTES-1] == ids[i]);
        CHECK(g[1] == ((ids[i]%64)*2)%5 && g[2] == base+435968 && g[3]*2 == base+419584);
        CHECK(d[0] == base+567040 && d[1] == ids[i]%64%5 &&
              d[2] == base+785152 && d[3]*2 == base+776960);
        for (unsigned j = 0; j < i; ++j)
            CHECK((base == out[j/8].gate_up[j%8][0]) == (ids[i] == ids[j]));
    }
    const struct loyal_transfers *t = loyal_cache_transfers(c);
    CHECK(!t->gpu_reads && t->gpu_writes == t->host_hit + t->file &&
          t->gpu_writes + t->gpu_hit == t->routes*8);
}

static void check_write_only(unsigned hosts) {
    size_t s = LOYAL_SLOT_BYTES;
    unsigned char *gpu = malloc(32*s), *host = malloc(hosts*s);
    CHECK(gpu && host);
    /* Two mapping boundaries inside the transient reservation. */
    struct loyal_mapping parts[] = {{gpu+27*s,5}, {gpu+19*s,8}, {gpu,19}};
    struct source src = {.fail_id = UINT32_MAX};
    struct loyal_cache *c = loyal_cache_create_spans(parts, 3, host, hosts*s,
                                                     read_slot, read_many, &src);
    uint32_t ids[16], gate[8][4], down[8][4];
    for (unsigned i = 0; i < 16; ++i) ids[i] = 128 + i;
    struct loyal_offsets out[2];
    CHECK(c && loyal_cache_route_pair(c, 0, ids, out));
    CHECK(loyal_cache_write_only(NULL, 64) && loyal_cache_write_only(c, 33));
    CHECK(!loyal_cache_write_only(c, 32) && loyal_cache_write_only(c, 32));
    CHECK(loyal_cache_retention(c, 32) && loyal_cache_prefill(c, 1, 2, ids, out));
    const struct loyal_transfers *t = loyal_cache_transfers(c);
    CHECK(t && loyal_cache_route_pair(c, 40, ids, out));
    CHECK(loyal_cache_route_pair(c, 0, NULL, out) && loyal_cache_route_pair(c, 0, ids, NULL));
    ids[14] = ids[13];
    CHECK(loyal_cache_route_pair(c, 0, ids, out) && !src.runs);
    ids[14] = 142;
    /* Fail in the second batch, both in free host memory and in scratch. */
    src.fail_id = 39*256 + ids[15];
    CHECK(loyal_cache_route_pair(c, 39, ids, out));
    CHECK(src.runs == 2 && src.reads == 16 && !t->routes && !t->file);
    for (size_t j = 0; j < sizeof(out); ++j) CHECK(((unsigned char *)out)[j] == 255);
    src.fail_id = UINT32_MAX;
    check_pair(c, parts, ids, 39);
    CHECK(t->file == 16 && t->routes == 2 && src.runs == 4);
    if (hosts == 8) {
        /* Row one misses could prematurely overwrite row two's host hits. */
        check_pair(c, parts, ids, 39);
        CHECK(t->file == 24 && t->host_hit == 8);
        check_pair(c, parts, ids, 39);
        CHECK(t->file == 24 && t->host_hit == 16);
    } else {
        check_pair(c, parts, ids, 39);
        CHECK(t->file == 16 && t->host_hit == 16);
    }
    /* Keep the first eight hot. A hit in row two must survive row one. */
    for (unsigned i = 0; i < 32*40; ++i)
        CHECK(!loyal_cache_route(c, 39, ids, gate, down));
    for (unsigned i = 0; i < 8; ++i) ids[i] = 220+i;
    check_pair(c, parts, ids, 39);
    check_pair(c, parts, ids, 39);
    for (unsigned i = 0; i < 8; ++i) ids[i+8] = ids[7-i];
    uint64_t before = t->gpu_hit;
    check_pair(c, parts, ids, 39);
    CHECK(t->gpu_hit == before+8);
    uint32_t first[8] = {128,129,130,131,132,133,134,135};
    for (unsigned i = 0; i < 32*40; ++i)
        CHECK(!loyal_cache_route(c, 39, first, gate, down));
    check_pair(c, parts, ids, 39);
    CHECK(!t->gpu_reads);
    /* The older half was exchanged. Revisit all sixteen originals. */
    for (unsigned i = 0; i < 16; ++i) ids[i] = i+128;
    before = t->file;
    check_pair(c, parts, ids, 39);
    if (hosts == 24) CHECK(t->file == before);
    else CHECK(t->file > before);
    struct loyal_transfers saved = *t;
    src.fail_id = ids[14];
    CHECK(loyal_cache_route_pair(c, 0, ids, out));
    CHECK(!memcmp(&saved, t, sizeof(saved)));
    src.fail_id = UINT32_MAX;
    check_pair(c, parts, ids, 39);
    check_pair(c, parts, ids, 0);
    CHECK(!t->gpu_reads);
    loyal_cache_destroy(c);
    free(host);
    free(gpu);
}

int main(void) {
    check_write_only(8);
    check_write_only(24);
    check_staging(0);
    check_staging(1);
    const size_t bytes = 8 * LOYAL_SLOT_BYTES;
    unsigned char *gpu = malloc(bytes), *host = malloc(bytes);
    struct source s = {0, UINT32_MAX, 0};
    CHECK(gpu && host);
    CHECK(!loyal_cache_create(gpu, bytes - 1, NULL, 0, read_slot, &s));
    CHECK(!loyal_cache_create(gpu, 1959 * LOYAL_SLOT_BYTES, NULL, 0, read_slot, &s));
    CHECK(!loyal_cache_create(gpu, bytes, gpu + 1, bytes - 1, read_slot, &s));
    CHECK(!loyal_cache_create(gpu, bytes, NULL, bytes, read_slot, &s));
    CHECK(!loyal_cache_create(gpu, bytes, host, bytes, NULL, &s));
    struct loyal_cache *c = loyal_cache_create(gpu, bytes, host, bytes, read_slot, &s);
    CHECK(c);
    uint32_t ids[] = {0, 3, 63, 64, 65, 127, 128, 255};
    uint32_t gate[8][4], down[8][4];
    CHECK(loyal_cache_route(c, 40, ids, gate, down));
    CHECK(loyal_cache_route(c, 0, ids, gate, gate));
    ids[7] = 256;
    CHECK(loyal_cache_route(c, 0, ids, gate, down));
    ids[7] = 3;
    CHECK(loyal_cache_route(c, 0, ids, gate, down));
    CHECK(s.reads == 0);
    ids[7] = 255;

    check_route(c, gpu, 0, ids);
    check_route(c, gpu, 0, ids);
    CHECK(s.reads == 8);
    check_route(c, gpu, 39, ids);
    check_route(c, gpu, 0, ids); /* Promote from host. */
    CHECK(s.reads == 16);
    check_route(c, gpu, 2, ids); /* Evict layer 39. */
    check_route(c, gpu, 0, ids);
    CHECK(s.reads == 24);
    check_route(c, gpu, 39, ids);
    CHECK(s.reads == 32);

    s.fail_id = 256 + ids[3];
    CHECK(loyal_cache_route(c, 1, ids, gate, down));
    CHECK(s.reads == 36);
    for (unsigned i = 0; i < 8; ++i)
        for (unsigned j = 0; j < 4; ++j)
            CHECK(gate[i][j] == UINT32_MAX && down[i][j] == UINT32_MAX);
    s.fail_id = UINT32_MAX;
    check_route(c, gpu, 1, ids);
    CHECK(s.reads == 41); /* A partial read is never a cache hit. */
    check_route(c, gpu, 39, ids);
    CHECK(s.reads == 41);
    loyal_cache_destroy(c);

    c = loyal_cache_create(gpu, bytes, NULL, 0, read_slot, &s);
    CHECK(c);
    check_route(c, gpu, 0, ids);
    uint32_t mixed[] = {6, 3, 63, 64, 65, 127, 128, 255};
    check_route(c, gpu, 0, mixed);
    CHECK(s.reads == 50);
    check_route(c, gpu, 0, ids);
    CHECK(s.reads == 51);
    loyal_cache_destroy(c);
    c = loyal_cache_create(gpu, bytes, host, bytes, read_slot, &s);
    CHECK(c);
    struct loyal_offsets batch[2];
    uint32_t pair[16] = {5, 6, 9, 127, 128, 254, 1, 0, 0, 1, 254, 128, 127, 9, 6, 5};
    s.reads = 0;
    CHECK(!loyal_cache_prefill(c, 3, 2, pair, batch));
    CHECK(s.reads == 8);
    for (unsigned i = 0; i < 8; ++i) {
        CHECK(!memcmp(batch[0].gate_up[i], batch[1].gate_up[7-i], 16));
        CHECK(!memcmp(batch[0].down[i], batch[1].down[7-i], 16));
        uint32_t id;
        memcpy(&id, gpu + batch[0].gate_up[i][0], 4);
        CHECK(id == 3 * 256 + pair[i]);
    }
    pair[8] = 15; /* Nine distinct experts cannot be pinned in eight slots. */
    CHECK(loyal_cache_prefill(c, 3, 2, pair, batch));
    CHECK(batch[0].down[0][0] == UINT32_MAX && s.reads == 8);
    pair[8] = 1;
    CHECK(loyal_cache_prefill(c, 3, 2, pair, batch));
    pair[8] = 0;
    s.fail_id = 4 * 256 + 5;
    CHECK(loyal_cache_prefill(c, 4, 2, pair, batch));
    CHECK(batch[1].gate_up[7][0] == UINT32_MAX);
    CHECK(!loyal_cache_prefill(c, 3, 2, pair, batch));
    CHECK(s.reads == 11);
    loyal_cache_destroy(c);
    c = loyal_cache_create_batched(gpu, bytes, host, bytes, read_slot, read_run, &s, 0);
    CHECK(c);
    /* Physical runs [61..64], [65], [71], [254..255]. A failed run
     * admits no slots even if its first members were read successfully. */
    const uint32_t unordered[8] = {65, 64, 71, 61, 255, 254, 63, 62};
    s.reads = 0;
    s.fail_id = 39 * 256 + 63;
    CHECK(loyal_cache_prefill(c, 39, 1, unordered, batch));
    CHECK(s.reads == 3 && s.runs == 1 && batch[0].gate_up[7][0] == UINT32_MAX);
    s.fail_id = UINT32_MAX;
    CHECK(!loyal_cache_prefill(c, 39, 1, unordered, batch));
    CHECK(s.reads == 11 && s.runs == 3);
    for (unsigned j = 0; j < 8; ++j) {
        uint32_t id;
        memcpy(&id, gpu + batch[0].gate_up[j][0], sizeof(id));
        CHECK(id == 39 * 256 + unordered[j]);
    }
    check_route(c, gpu, 0, ids);
    CHECK(!loyal_cache_prefill(c, 39, 1, unordered, batch));
    check_route(c, gpu, 39, unordered);
    CHECK(s.reads == 19 && s.runs == 3);
    loyal_cache_destroy(c);
    /* One participant exercises the same batch admission with a serial
     * fault injector. No successful prefix from a failed batch may leak. */
    c = loyal_cache_create_batched(gpu, bytes, host, bytes, read_slot, NULL, &s, 1);
    CHECK(c);
    s.reads = 0;
    s.fail_id = ids[3];
    CHECK(loyal_cache_route(c, 0, ids, gate, down));
    CHECK(s.reads == 8 && gate[0][0] == UINT32_MAX && down[7][3] == UINT32_MAX);
    s.fail_id = UINT32_MAX;
    check_route(c, gpu, 0, ids);
    CHECK(s.reads == 16);
    const uint32_t other[8] = {5, 6, 8, 9, 10, 11, 12, 13};
    check_route(c, gpu, 0, other);
    const uint32_t batch_mixed[8] = {240, 13, 64, 250, 12, 0, 5, 3};
    check_route(c, gpu, 0, batch_mixed);
    CHECK(s.reads == 26);
    check_route(c, gpu, 0, batch_mixed);
    CHECK(s.reads == 26);
    loyal_cache_destroy(c);
    /* Discontiguous CPU maps, including descending addresses, must return
     * contiguous GPU offsets. A failed batched read cannot admit a prefix. */
    struct loyal_mapping parts[]={{gpu+5*LOYAL_SLOT_BYTES,3},{gpu,5}};
    s=(struct source){.fail_id=ids[3]};
    CHECK(!loyal_cache_create_spans(parts,1,host,bytes,read_slot,read_many,&s));
    CHECK(!loyal_cache_create_spans(parts,2,gpu,bytes,read_slot,read_many,&s));
    parts[1].slots=6;
    CHECK(!loyal_cache_create_spans(parts,2,host,bytes,read_slot,read_many,&s));
    parts[1].slots=5;
    c=loyal_cache_create_spans(parts,2,host,bytes,read_slot,read_many,&s);
    CHECK(c && loyal_cache_route(c,0,ids,gate,down) && gate[0][0]==UINT32_MAX);
    s.fail_id=UINT32_MAX;
    for (int l=0;l<=2;l++) {
        CHECK(!loyal_cache_route(c,l%2,ids,gate,down));
        for (int i=0;i<8;i++) {
            uint32_t actual;
            size_t off=gate[i][0]/LOYAL_SLOT_BYTES;
            CHECK(off<8 && gate[i][0]%LOYAL_SLOT_BYTES==0);
            memcpy(&actual,gpu+((off+5)%8)*LOYAL_SLOT_BYTES,4);
            CHECK(actual==(l%2)*256+ids[i]);
        }
    }
    CHECK(s.runs==3 && s.reads==20);
    loyal_cache_destroy(c);
    CHECK(loyal_cache_age32(NULL));
    gpu = realloc(gpu, 2 * bytes);
    CHECK(gpu);
    struct loyal_mapping larger[]={{gpu,5},{gpu+5*LOYAL_SLOT_BYTES,11}};
    s=(struct source){.fail_id=ids[2]};
    c=loyal_cache_create_spans(larger,2,host,bytes,read_slot,read_many,&s);
    CHECK(c && loyal_cache_write_only(c, 32) && !loyal_cache_transfers(c) && !loyal_cache_age32(c));
    CHECK(loyal_cache_age32(c) && loyal_cache_prefill(c,0,1,ids,batch));
    const struct loyal_transfers *t=loyal_cache_transfers(c);
    CHECK(t && loyal_cache_route(c,0,ids,gate,down) && t->routes==0);
    s.fail_id=UINT32_MAX;
    for (int step=0; step<1286; ++step) {
        unsigned layer = step<2 || (step>=4 && step<1281) ? 0 : 1;
        CHECK(!loyal_cache_route(c,layer,ids,gate,down));
        for (int i=0;i<8;i++) {
            uint32_t actual;
            CHECK(gate[i][0] < 2*bytes && gate[i][0]%LOYAL_SLOT_BYTES==0);
            memcpy(&actual,gpu+gate[i][0],4);
            CHECK(actual==layer*256+ids[i]);
        }
    }
    CHECK(t->gpu_reads==0 && t->file==16 && t->routes==1286);
    /* Touch seven permanent slots. Leave the eighth idle for 32 tokens.
     * Each rotating set returns eight valid addresses across the exchange. */
    for (int step=0;step<1281;step++) {
        uint32_t mixed[8]={0,3,63,64,65,127,128,240};
        CHECK(!loyal_cache_route(c,0,mixed,gate,down));
        for (int i=0;i<8;i++) {
            uint32_t actual;
            CHECK(gate[i][0] < 2*bytes);
            memcpy(&actual,gpu+gate[i][0],4);
            CHECK(actual==mixed[i]);
        }
    }
    CHECK(t->gpu_reads==1 && t->gpu_writes==t->file+t->host_hit);
    CHECK(t->gpu_writes+t->gpu_hit==8*t->routes);
    loyal_cache_destroy(c);
    /* The longer policies must preserve all offsets past the first
     * 32-token threshold, then permit a single stale victim exchange. */
    CHECK(loyal_cache_age64(NULL));
    for (unsigned age=64;age<=128;age+=32) {
        c=loyal_cache_create_spans(larger,2,host,bytes,read_slot,read_many,&s);
        CHECK(c && loyal_cache_retention(c, 0) && loyal_cache_retention(c, 97));
        CHECK(!(age == 64 ? loyal_cache_age64(c) : loyal_cache_retention(c, age)));
        CHECK(loyal_cache_age32(c) && loyal_cache_age64(c));
        t=loyal_cache_transfers(c);
        CHECK(t && !loyal_cache_route(c,0,ids,gate,down));
        CHECK(!loyal_cache_route(c,0,ids,gate,down));
        for (unsigned step=1;step<=age*40;step++) {
            uint32_t mixed[8]={0,3,63,64,65,127,128,240};
            CHECK(!loyal_cache_route(c,0,mixed,gate,down));
            CHECK(t->gpu_reads == (step == age*40));
            for (int i=0;i<8;i++) {
                uint32_t actual;
                CHECK(gate[i][0] < 2*bytes);
                memcpy(&actual,gpu+gate[i][0],4);
                CHECK(actual==mixed[i]);
            }
        }
        CHECK(t->file == 9 && t->gpu_writes+t->gpu_hit==8*t->routes);
        loyal_cache_destroy(c);
    }
    free(host);
    free(gpu);
    return 0;
}
