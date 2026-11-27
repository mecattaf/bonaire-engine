#!/usr/bin/env python3
"""Generate patch 0002 on a disposable checkout with frozen patch 0001 applied."""
from pathlib import Path
import argparse
import hashlib
import shutil
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from engines.qwen35.tests.extract_donor import function

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--profile-donor",type=Path,required=True);p.add_argument("--out",type=Path,required=True)
    a=p.parse_args();donor=a.profile_donor.resolve()
    first=Path(__file__).parent/"patches/0001-bgi1-instrumentation.patch"
    diff=subprocess.check_output(["git","-C",str(donor),"diff","--binary","HEAD","--","chat"])
    if hashlib.sha256(diff).hexdigest()!=hashlib.sha256(first.read_bytes()).hexdigest():
        p.error("checkout must contain exactly the frozen profile patch against its donor")
    subprocess.run(["git","-C",str(donor),"add","chat"],check=True)
    def edit(name,old,new):
        path=donor/name;raw=path.read_bytes();crlf=raw.count(b"\r\n")>raw.count(b"\n")//2
        text=raw.decode().replace("\r\n","\n")
        if text.count(old)!=1:raise RuntimeError("ambiguous anchor: "+name+" "+repr(old[:80]))
        text=text.replace(old,new,1);path.write_bytes(text.replace("\n","\r\n").encode() if crlf else text.encode())
    edit("chat/engine.c",'#include "garlic_instr.h"','#include "garlic_instr.h"\n#include "garlic_instr_inputs.h"')
    edit("chat/engine.h",'void engine_instr_profile_close(Engine* e);','void engine_instr_profile_close(Engine* e);\nint engine_instr_export_inputs(Engine* e);')
    edit("chat/engine.c",'    garlic_instr_kv(e->tq,e->tq16,e->tq_split!=0,e->qwen35);',
         '''    if (garlic_instr_export_rope((const void*)(uintptr_t)e->rope,e->max_seq,e->rope_dim)) {
        fail(e,"cannot export exact control RoPE fixture");return -1;
    }
    garlic_instr_kv(e->tq,e->tq16,e->tq_split!=0,e->qwen35);''')
    edit("chat/garlic_instr.c",'#include "garlic_instr_hash.h"','#include "garlic_instr_hash.h"\n#include "garlic_instr_inputs.h"')
    edit("chat/garlic_instr.c",'char line[1600], fw_text[32];','char line[2200], fw_text[32];')
    edit("chat/garlic_instr.c",r'\"eop_calibrated\":false,\"artifacts\":',r'\"eop_calibrated\":false,\"input_fixtures\":%s,\"artifacts\":')
    edit("chat/garlic_instr.c",'active_v_int8,hashes[0]','active_v_int8,garlic_instr_inputs_json(),hashes[0]')
    edit("chat/api_run.inc",'    volatile uint64_t* profile_words=',
         '    if (engine_instr_export_inputs(&eng)) { raw_line(fd,"e cannot export exact tuning fixture\\n"); return; }\n    volatile uint64_t* profile_words=')
    with (donor/"chat/engine.c").open("a") as f:
        f.write('\nint engine_instr_export_inputs(Engine* e) { return garlic_instr_export_tuning(e); }\n')
    for src in (Path(__file__).parent/"overlay-inputs").glob("*.[ch]"):shutil.copy2(src,donor/"chat"/src.name)
    subprocess.run(["git","-C",str(donor),"add","-N","chat/garlic_instr_inputs.c","chat/garlic_instr_inputs.h"],check=True)
    patch=subprocess.check_output(["git","-C",str(donor),"diff","--binary","--","chat"])
    a.out.write_bytes(patch);print(a.out)

if __name__=="__main__":main()
