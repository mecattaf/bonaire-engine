#!/usr/bin/env python3
"""R1 all-block real-file gate. Run on Strix after exact source downloads.

Criteria: exact PTQ/PQ trits + d bits on every tensor; independent numpy,
unchanged MLX transcode, exact Prism C dequant; reversible t1p repack on every
PTQ tensor; finite scales. Counts and hashes are written even on failure.
This is CPU codec evidence, not a GPU inference or performance qualification.
"""
import argparse
import ctypes
import hashlib
import importlib.util
import json
from pathlib import Path
import socket
import sys

import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from packages.gguf_inventory import Header
from references.download_models import digest_file, MODELS
from references.ptq_codec import decode_numpy, repack_numpy, unpack_numpy


def inventory(path):
    with path.open('rb') as f:
        return Header(f.read(16<<20)).inventory(path.stat().st_size)


def exact_identity(path,key):
    repo,revision,name,size,digest=MODELS[key]
    if path.stat().st_size!=size or digest_file(path)!=digest:
        raise ValueError(f'{key}: file differs from immutable source identity')
    return dict(repo=repo,revision=revision,file=name,bytes=size,sha256=digest,verified=True)


def verify(ptq_path,pq_path,oracle_path,model,output):
    if socket.gethostname()!='strix-coordinator':
        raise ValueError('all-block model processing belongs on strix-coordinator')
    source_ptq=exact_identity(ptq_path,'bonsai-'+model+'-ptq')
    source_pq=exact_identity(pq_path,'bonsai-'+model+'-pq2')
    a,b=inventory(ptq_path),inventory(pq_path)
    amap={t['name']:t for t in a['tensors']}
    bmap={t['name']:t for t in b['tensors']}
    if set(amap)!=set(bmap):raise ValueError('PTQ/PQ tensor name set differs')
    spec=importlib.util.spec_from_file_location('mlx_codec',ROOT/'references/prism/mlx_codec.py')
    mlx=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mlx)
    oracle=ctypes.CDLL(str(oracle_path))
    dequant=oracle.dequantize_row_ptq1_0
    dequant.argtypes=[ctypes.c_void_p,ctypes.c_void_p,ctypes.c_int64]
    result=dict(schema_version=1,gate='B0-R1',status='running',evidence_location='lab-cpu',
                sources=[source_ptq,source_pq],blocks=0,weights=0,trit_mismatches=0,
                scale_bit_mismatches=0,c_oracle_mismatches=0,mlx_mismatches=0,
                repack_mismatches=0,zero_scales=0,subnormal_scales=0,nonfinite_scales=0,tensors=[])
    output.parent.mkdir(parents=True,exist_ok=True)
    def save():
        output.write_text(json.dumps(result,indent=2)+'\n')
    save()
    with ptq_path.open('rb') as fp,pq_path.open('rb') as fq:
        for name,t in amap.items():
            u=bmap[name]
            if t['dims']!=u['dims']:raise ValueError(f'{name}: tensor shape differs')
            fp.seek(t['absolute_offset']);fq.seek(u['absolute_offset'])
            if t['codec']!='PTQ1_0':
                raw=fp.read(t['bytes'])
                other=fq.read(u['bytes'])
                if t['codec']!=u['codec'] or raw!=other:
                    raise ValueError(f'{name}: non-PTQ tensor differs')
                result['tensors'].append(dict(name=name,codec=t['codec'],bytes=t['bytes'],sha256=hashlib.sha256(raw).hexdigest()))
                continue
            if u['codec']!='PQ2_0' or len(t['dims'])!=2:
                raise ValueError(f'{name}: matching PQ2 matrix required')
            columns,rows=t['dims']
            if rows%64:raise ValueError(f'{name}: partial t1p tile requires separate contract')
            tile_bytes=64*(columns//128)*28
            rows_per_chunk=max(64,(2<<20)//tile_bytes*64)
            tensor_blocks=0
            source_hash=hashlib.sha256();packed_hash=hashlib.sha256();trit_hash=hashlib.sha256();scale_hash=hashlib.sha256()
            for row in range(0,rows,rows_per_chunk):
                nr=min(rows-row,rows_per_chunk)
                nb=nr*(columns//128)
                raw=fp.read(nb*28);other=fq.read(nb*34)
                if len(raw)!=nb*28 or len(other)!=nb*34:raise ValueError('truncated tensor')
                codes,d=decode_numpy(raw)
                pq=np.frombuffer(other,dtype=np.uint8).reshape(nb,34)
                pq_d=pq[:,:2].copy().view('<u2').reshape(-1)
                pq_c=np.empty((nb,128),dtype=np.uint8)
                for j in range(4):pq_c[:,j::4]=(pq[:,2:]>>(2*j))&3
                result['trit_mismatches']+=int(np.count_nonzero(codes!=pq_c))
                result['scale_bit_mismatches']+=int(np.count_nonzero(d!=pq_d))
                magnitude=d&0x7fff
                result['zero_scales']+=int(np.count_nonzero(magnitude==0))
                result['subnormal_scales']+=int(np.count_nonzero((magnitude>0)&(magnitude<0x400)))
                result['nonfinite_scales']+=int(np.count_nonzero(magnitude>=0x7c00))
                # Exact C function checks dequantization including FP16 d.
                raw_array=np.frombuffer(raw,dtype=np.uint8)
                values=np.empty((nb,128),dtype=np.float32)
                dequant(raw_array.ctypes.data,values.ctypes.data,nb*128)
                expected=(codes.astype(np.int16)-1).astype(np.float32)*d.view('<f2').astype(np.float32)[:,None]
                result['c_oracle_mismatches']+=int(np.count_nonzero(values!=expected))
                # For zero scale, independently expose C decoder's trits with
                # unit scales in the fixture copy; source bytes remain intact.
                if np.any(magnitude==0):
                    zeros=np.frombuffer(raw,dtype=np.uint8).reshape(nb,28)[magnitude==0].copy()
                    zeros[:,26]=0;zeros[:,27]=0x3c
                    z=np.empty((len(zeros),128),dtype=np.float32)
                    dequant(zeros.ctypes.data,z.ctypes.data,z.size)
                    result['c_oracle_mismatches']+=int(np.count_nonzero(z!=(codes[magnitude==0].astype(np.int16)-1)))
                words,scales,biases=mlx.transcode(raw,(nr,columns),'PTQ1_0')
                words=words.reshape(nb,8)
                for j in range(16):
                    result['mlx_mismatches']+=int(np.count_nonzero(((words>>(2*j))&3)!=codes[:,j::16]))
                result['mlx_mismatches']+=int(np.count_nonzero(scales.view('<u2').reshape(-1)!=d))
                packed=repack_numpy(raw,nr,columns)
                result['repack_mismatches']+=unpack_numpy(packed,nr,columns)!=raw
                source_hash.update(raw);packed_hash.update(packed);trit_hash.update(codes.tobytes());scale_hash.update(d.tobytes())
                tensor_blocks+=nb
            result['blocks']+=tensor_blocks;result['weights']+=tensor_blocks*128
            result['tensors'].append(dict(name=name,codec='PTQ1_0',blocks=tensor_blocks,
                                          source_sha256=source_hash.hexdigest(),t1p_sha256=packed_hash.hexdigest(),
                                          trits_sha256=trit_hash.hexdigest(),scale_bits_sha256=scale_hash.hexdigest(),
                                          round_trip_exact=True))
            save()
            print(json.dumps(dict(tensor=name,blocks=result['blocks'],weights=result['weights'])),flush=True)
    keys=('trit_mismatches','scale_bit_mismatches','c_oracle_mismatches','mlx_mismatches','repack_mismatches','nonfinite_scales')
    result['status']='pass' if all(result[k]==0 for k in keys) else 'fail'
    save()
    return 0 if result['status']=='pass' else 10


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--model',choices=['9b','27b'],required=True)
    p.add_argument('--models-dir',type=Path,default=Path('/tmp/bonaire-models'))
    p.add_argument('--oracle',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    ptq=a.models_dir/MODELS['bonsai-'+a.model+'-ptq'][2]
    pq=a.models_dir/MODELS['bonsai-'+a.model+'-pq2'][2]
    raise SystemExit(verify(ptq,pq,a.oracle,a.model,a.output))


if __name__=='__main__':main()
