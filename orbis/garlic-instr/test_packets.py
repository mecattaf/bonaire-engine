#!/usr/bin/env python3
"""Compile only inspected packet/allocation functions and compare their bytes.

No render node is opened and no command is submitted. Original and patched
dispatch functions execute against CPU arrays, through the bounded extractor.
"""
import argparse
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from engines.qwen35.tests.extract_donor import function

FUNCTIONS=("put","pkt3","set_sh","set_sh1","acquire","eop","dispatch")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--original",type=Path,required=True);p.add_argument("--patched",type=Path,required=True)
    p.add_argument("--cc",default="cc");p.add_argument("--qemu",type=Path)
    a=p.parse_args()
    old=(a.original/"chat/engine.c").read_text();new=(a.patched/"chat/engine.c").read_text()
    names=re.compile(r"\b("+"|".join(FUNCTIONS)+r")\b")
    originals="\n\n".join(names.sub(lambda m:"original_"+m.group(),function(old,name)) for name in FUNCTIONS)
    changed="\n\n".join(function(new,name) for name in FUNCTIONS)
    allocations="\n\n".join(function(new,name) for name in ("gpu_alloc","engine_instr_profile_idle","engine_instr_profile_open","engine_instr_profile_close"))
    defines="\n".join(line for line in old.splitlines() if re.match(r"#define (SH_|EV_|COHER_|EOP_|LABEL_)",line))
    harness=r'''
#include "engine.h"
#include "garlic_instr.h"
#include <assert.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
int api_send(int fd,const char *p,size_t n) { (void)fd;(void)p;(void)n;return 0; }
void say(const char *fmt,...) { (void)fmt; }
int swar_fixed=-1;
'''+defines+"\n"+originals+"\n"+changed+"\n"+allocations+r'''
int main(void) {
    Engine original={0},patched={0};
    uint32_t a[1024]={0},b[1024]={0};
    original.dcb=a;original.dcb_cap=1024;patched.dcb=b;patched.dcb_cap=1024;
    GpuKernel kernel={"rmsnorm",0x12345678000ull,0x11223344,0x55667788,6,4};
    original_dispatch(&original,&kernel,0x87654321000ull,17,256);
    dispatch(&patched,&kernel,0x87654321000ull,17,256);
    assert(original.ndw==patched.ndw);
    assert(!memcmp(a,b,original.ndw*4));
    uint64_t *stamps=calloc(2*GI_PROFILE_CAPACITY,sizeof(*stamps));assert(stamps);
    GarlicInstrRequest request={0};request.flags=GI_EXT|GI_PROFILE|GI_MTP_OFF|GI_NO_STOPS;request.max_seq=8192;request.n=2;request.max_new=2;
    assert(!garlic_instr_begin(&request,7,8192,1,stamps));
    garlic_instr_profile_submission();garlic_instr_context(9,123,1,"decode");
    patched.ndw=0;memset(b,0,sizeof(b));
    dispatch(&patched,&kernel,0x87654321000ull,17,256);
    assert(patched.ndw==original.ndw+12);
    assert(!memcmp(a,b+6,original.ndw*4));
    uint64_t base=(uint64_t)(uintptr_t)stamps;
    assert(b[0]==0xc0044700u && b[1]==EV_BOTTOM_OF_PIPE_TS);
    assert(b[2]==(uint32_t)base);
    assert(b[3]==((uint32_t)((base>>32)&0xffffu)|(3u<<29)));
    assert(b[original.ndw+6]==0xc0044700u);
    assert(b[original.ndw+8]==(uint32_t)(base+8));
    garlic_instr_end();free(stamps);
    Engine memory={0};memory.mem=calloc(1,2u<<20);assert(memory.mem);memory.mem_size=2u<<20;memory.next=12345;
    uint64_t top=memory.next;
    assert(engine_instr_profile_open(&memory));
    uint64_t allocated=memory.next;
    memory.instr_profile_pending=1;
    assert(!engine_instr_profile_idle(&memory));
    engine_instr_profile_close(&memory);
    assert(memory.next==allocated && memory.instr_profile_va); /* GPU still owns storage */
    assert(!engine_instr_profile_open(&memory));
    memory.instr_profile_pending=0;
    engine_instr_profile_close(&memory);
    assert(memory.next==top && !memory.instr_profile_va);
    memory.mem_size=128;
    assert(!engine_instr_profile_open(&memory));assert(memory.next==top);
    free(memory.mem);
    printf("off-mode packet bytes identical (%u dwords); profile adds only two EOP packets; pending storage retained\n",original.ndw);
    return 0;
}
'''
    with tempfile.TemporaryDirectory(prefix="bgi-packets-") as temp:
        source=Path(temp)/"packets.c";binary=Path(temp)/"packets";source.write_text(harness)
        subprocess.run([a.cc,"-std=gnu99","-O1","-march=btver2","-Wall","-Wextra","-Werror","-Wno-unused-function",
                        "-I",str(a.patched/"chat"),str(source),str(a.patched/"chat/garlic_instr.c"),
                        str(a.patched/"chat/garlic_instr_hash.c"),
                        *([str(a.patched/"chat/garlic_instr_inputs.c")] if (a.patched/"chat/garlic_instr_inputs.c").exists() else []),"-o",str(binary)],check=True)
        subprocess.run([str(binary)],check=True)
        if a.qemu:
            subprocess.run([str(a.qemu),"-cpu","qemu64,avx=on,xsave=on,sse4.1=on,sse4.2=on,ssse3=on,f16c=on,bmi1=on,sse4a=on",str(binary)],check=True)

if __name__=="__main__":main()
