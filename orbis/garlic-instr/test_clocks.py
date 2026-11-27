#!/usr/bin/env python3
"""Test the real optional clock loader with CPU-only submit emulation.

No driver or render node is opened. The emulation validates argument/dimension
and bounded-loop contracts, failure retention, exact bundle checks, and raw
event serialization; it supplies no hardware qualification evidence.
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import shutil
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from engines.qwen35.tests.extract_donor import function

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--patched-source',type=Path,required=True);p.add_argument('--bundle',type=Path,required=True)
    p.add_argument('--cc',default='cc');p.add_argument('--qemu',type=Path)
    a=p.parse_args();source=a.patched_source
    allocation=function((source/'chat/engine.c').read_text(),'gpu_alloc')
    harness=r'''
#include "engine.h"
#include "garlic_instr.h"
#include "garlic_instr_hash.h"
#include <assert.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static char wire[16000];static size_t used;static uint64_t ticks,arg;static int timeout;static unsigned submissions;
int swar_fixed=-1;
int api_send(int fd,const char* p,size_t n) { (void)fd;assert(used+n<sizeof(wire));memcpy(wire+used,p,n);used+=n;wire[used]=0;return 0; }
void say(const char* fmt,...) { (void)fmt; }
static void fail(Engine* e,const char* fmt,...) { va_list ap;va_start(ap,fmt);vsnprintf(e->error,sizeof(e->error),fmt,ap);va_end(ap); }
static uint8_t* read_file(const char* path,size_t* bytes) {
    FILE* f=fopen(path,"rb");if(!f)return NULL;assert(!fseek(f,0,SEEK_END));long n=ftell(f);assert(n>0);rewind(f);
    uint8_t* p=malloc((size_t)n);assert(p);assert(fread(p,1,(size_t)n,f)==(size_t)n);fclose(f);*bytes=(size_t)n;return p;
}
static uint64_t sceKernelReadTsc(void) { return ticks; }
static void begin(Engine* e) { (void)e;assert(!(garlic_instr_flags() & GI_PROFILE)); }
static void dispatch(Engine* e,const GpuKernel* k,uint64_t args,unsigned groups,unsigned threads) {
    (void)e;assert(!strcmp(k->name,"clock_chain"));assert(k->rsrc1==11272257&&k->rsrc2==140&&k->user_sgprs==6&&k->kernarg_sgpr==4);
    assert(groups==1&&threads==64);arg=args;
}
static int submit(Engine* e) {
    uint32_t loops;uint64_t out;memcpy(&out,(void*)(uintptr_t)arg,8);memcpy(&loops,(void*)(uintptr_t)(arg+8),4);
    assert(loops==(32768u<<(submissions%3)));submissions++;
    if(timeout){e->instr_profile_pending=1;fail(e,"mock timeout");return -1;}
    e->stamps[0]=1000;e->stamps[1]=1000+loops*32ull;
    uint64_t* values=(uint64_t*)(uintptr_t)out;values[0]=2000;values[1]=2000+loops*256ull;values[2]=loops*64ull;
    ticks+=loops*512ull;return 0;
}
'''+allocation+'\n#include "engine_instr_clocks.inc"\n'+r'''
int main(void) {
    Engine e={0};e.mem=calloc(1,1u<<20);assert(e.mem);e.mem_size=1u<<20;e.next=12345;e.tsc_freq=1600000000ull;
    uint64_t stamps[2]={0};e.stamps=stamps;uint64_t top=e.next;
    assert(!engine_instr_clocks(&e,"before") && e.next==top && !submissions);
    GarlicInstrRequest r={0};r.flags=GI_EXT|GI_CLOCKS|GI_MTP_OFF;r.max_seq=8192;r.n=2;r.max_new=2;
    assert(!garlic_instr_begin(&r,7,8192,1,NULL));
    assert(!engine_instr_clocks(&e,"before"));assert(e.next==top&&submissions==3);
    assert(!engine_instr_clocks(&e,"after"));assert(e.next==top&&submissions==6);
    assert(strstr(wire,"\"sclk_counter_mhz_candidate\":800"));assert(strstr(wire,"\"calibrated\":false"));
    fwrite(wire,1,used,stdout);
    FILE* changed=fopen(GI_DIAG_PATH,"r+b");assert(changed);assert(fputc('X',changed)!=EOF);assert(!fclose(changed));
    assert(engine_instr_clocks(&e,"before")==-1 && e.next==top && submissions==6);
    changed=fopen(GI_DIAG_PATH,"r+b");assert(changed);assert(fputc('P',changed)!=EOF);assert(!fclose(changed));
    timeout=1;assert(engine_instr_clocks(&e,"before")==-1);assert(e.instr_profile_pending&&e.next>top);
    uint64_t held=e.next;assert(engine_instr_clocks(&e,"after")==-1&&e.next==held);
    garlic_instr_end();e.instr_profile_pending=0;free(e.mem);return 0;
}
'''
    with tempfile.TemporaryDirectory(prefix='bgi-clock-host-') as temp:
        src=Path(temp)/'clock.c';binary=Path(temp)/'clock';src.write_text(harness)
        bundle=Path(temp)/'diagnostic-kernels.bin';shutil.copy2(a.bundle,bundle)
        subprocess.run([a.cc,'-std=gnu99','-O1','-march=btver2','-Wall','-Wextra','-Werror','-Wno-unused-function',
                        '-DGI_DIAG_PATH='+json.dumps(str(bundle)),'-I',str(source/'chat'),str(src),
                        str(source/'chat/garlic_instr.c'),str(source/'chat/garlic_instr_hash.c'),str(source/'chat/garlic_instr_inputs.c'),'-o',str(binary)],check=True)
        output=subprocess.check_output([str(binary)])
        from bench.grw1 import Response
        response=Response()
        for line in output.splitlines(keepends=True):response.ingest(line)
        assert [p['phase'] for p in response.clock_probes]==['before','after']
        if a.qemu:
            subprocess.run([str(a.qemu),'-cpu','qemu64,avx=on,xsave=on,sse4.1=on,sse4.2=on,ssse3=on,f16c=on,bmi1=on,sse4a=on',str(binary)],check=True,stdout=subprocess.DEVNULL)
    print('CPU-only clock loader, raw counters, bundle ABI and timeout retention pass')

if __name__=='__main__':main()
