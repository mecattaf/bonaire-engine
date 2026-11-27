#!/usr/bin/env python3
"""Generate optional patch 0003 against the frozen two-patch instrumentation."""
import argparse
import hashlib
from pathlib import Path
import shutil
import subprocess

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--donor',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();d=a.donor.resolve();root=Path(__file__).parent
    expected=[root/name for name in (root/'series').read_text().splitlines() if name and not name.startswith('#')]
    if len(expected)!=2:raise RuntimeError('expected frozen two-patch base')
    subprocess.run(['git','-C',str(d),'add','chat'],check=True)
    def edit(name,old,new):
        path=d/'chat'/name;raw=path.read_bytes();crlf=b'\r\n' in raw
        text=raw.decode().replace('\r\n','\n')
        if text.count(old)!=1:raise RuntimeError('ambiguous anchor '+name+' '+repr(old[:90]))
        text=text.replace(old,new,1);path.write_bytes(text.replace('\n','\r\n').encode() if crlf else text.encode())
    edit('engine.c','#include "garlic_instr_inputs.h"','#include "garlic_instr_inputs.h"\n#include "garlic_instr_hash.h"')
    edit('engine.c','if (garlic_instr_flags() & GI_PROFILE) e->instr_profile_pending=1;',
         'if (garlic_instr_flags() & (GI_PROFILE|GI_CLOCKS)) e->instr_profile_pending=1;')
    edit('engine.h','int engine_instr_export_inputs(Engine* e);','int engine_instr_export_inputs(Engine* e);\nint engine_instr_clocks(Engine* e,const char* phase);')
    with (d/'chat/engine.c').open('a') as f:f.write('\n#include "engine_instr_clocks.inc"\n')
    shutil.copy2(root/'overlay-clocks/engine_instr_clocks.inc',d/'chat/engine_instr_clocks.inc')
    edit('garlic_instr.c','    if (r->flags & GI_CLOCKS) { emit("e unsupported SCLK probe is not implemented\\n"); return -1; }','    clock_mode=0;')
    edit('garlic_instr.c','int garlic_instr_begin(', 'static int clock_mode;\nint garlic_instr_begin(')
    edit('garlic_instr.c',r'\"full_rows\",\"profile\"]',r'\"full_rows\",\"profile\",\"clocks\"]')
    edit('garlic_instr.c','int garlic_instr_flags(void) { return active ? (int)request.flags : 0; }',
         'int garlic_instr_flags(void) { return active ? (int)(clock_mode ? request.flags & ~GI_PROFILE : request.flags) : 0; }\nvoid garlic_instr_clock_mode(int value) { clock_mode=!!value; }')
    edit('garlic_instr.c','if (active) gpu_seconds+=seconds;','if (active && !clock_mode) gpu_seconds+=seconds;')
    with (d/'chat/garlic_instr.c').open('a') as f:f.write((root/'overlay-clocks/garlic_instr_clocks.inc').read_text())
    edit('garlic_instr.h','void garlic_instr_end(void);',
         'void garlic_instr_end(void);\nvoid garlic_instr_clock_mode(int value);\nint garlic_instr_clock_event(const char* phase,const uint32_t loops[3],const uint64_t start[3],const uint64_t end[3],const uint64_t wall[3],const uint64_t sa[3],const uint64_t sb[3],unsigned complete,uint64_t tsc_hz);')
    edit('api_run.inc','    if (ir.flags & (GI_MTP_OFF|GI_MTP_ON)) raw_invalidate();',
         '''    if (engine_instr_clocks(&eng,"before")) {
        snprintf(line,sizeof(line),"e %s\\n",eng.error);raw_line(fd,line);
#ifdef GARLIC_SPEC
        spec_kmax(instr_old_k);
#endif
        garlic_instr_end();engine_instr_profile_close(&eng);return;
    }
    if (ir.flags & (GI_MTP_OFF|GI_MTP_ON)) raw_invalidate();''')
    edit('api_run.inc','    double dt = now() - t1;','    double dt = now() - t1;\n    if (!error && engine_instr_clocks(&eng,"after")) error=1;')
    subprocess.run(['git','-C',str(d),'add','-N','chat/engine_instr_clocks.inc'],check=True)
    a.out.write_bytes(subprocess.check_output(['git','-C',str(d),'diff','--binary','--','chat']))
    print(a.out,hashlib.sha256(a.out.read_bytes()).hexdigest())

if __name__=='__main__':main()
