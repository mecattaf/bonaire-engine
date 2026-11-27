#!/usr/bin/env python3
"""Per-backedge-span instruction counts from pinned Bonaire assembly.

Derived from the k11 study count2.py. A lexical loop span is not a dynamic
instruction count: nested loops and alternate paths remain explicit. Only the
three pinned PTQ microkernel main loops have a source-verified128weights/lane
normalization. No clock, bandwidth, bank-conflict, or console claim follows.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re

PTQ_SHA='775b4017efe905e9a40e6c7772c17cd962c367802542d5800bcc56b06ac9bce7'


def classify(op):
    if op.startswith('v_'):return 'VALU'
    if op.startswith(('s_load','s_buffer_load')):return 'SMEM'
    if op.startswith('s_waitcnt'):return 'WAIT'
    if op.startswith(('s_cbranch','s_branch')):return 'BR'
    if op.startswith('s_'):return 'SALU'
    if op.startswith('ds_'):return 'LDS'
    if op.startswith('buffer_load'):return 'VMEM_ld'
    if op.startswith('buffer_store'):return 'VMEM_st'
    return None


def counts(lines):
    classes=Counter();ops=Counter()
    for line in lines:
        token=line.strip().split(';',1)[0].split()
        if token and (kind:=classify(token[0])):
            classes[kind]+=1;ops[token[0]]+=1
    return dict(classes),dict(ops)


def parse(assembly,source_sha):
    kernels={};current=None
    for line in assembly.splitlines():
        if m:=re.match(r'^([A-Za-z0-9_]+):\s+; @',line):current=m.group(1);kernels[current]=[]
        if current is not None:
            kernels[current].append(line)
            if line.startswith('.Lfunc_end'):current=None
    result={}
    for name,lines in kernels.items():
        labels={m.group(1):i for i,line in enumerate(lines) if (m:=re.match(r'^(\.LBB[0-9_]+):',line))}
        loops=[]
        for i,line in enumerate(lines):
            m=re.search(r'\s(s_cbranch_\w+|s_branch)\s+(\.LBB[0-9_]+)',line)
            if m and m.group(2) in labels and labels[m.group(2)]<i:
                start=labels[m.group(2)];classes,ops=counts(lines[start:i+1])
                loops.append(dict(header=m.group(2),backedge_line=i+1,span_start_line=start+1,
                                  counts=classes,opcodes=ops))
        whole,_=counts(lines)
        record=dict(whole_function=whole,backedge_spans=loops)
        if source_sha==PTQ_SHA and name in ('ta_mv','ta2_mv','tb_mv'):
            if len(loops)!=1:raise ValueError('pinned PTQ main-loop structure changed')
            loop=loops[0];loop['weights_per_lane_iteration']=128
            loop['VALU_per_weight']=loop['counts'].get('VALU',0)/128
            loop['LDS_per_weight']=loop['counts'].get('LDS',0)/128
            record['normalization_scope']='main loop only; prologue/table construction and final reduction excluded'
        result[name]=record
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('assembly',type=Path)
    p.add_argument('--manifest',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    raw=a.assembly.read_bytes();m=json.loads(a.manifest.read_text());digest=hashlib.sha256(raw).hexdigest()
    if (m['target']!='gfx704' or m['compiler']['version']!='clang version 21.1.8' or
        m['audit']['assembly_sha256']!=digest):raise ValueError('assembly/compiler manifest binding differs')
    result=dict(schema_version=1,kind='static-backedge-span-counts',assembly_sha256=digest,
                source_sha256=m['source_sha256'],bundle_sha256=m['bundle_sha256'],compiler=m['compiler'],
                limitation='Lexical span counts. Not dynamic cycles or throughput; nested spans may overlap.',
                kernels=parse(raw.decode(),m['source_sha256']))
    names={k['name'] for k in m['kernels']}
    if not names<=set(result['kernels']):raise ValueError('assembly lacks manifest kernels')
    result['non_entry_functions']=sorted(set(result['kernels'])-names)
    result['kernels']={k:v for k,v in result['kernels'].items() if k in names}
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:[{x:y for x,y in loop.items() if x.endswith('_per_weight')} for loop in v['backedge_spans']]
                      for k,v in result['kernels'].items()}))


if __name__=='__main__':main()
