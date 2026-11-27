#!/usr/bin/env python3
"""B0-R2: actual published sign vectors, ordered F32 reference, bit identity.

Require equal PTQ/PQ transform metadata and every sign exactly +/-1. Verify
forward H(Dx) and inverse D(Hx) for every published sign width at1024/4096,
with deterministic impulse and random F32 inputs. Zero bit mismatches pass.
"""
import argparse
import hashlib
import json
from pathlib import Path
import socket
import sys

import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'tools/compile'))
from lab_hip import Hip
from references.fwht import transform
from references.verify_bonsai import inventory,exact_identity
from references.download_models import MODELS
import ctypes as c


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--model',choices=['9b','27b'],required=True)
    p.add_argument('--models-dir',type=Path,default=Path('/tmp/bonaire-models'))
    p.add_argument('--module',type=Path,required=True);p.add_argument('--manifest',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    if socket.gethostname()!='strix-coordinator':p.exit(30,'Strix only\n')
    metadata=json.loads(a.manifest.read_text())
    if metadata['target']!='gfx1151' or metadata['wavefront_size']!=64:raise ValueError('wrong lab target')
    if hashlib.sha256(a.module.read_bytes()).hexdigest()!=metadata['module_sha256']:raise ValueError('module hash mismatch')
    paths=[a.models_dir/MODELS['bonsai-'+a.model+'-'+codec][2] for codec in ('ptq','pq2')]
    sources=[exact_identity(path,'bonsai-'+a.model+'-'+codec) for path,codec in zip(paths,('ptq','pq2'))]
    headers=[inventory(path) for path in paths]
    fields=[{k:v for k,v in h['metadata'].items() if k.startswith('prism.hadamard.')} for h in headers]
    if fields[0]!=fields[1]:raise ValueError('PTQ/PQ Hadamard metadata differs')
    f=fields[0];block=f['prism.hadamard.block_size'];widths=f['prism.hadamard.sign_widths'];signs=f['prism.hadamard.sign_values']
    if block not in (1024,4096) or not isinstance(signs,list) or len(signs)!=sum(widths) or any(s not in (-1,1) for s in signs):
        raise ValueError('invalid complete published signs')
    result=dict(schema_version=1,gate='B0-R2',status='running',evidence_location='gfx1151-wave64-lab',
                sources=sources,metadata_equal=True,transform_metadata_sha256=hashlib.sha256(json.dumps(fields[0],sort_keys=True).encode()).hexdigest(),
                block_size=block,module_sha256=metadata['module_sha256'],source_sha256=metadata['source_sha256'],cases=[])
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n')
    hip=Hip('/nix/store/v3d00ng6wksn9ygxzbbn1nshxbnsxfq5-clr-7.2.3/lib/libamdhip64.so')
    hip.load(a.module)
    start=0
    try:
        for width in widths:
            sign=np.array(signs[start:start+width],dtype=np.float32);start+=width
            rng=np.random.default_rng(width)
            for fixture,x in [('impulse',np.eye(1,width,17,dtype=np.float32).reshape(-1)),('random',rng.standard_normal(width).astype(np.float32))]:
                for inverse in (False,True):
                    out=np.full(width,np.nan,dtype=np.float32)
                    src=hip.buffer(x);sg=hip.buffer(sign);dst=hip.buffer(out)
                    symbol=('ifwht_' if inverse else 'fwht_')+str(block)
                    hip.launch(symbol,width//block,256,[src,sg,dst,c.c_uint(width)]);hip.read(dst,out)
                    expected=np.concatenate([np.array(transform(x[b:b+block].tolist(),sign[b:b+block].tolist(),inverse=inverse),dtype=np.float32) for b in range(0,width,block)])
                    mismatches=int(np.count_nonzero(expected.view(np.uint32)!=out.view(np.uint32)))
                    result['cases'].append(dict(width=width,fixture=fixture,inverse=inverse,bit_mismatches=mismatches,pass_gate=mismatches==0))
                    hip.release_buffers()
            a.output.write_text(json.dumps(result,indent=2)+'\n')
        result['status']='pass' if all(c['pass_gate'] for c in result['cases']) else 'fail'
    finally:
        hip.close();a.output.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(dict(model=a.model,status=result['status'],cases=len(result['cases']))))
    return 0 if result['status']=='pass' else 10


if __name__=='__main__':raise SystemExit(main())
