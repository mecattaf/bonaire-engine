#!/usr/bin/env python3
"""Auxiliary GPU/PrismCPU/FP64 raw-gate coefficient bias investigation.

Records original six intermediates on real unsigned-norm alpha/beta inputs
and a negative-tail grid. No deployment bundle or qualification promotion.
"""
import argparse
import ctypes as c
import hashlib
import json
import os
from pathlib import Path
import socket
import sys
os.environ.setdefault('OMP_NUM_THREADS','4')
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'tools/compile'))
from lab_hip import Hip
from packages.build_package import tensor_action


def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def summary(actual,expected):
    d=actual.astype(np.float64)-expected
    return dict(nmse=float(np.sum(d*d)/max(np.sum(expected*expected),1e-30)),mean_error=float(d.mean()),max_abs=float(np.abs(d).max()))


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--artifacts',type=Path,default=ROOT/'artifacts')
    p.add_argument('--model',type=Path,default=Path('/tmp/bonaire-models/Ternary-Bonsai-2-9B-PTQ1_0.gguf'))
    p.add_argument('--r1',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--variant',choices=['original','candidate'],default='original');a=p.parse_args()
    if socket.gethostname()!='strix-coordinator':p.exit(30,'Strix only\n')
    inv=json.loads((ROOT/'packages/inventories/bonsai-9b.json').read_text());desc=json.loads((ROOT/'engines/qwen35/descriptors/ternary-bonsai-2-9b.json').read_text())
    proof=json.loads(a.r1.read_text());proofs={t['name']:t for t in proof['tensors']};tables={t['name']:t for t in inv['tensors']}
    if proof['status']!='pass' or not any(s.get('verified') and s['sha256']==inv['source']['published_sha256'] for s in proof['sources']):raise ValueError('wrong R1 source')
    imports=[]
    def load(stem):
        name='blk.0.'+stem;t=tables[name]
        with a.model.open('rb') as f:f.seek(t['absolute_offset']);raw=f.read(t['bytes'])
        h=hashlib.sha256(raw).hexdigest()
        if t['codec']!='F32' or h!=proofs[name]['sha256']:raise ValueError('actual F32 tensor/R1 mismatch')
        value=np.frombuffer(raw,dtype='<f4').copy().reshape(tuple(reversed(t['dims'])))
        action=tensor_action(t,desc)
        if action['permutation'] is not None:value=value[action['permutation']]
        imports.append(dict(name=name,sha256=h,action=action['kind']));return np.ascontiguousarray(value)
    A=load('ssm_a');dt=load('ssm_dt.bias');alpha_w=load('ssm_alpha.weight');beta_w=load('ssm_beta.weight');gamma=load('attn_norm.weight')
    folder=a.artifacts/('gate-coefficients'+('-candidate' if a.variant=='candidate' else '')+'-lab')
    source=ROOT/('references/diagnostic/gate_coefficients'+('_candidate' if a.variant=='candidate' else '')+'.cl')
    m=json.loads((folder/'manifest.json').read_text())
    if m['target']!='gfx1151' or m['wavefront_size']!=64 or digest(folder/'kernels.hsaco')!=m['module_sha256'] or digest(source)!=m['source_sha256']:raise ValueError('stale GPU diagnostic module')
    cpu=Path('/tmp/bonaire-gate-oracle.so');build=json.loads(cpu.with_suffix('.build.json').read_text())
    if digest(cpu)!=build['module_sha256'] or digest(ROOT/'references/prism/gate_oracle.c')!=build['source_sha256']:raise ValueError('stale CPU oracle')
    oracle=c.CDLL(str(cpu));fn=oracle.prism_gate_coefficients;fn.argtypes=[c.c_void_p]*5+[c.c_uint32,c.c_int];fn.restype=None
    hip=Hip('/nix/store/v3d00ng6wksn9ygxzbbn1nshxbnsxfq5-clr-7.2.3/lib/libamdhip64.so');hip.load(folder/'kernels.hsaco')
    result=dict(schema_version=1,kind='raw-gate-coefficient-diagnosis',status='running',qualification_claim=False,variant=a.variant,
                fixture_sha256=digest(Path(__file__)),gpu_manifest=m,cpu_build=build,imports=imports,datasets=[])
    rng=np.random.default_rng(8042);x=rng.standard_normal((256,4096)).astype(np.float32)*np.float32(0.2)
    norm=(x.astype(np.float64)/np.sqrt(np.mean(x.astype(np.float64)**2,axis=1,keepdims=True)+desc['rms_epsilon'])*gamma).astype(np.float32)
    alphas=(norm.astype(np.float64)@alpha_w.astype(np.float64).T).astype(np.float32)
    betas=(norm.astype(np.float64)@beta_w.astype(np.float64).T).astype(np.float32)
    grid=np.arange(-25,20.001,0.05,dtype=np.float32)[:,None]
    for name,alpha,beta in [('actual_norm256',alphas,betas),('sp_negative_tail_grid',np.ascontiguousarray(grid-dt[None,:]),np.broadcast_to(np.float32(0.3),(len(grid),32)).copy())]:
        out=np.full((*alpha.shape,6),np.nan,dtype=np.float32);prism=out.copy();donor=out.copy();n=alpha.size
        dev=[hip.buffer(v) for v in (alpha,beta,A,dt,out)]
        hip.launch('gate_coefficients',n,64,dev);hip.read(dev[-1],out)
        for target,mode in [(prism,0),(donor,1)]:fn(alpha.ctypes.data,beta.ctypes.data,A.ctypes.data,dt.ctypes.data,target.ctypes.data,n,mode)
        sp=(alpha+dt).astype(np.float64);u=np.exp(sp);soft=np.where(sp>20,sp,np.log1p(u));g=A.astype(np.float64)*soft;decay=np.exp(g)
        expected=np.stack([sp,u,soft,g,decay,1/(1+np.exp(-beta.astype(np.float64)))],axis=-1)
        nearest=decay.astype(np.float32);ulp=out[:,:,4].view(np.uint32).astype(np.int64)-nearest.view(np.uint32).astype(np.int64)
        record=dict(name=name,coefficients=n,sp_min=float(sp.min()),sp_max=float(sp.max()),
                    gpu_vs_fp64={key:summary(out[:,:,i],expected[:,:,i]) for i,key in enumerate(('sp','u','softplus','g','decay','beta'))},
                    prism_cpu_vs_fp64={key:summary(prism[:,:,i],expected[:,:,i]) for i,key in enumerate(('sp','u','softplus','g','decay','beta'))},
                    donor_cpu_vs_fp64={key:summary(donor[:,:,i],expected[:,:,i]) for i,key in enumerate(('sp','u','softplus','g','decay','beta'))},
                    gpu_vs_prism={key:summary(out[:,:,i],prism[:,:,i].astype(np.float64)) for i,key in enumerate(('sp','u','softplus','g','decay','beta'))},
                    decay_ulp_counts={str(int(z)):int((ulp==z).sum()) for z in np.unique(ulp)},
                    decay_mean_error_per_head=(out[:,:,4].astype(np.float64)-decay).mean(axis=0).tolist(),
                    softplus_zero_with_nonzero_exact=int(((out[:,:,2]==0)&(soft>0)).sum()),
                    decay_one_with_exact_below_one=int(((out[:,:,4]==1)&(decay<1)).sum()))
        result['datasets'].append(record);hip.release_buffers()
    hip.close();result['status']='complete';a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps([{k:d[k] for k in ('name','sp_min','sp_max','decay_ulp_counts','softplus_zero_with_nonzero_exact','decay_one_with_exact_below_one')} for d in result['datasets']]))


if __name__=='__main__':main()
