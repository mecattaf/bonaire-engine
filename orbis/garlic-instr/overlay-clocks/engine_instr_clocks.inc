/* SPDX-License-Identifier: GPL-3.0-only
 * Optional diagnostic bundle; never replaces the primary control kernels.
 * This source is included after the original engine's dispatch helpers.
 */
#define GI_DIAG_SHA "fcabd3b377c3dcdda3be23233270d5dc0b63cac4267a0181468c971459c877a5"
#ifndef GI_DIAG_PATH
#define GI_DIAG_PATH "/data/garlic_instr/diagnostic-kernels.bin"
#endif
int engine_instr_clocks(Engine* e,const char* phase) {
    if (!(garlic_instr_flags() & GI_CLOCKS)) return 0;
    if (e->instr_profile_pending) { fail(e,"pending GPU work before clock probe");return -1; }
    const char* path=GI_DIAG_PATH;
    char hash[65];
    if (bnr_sha256_file(path,hash) || strcmp(hash,GI_DIAG_SHA)) {
        fail(e,"unsupported pinned diagnostic-kernels.bin missing or hash mismatch");return -1;
    }
    size_t bytes=0;uint8_t* data=read_file(path,&bytes);
    /* The whole file hash pins all offsets, code and descriptors. Recheck the
     * bytes actually loaded as well, so a file replacement cannot bypass it. */
    unsigned char digest[32];bnr_sha256 h;char actual[65];
    if (!data) { fail(e,"cannot read diagnostic bundle");return -1; }
    bnr_sha256_init(&h);bnr_sha256_update(&h,data,bytes);bnr_sha256_final(&h,digest);bnr_sha256_hex(digest,actual);
    if (strcmp(actual,GI_DIAG_SHA) || bytes<12 || memcmp(data,"PKRN",4)) {
        free(data);fail(e,"diagnostic bundle changed while loading");return -1;
    }
    uint32_t n=garlic_instr_u32(data+4),text_bytes=garlic_instr_u32(data+8);
    if (n!=3 || text_bytes!=3668 || bytes!=12ull+n*52ull+text_bytes) {
        free(data);fail(e,"diagnostic bundle layout mismatch");return -1;
    }
    const uint8_t* record=NULL;
    for (uint32_t i=0;i<n;i++) if (!memcmp(data+12+i*52,"clock_chain\0",12)) record=data+12+i*52;
    if (!record || garlic_instr_u32(record+32)!=2304 || garlic_instr_u32(record+36)!=11272257 ||
        garlic_instr_u32(record+40)!=140 || garlic_instr_u32(record+44)!=6 || garlic_instr_u32(record+48)!=4) {
        free(data);fail(e,"clock_chain ABI mismatch");return -1;
    }
    uint64_t top=e->next,text=gpu_alloc(e,text_bytes),arg=gpu_alloc(e,256),out=gpu_alloc(e,256);
    if (!text || !arg || !out) { e->next=top;free(data);fail(e,"unsupported clock scratch unavailable");return -1; }
    memcpy((void*)(uintptr_t)text,data+12+n*52,text_bytes);free(data);
    GpuKernel k={0};strcpy(k.name,"clock_chain");k.addr=text+2304;
    k.rsrc1=11272257;k.rsrc2=140;k.user_sgprs=6;k.kernarg_sgpr=4;
    const uint32_t loops[3]={32768,65536,131072};
    uint64_t wall[3]={0},start[3]={0},end[3]={0},sa[3]={0},sb[3]={0};
    unsigned complete=0;int status=-1;
    garlic_instr_clock_mode(1);
    for (unsigned i=0;i<3;i++) {
        memset((void*)(uintptr_t)out,0,256);memset((void*)(uintptr_t)arg,0,256);
        memcpy((void*)(uintptr_t)arg,&out,8);memcpy((void*)(uintptr_t)(arg+8),loops+i,4);
        begin(e);dispatch(e,&k,arg,1,64);
        uint64_t before=sceKernelReadTsc();
        if (submit(e)) goto done;
        uint64_t after=sceKernelReadTsc();
        volatile uint64_t* values=(volatile uint64_t*)(uintptr_t)out;
        start[i]=e->stamps[0];end[i]=e->stamps[1];sa[i]=values[0];sb[i]=values[1];
        if (!e->tsc_freq || after<=before || end[i]<=start[i] || sb[i]<=sa[i] || values[2]!=(uint64_t)loops[i]*64) {
            fail(e,"clock probe result/counter mismatch");goto done;
        }
        wall[i]=(uint64_t)((double)(after-before)*1e9/(double)e->tsc_freq);
        complete++;
        if (!i && wall[i]>250000000ull) { fail(e,"clock pilot exceeded conservative work envelope");goto done; }
    }
    if (wall[2]<=wall[0] || end[2]-start[2]<=end[0]-start[0] || sb[2]-sa[2]<=sb[0]-sa[0]) {
        fail(e,"clock probe slopes are not monotonic");goto done;
    }
    status=0;
done:
    garlic_instr_clock_mode(0);
    /* A timed-out probe retains both code and output until the app is stopped.
     * The shared pending flag blocks subsequent requests and scratch reuse. */
    if (!e->instr_profile_pending) e->next=top;
    if (status) return -1;
    return garlic_instr_clock_event(phase,loops,start,end,wall,sa,sb,complete,e->tsc_freq);
}
