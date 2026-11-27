#!/usr/bin/env python3
"""Prove exact memory-to-file fixture export and corruption rejection on host."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import tempfile

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--patched-source",type=Path,required=True)
    p.add_argument("--cc",default="cc");a=p.parse_args();source=a.patched_source.resolve()
    with tempfile.TemporaryDirectory(prefix="bgi-inputs-") as temp:
        root=Path(temp);fixture_dir=root/"fixtures"
        test=root/"inputs.c";binary=root/"inputs"
        test.write_text(r'''
#include "garlic_instr_inputs.h"
#include "garlic_instr_hash.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
int swar_fixed=-1;
int main(void) {
    float rope[4]={-0.0f,1.0f,2.5f,-3.75f};
    assert(!garlic_instr_export_rope(rope,2,2));
    assert(!garlic_instr_export_rope(rope,2,2));
    GpuKernel kernel={"mm_q4i_rows",0,0,0,6,4};Engine engine={0};
    engine.pf_rows=32;engine.yp_rows=12416;engine.swar_n=1;engine.pf_nmm=1;
    engine.swar_tab[0].rows=128;engine.swar_tab[0].cols=32;engine.swar_tab[0].fmt=6;
    for(unsigned i=0;i<4;i++)engine.swar_tab[0].v[i]=(uint8_t)i;
    engine.pf_mm[0].rows=128;engine.pf_mm[0].cols=32;engine.pf_mm[0].fmt=3;
    engine.pf_mm[0].r[0]=16;engine.pf_mm[0].r[1]=8;
    engine.pf_mm[0].k[0]=engine.pf_mm[0].k[1]=&kernel;
    assert(!garlic_instr_export_tuning(&engine));
    puts(garlic_instr_inputs_json());
    char sha[65],path[512];bnr_sha256 hash;unsigned char bytes[32];
    bnr_sha256_init(&hash);bnr_sha256_update(&hash,rope,sizeof(rope));bnr_sha256_final(&hash,bytes);bnr_sha256_hex(bytes,sha);
    snprintf(path,sizeof(path),GI_INPUT_DIR "/rope.%s.f32",sha);
    FILE *file=fopen(path,"wb");assert(file);assert(fputc('X',file)!=EOF);assert(!fclose(file));
    assert(garlic_instr_export_rope(rope,2,2)==-1); /* never overwrite a corrupt existing receipt */
    engine.swar_n=25;assert(garlic_instr_export_tuning(&engine)==-1);
    return 0;
}
''')
        subprocess.run([a.cc,"-std=gnu99","-march=btver2","-O1","-Wall","-Wextra","-Werror",
                        '-DGI_INPUT_DIR="'+str(fixture_dir)+'"',"-I",str(source/"chat"),str(test),
                        str(source/"chat/garlic_instr_inputs.c"),str(source/"chat/garlic_instr_hash.c"),"-o",str(binary)],check=True)
        result=json.loads(subprocess.check_output([str(binary)],text=True))
        expected=struct.pack("<4f",-0.0,1.0,2.5,-3.75)
        assert result["rope"]["sha256"]==hashlib.sha256(expected).hexdigest()
        assert result["rope"]["bytes"]==16 and result["rope"]["positions"]==2 and result["rope"]["dimensions"]==2
        tuning=Path(result["tuning"]["file"]).read_bytes()
        assert hashlib.sha256(tuning).hexdigest()==result["tuning"]["sha256"]
        table=json.loads(tuning)
        assert table["swar_fixed"]==-1 and table["pf_rows"]==32 and table["yp_rows"]==12416
        assert table["swar"]==[{"rows":128,"cols":32,"fmt":6,"variants":[0,1,2,3]}]
        assert table["mm"][0]["kernels"]==["mm_q4i_rows","mm_q4i_rows"]
        print("exact RoPE/tuning bytes, shape/hash receipts, idempotence and corrupt-file rejection pass")

if __name__=="__main__":main()
