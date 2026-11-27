#!/usr/bin/env python3
"""Run pinned donor API tests with repaired mock fields, plus BGI1 cases.

Only the test scaffold is adapted. api_proto.c and patched api_run.inc are
the real donor source; no inference or GPU call is made. Run under runtime-test.
"""
import argparse
from pathlib import Path
import shutil
import subprocess
import tempfile

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--patched-source",type=Path,required=True)
    p.add_argument("--cc",default="cc")
    p.add_argument("--qemu",type=Path)
    a=p.parse_args(); source=a.patched_source.resolve()
    with tempfile.TemporaryDirectory(prefix="bgi-host-") as temp:
        out=Path(temp)
        body=(source/"tests/api_run_test.c").read_text()
        body=body.replace('#include "api.h"','#include "api.h"\n#include "garlic_instr.h"')
        body=body.replace('    char error[160];','    char error[160];\n    uint32_t max_seq; int maple, neo;')
        body=body.replace('static MockEngine eng = {1, 4096, 1005, EOS2, ""};','static MockEngine eng = {1, 4096, 1005, EOS2, "", 0, 0, 0};')
        body=body.replace('    int dummy;','    uint32_t n_vocab;')
        body=body.replace('static Tokenizer tok;','static Tokenizer tok = {4096};')
        body=body.replace('static void say(const char* fmt, ...)', 'void say(const char* fmt, ...)')
        helpers='''
static int engine_state_copy(MockEngine *e,uint64_t from,int save) { (void)e;(void)from;(void)save;return 0; }
int swar_fixed=-1;
static int engine_instr_export_inputs(MockEngine *e) { (void)e;return 0; }
static int engine_instr_profile_idle(const MockEngine *e) { (void)e;return 1; }
static volatile uint64_t* engine_instr_profile_open(MockEngine *e) { (void)e;return NULL; }
static void engine_instr_profile_close(MockEngine *e) { (void)e; }
static int engine_instr_clocks(MockEngine *e,const char *phase) {
    (void)phase;if (!(garlic_instr_flags() & GI_CLOCKS)) return 0;
    strcpy(e->error,"unsupported SCLK fixture not present in API-only mock");return -1;
}
static int mock_kmax=2;
static int spec_kmax(int k) { int old=mock_kmax; if(k>=0) { mock_kmax=k;spec_on=k>0; } return old; }
static int spec_instr_ready(void) { return 1; }
static int spec_instr_metrics(void) { return garlic_instr_metrics(0,0,0); }
static void spec_stats_reset(void) {}
'''
        body=body.replace('#include "api_run.inc"',helpers+'\n#include "api_run.inc"')
        extra='''
static void raw_put(uint8_t *p,uint32_t n) { for(int i=0;i<4;i++) p[i]=(uint8_t)(n>>(i*8)); }
static void test_instrumented_raw(int mtp) {
    static const uint32_t sc[]={17,IM_END,23,24,25};
    uint8_t b[52]={0}; memcpy(b,"GRW1",4); raw_put(b+4,2);raw_put(b+8,3);raw_put(b+16,17);
    raw_put(b+24,GI_EXT|GI_NO_CACHE|GI_NO_STOPS|(mtp?GI_MTP_ON:GI_MTP_OFF));
    memcpy(b+28,"BGI1",4);raw_put(b+32,8192);raw_put(b+36,1);raw_put(b+44,1);raw_put(b+48,2);
    ApiJob job={0};job.body=(char*)b;job.body_len=sizeof(b);job.fd=7;
    eng.max_seq=eng.ctx_limit=8192; script=sc;script_len=5;script_k=0;engine_calls=0;
    stop_at=-1;wire_n=0;wire[0]=0;sends_left=-1;wire_fail=0;spec_on=0;mock_kmax=0;
    api_raw_job(&job);
    CHECK(strstr(wire,"\\\"protocol\\\":\\\"BGI1\\\"")!=NULL);
    CHECK(strstr(wire,"d length 3")!=NULL);
    CHECK(strstr(wire,"stop 1")==NULL);
    CHECK(strstr(wire,"1001")!=NULL); /* EOS emitted as ordinary token */
    CHECK(mock_kmax==0); /* per-request MTP override restored */
    CHECK(!garlic_instr_flags());
    raw_put(b+24,GI_EXT|GI_CLOCKS);wire_n=0;wire[0]=0;
    api_raw_job(&job);CHECK(strstr(wire,"e unsupported SCLK")!=NULL);
    CHECK(!garlic_instr_flags());
}
'''
        body=body.replace('int main(void) {',extra+'\nint main(void) {')
        body=body.replace('    printf("%d checks, %d failed\\n", checks, fails);','    test_instrumented_raw(0);\n    test_instrumented_raw(1);\n    printf("%d checks, %d failed\\n", checks, fails);')
        test=out/"api_run_test.c";test.write_text(body)
        flags=[a.cc,"-std=gnu99","-march=btver2","-O1","-g","-Wall","-Wextra","-Wno-unused-function","-I",str(source/"chat")]
        for name,inputs in (
            ("api_proto_test",[source/"tests/api_proto_test.c",source/"chat/api_proto.c"]),
            ("api_run_test",[test,source/"chat/api_proto.c",source/"chat/garlic_instr.c",source/"chat/garlic_instr_hash.c"]+
                             ([source/"chat/garlic_instr_inputs.c"] if (source/"chat/garlic_instr_inputs.c").exists() else []))):
            binary=out/name
            subprocess.run([*flags,*map(str,inputs),"-o",str(binary)],check=True)
            subprocess.run([str(binary)],check=True)
            if a.qemu:
                subprocess.run([str(a.qemu),"-cpu","Opteron_G5,avx2=off,fma=off,fma4=off,bmi2=off",str(binary)],check=True)

if __name__=="__main__":main()
