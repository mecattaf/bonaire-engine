#!/usr/bin/env python3
"""All-block official Ornith Q4_K_M codec gate on Strix CPU.

Frozen criterion: every decoded F32 bit equals the exact pinned Prism C
dequantizer for all Q4_K/Q6_K blocks; finite scales and outputs; exact tensor
digests. This checks the published file, not a requantized approximation.
"""
import argparse
import ctypes
import hashlib
import json
from pathlib import Path
import socket
import sys
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from references.kquant_codec import decode
from references.verify_bonsai import inventory
from references.download_models import MODELS,digest_file


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--model',type=Path,default=Path('/tmp/bonaire-models/Ornith-1.5-9B-Q4_K_M.gguf'))
    p.add_argument('--oracle',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    if socket.gethostname()!='strix-coordinator':p.exit(30,'Strix only\n')
    repo,pin,name,size,digest=MODELS['ornith-9b-q4km']
    if a.model.stat().st_size!=size or digest_file(a.model)!=digest:raise ValueError('Ornith immutable artifact hash mismatch')
    info=inventory(a.model)
    oracle=ctypes.CDLL(str(a.oracle))
    result=dict(schema_version=1,gate='B0-R1',codec_family='K-quants',status='running',
                evidence_location='lab-cpu',sources=[dict(repo=repo,revision=pin,file=name,sha256=digest,bytes=size,verified=True)],
                blocks=0,weights=0,bit_mismatches=0,nonfinite_values=0,zero_scales=0,subnormal_scales=0,
                numpy_version=np.__version__,oracle_sha256=digest_file(a.oracle),tensors=[])
    a.output.parent.mkdir(parents=True,exist_ok=True)
    def save():a.output.write_text(json.dumps(result,indent=2)+'\n')
    save()
    with a.model.open('rb') as source:
        for t in info['tensors']:
            source.seek(t['absolute_offset']);h=hashlib.sha256()
            if t['codec']=='F32':
                raw=source.read(t['bytes']);h.update(raw)
                if len(raw)!=t['bytes']:raise ValueError('truncated F32 tensor')
                result['nonfinite_values']+=int(np.count_nonzero(~np.isfinite(np.frombuffer(raw,dtype='<f4'))))
                result['tensors'].append(dict(name=t['name'],codec='F32',sha256=h.hexdigest()))
                continue
            codec=t['codec'];block_bytes={'Q4_K':144,'Q6_K':210}[codec]
            fn=getattr(oracle,'dequantize_row_'+('q4_K' if codec=='Q4_K' else 'q6_K'))
            fn.argtypes=[ctypes.c_void_p,ctypes.c_void_p,ctypes.c_int64]
            total=t['bytes']//block_bytes;remaining=total;decoded=hashlib.sha256()
            while remaining:
                count=min(32768,remaining);raw=source.read(count*block_bytes)
                if len(raw)!=count*block_bytes:raise ValueError('truncated K-quant tensor')
                h.update(raw);packed=np.frombuffer(raw,dtype=np.uint8).reshape(count,block_bytes)
                expected=np.empty((count,256),dtype=np.float32)
                fn(packed.ctypes.data,expected.ctypes.data,expected.size)
                actual=decode(raw,codec)
                result['bit_mismatches']+=int(np.count_nonzero(actual.view(np.uint32)!=expected.view(np.uint32)))
                result['nonfinite_values']+=int(np.count_nonzero(~np.isfinite(actual)))
                for at in ([0,2] if codec=='Q4_K' else [208]):
                    scales=packed[:,at:at+2].copy().view('<u2').reshape(-1)&0x7fff
                    result['zero_scales']+=int(np.count_nonzero(scales==0))
                    result['subnormal_scales']+=int(np.count_nonzero((scales>0)&(scales<0x400)))
                decoded.update(actual.tobytes());remaining-=count
            result['blocks']+=total;result['weights']+=total*256
            result['tensors'].append(dict(name=t['name'],codec=codec,blocks=total,source_sha256=h.hexdigest(),decoded_f32_sha256=decoded.hexdigest()))
            save();print(json.dumps(dict(tensor=t['name'],weights=result['weights'])),flush=True)
    result['status']='pass' if result['bit_mismatches']==0 and result['nonfinite_values']==0 else 'fail'
    save();return 0 if result['status']=='pass' else 10


if __name__=='__main__':raise SystemExit(main())
