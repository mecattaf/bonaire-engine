#!/usr/bin/env python3
"""R3 on exact published tensor bytes after the named R1/R2 gates.

Frozen criterion: packed GEMV against FP64 accumulation of exactly decoded
published weights, NMSE<=1e-7. Tensor digests must match the all-block R1
receipt before GPU use. PTQ additionally requires model-specific R2 pass.
"""
import argparse
import ctypes as c
import hashlib
import json
from pathlib import Path
import socket
import sys

import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'tools/compile'))
from lab_hip import Hip,ptq_case
from references.kquant_codec import decode as decode_kquant


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source',type=Path,required=True);p.add_argument('--inventory',type=Path,required=True)
    p.add_argument('--r1',type=Path,required=True);p.add_argument('--r2',type=Path)
    p.add_argument('--module',type=Path,required=True);p.add_argument('--manifest',type=Path,required=True)
    p.add_argument('--tensor',action='append',required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    if socket.gethostname()!='strix-coordinator':p.exit(30,'Strix only\n')
    info=json.loads(a.inventory.read_text());proof=json.loads(a.r1.read_text());module=json.loads(a.manifest.read_text())
    if proof.get('status')!='pass' or proof.get('gate')!='B0-R1':raise ValueError('R1 must pass before real-byte GPU use')
    source=info['source'];matching=[s for s in proof['sources'] if s['file']==source['file']]
    if len(matching)!=1 or matching[0]['sha256']!=source['published_sha256']:raise ValueError('R1 source differs')
    if module['target']!='gfx1151' or module['wavefront_size']!=64:raise ValueError('wrong lab target')
    if hashlib.sha256(a.module.read_bytes()).hexdigest()!=module['module_sha256']:raise ValueError('module hash mismatch')
    table={t['name']:t for t in info['tensors']};r1={t['name']:t for t in proof['tensors']}
    selected=[table[name] for name in a.tensor]
    if any(t['codec']=='PTQ1_0' for t in selected):
        if not a.r2:raise ValueError('PTQ real bytes require R2')
        r2=json.loads(a.r2.read_text())
        if r2.get('status')!='pass' or not any(s.get('sha256')==source['published_sha256'] for s in r2.get('sources',[])):
            raise ValueError('R2 did not qualify this source')
    result=dict(schema_version=1,gate='B3-R3-real-tensors',status='running',evidence_location='gfx1151-wave64-lab',
                source=source,source_sha256=module['source_sha256'],module_sha256=module['module_sha256'],cases=[])
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n')
    hip=Hip('/nix/store/v3d00ng6wksn9ygxzbbn1nshxbnsxfq5-clr-7.2.3/lib/libamdhip64.so');hip.load(a.module)
    try:
        with a.source.open('rb') as f:
            for tensor in selected:
                if tensor['bytes']>100<<20 or len(tensor['dims'])!=2:raise ValueError('lab tensor exceeds bounded matrix policy')
                f.seek(tensor['absolute_offset']);raw=f.read(tensor['bytes'])
                digest=hashlib.sha256(raw).hexdigest()
                if digest!=r1[tensor['name']]['source_sha256']:raise ValueError('tensor bytes changed after R1')
                columns,rows=tensor['dims']
                if tensor['codec']=='PTQ1_0':
                    cases=ptq_case(hip,rows,columns,module,raw_input=raw)
                else:
                    codec=tensor['codec'];values=decode_kquant(raw,codec).reshape(rows,columns)
                    rng=np.random.default_rng(rows+columns);x=rng.uniform(-1,1,columns).astype(np.float32)
                    reference=values.astype(np.float64)@x.astype(np.float64)
                    w=hip.buffer(np.frombuffer(raw,dtype=np.uint8));av=hip.buffer(x)
                    out=np.full(rows,np.nan,dtype=np.float32);ov=hip.buffer(out)
                    symbol={'Q4_K':'q4k_mv','Q6_K':'q6k_mv'}[codec]
                    hip.launch(symbol,rows,64,[w,av,ov,c.c_uint(rows),c.c_uint(columns)]);hip.read(ov,out)
                    error=out.astype(np.float64)-reference
                    nmse=float(np.sum(error*error)/max(np.sum(reference*reference),1e-30))
                    cases=[dict(kernel=symbol,rows=rows,columns=columns,nmse=nmse,pass_gate=nmse<=1e-7)]
                    hip.release_buffers()
                for case in cases:
                    case.update(tensor=tensor['name'],tensor_sha256=digest,codec=tensor['codec'])
                result['cases'].extend(cases)
                a.output.write_text(json.dumps(result,indent=2)+'\n')
        result['status']='pass' if all(c['pass_gate'] for c in result['cases']) else 'fail'
    finally:
        hip.close();a.output.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(dict(status=result['status'],cases=len(result['cases']))))
    return 0 if result['status']=='pass' else 10


if __name__=='__main__':raise SystemExit(main())
