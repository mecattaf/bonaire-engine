#!/usr/bin/env python3
"""Diagnostic-only adjacent-F32 branch tests, no model qualification.

Frozen checks: per-element softplus relative error<=2e-6, state decay<=3ULP
from nearestF32 exactexp(g)*prior. Includes adjacent values atlog(1/16),
g=-1/32, signedzero and tinynegativeg, signedpriors1e-20..1e20.
"""
import argparse
import ctypes as c
import hashlib
import itertools
import json
from pathlib import Path
import socket
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools/compile'))
from lab_hip import Hip

def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def adjacent(x):
    x=np.float32(x);values=[x];left=x;right=x
    for _ in range(12):
        left=np.nextafter(left,np.float32(-np.inf));right=np.nextafter(right,np.float32(np.inf));values.extend([left,right])
    return values

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--artifacts',type=Path,default=ROOT/'artifacts');p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if socket.gethostname()!='strix-coordinator':p.exit(30,'Strix only\n')
    sp=adjacent(-np.log(16))+[np.float32(x) for x in (-25,-17,-16,-8,0,1,20,21)]
    g=adjacent(-1/32)+[np.float32(x) for x in (-1e-2,-1e-4,-1e-6,-2**-24,-2**-25,-0.0)]
    prior=np.array([0,-0.0,1,-1,np.pi,-np.pi,1e-20,-1e-20,1e20,-1e20],dtype=np.float32)
    data=np.array(list(itertools.product(sp,g,prior)),dtype=np.float32);out=np.full_like(data,np.nan)
    folder=a.artifacts/'decay-edges-lab';m=json.loads((folder/'manifest.json').read_text())
    if m['target']!='gfx1151' or m['wavefront_size']!=64 or digest(folder/'kernels.hsaco')!=m['module_sha256'] or digest(ROOT/'references/diagnostic/decay_edges.cl')!=m['source_sha256']:raise ValueError('stale source/module')
    hip=Hip('/nix/store/v3d00ng6wksn9ygxzbbn1nshxbnsxfq5-clr-7.2.3/lib/libamdhip64.so');hip.load(folder/'kernels.hsaco')
    x=hip.buffer(data);y=hip.buffer(out);hip.launch('decay_edges',len(data),64,[x,y]);hip.read(y,out);hip.close()
    expectedsoft=np.logaddexp(0,data[:,0].astype(np.float64));expected=(np.exp(data[:,1].astype(np.float64))*data[:,2].astype(np.float64)).astype(np.float32)
    ulps=np.abs(np.abs(out[:,1]).view(np.uint32).astype(np.int64)-np.abs(expected).view(np.uint32).astype(np.int64))
    rel=np.abs(out[:,0].astype(np.float64)-expectedsoft)/expectedsoft
    finite=bool(np.isfinite(out).all());passed=finite and int(ulps.max())<=3 and float(rel.max())<=2e-6
    assembly=(folder/'kernels.s').read_text();fma=sum(line.strip().startswith(('v_fma','v_fmac')) for line in assembly.splitlines())
    result=dict(schema_version=1,kind='decay-branch-edge-diagnosis',status='pass' if passed else 'fail',qualification_claim=False,
                fixture_sha256=digest(Path(__file__)),gpu_manifest=m,cases=len(data),criterion=dict(softplus_relative_max=2e-6,state_decay_ulp_max=3),
                finite=finite,softplus_relative_max=float(rel.max()),state_decay_ulp_max=int(ulps.max()),
                state_decay_ulp_counts={str(int(z)):int((ulps==z).sum()) for z in np.unique(ulps)},emitted_fma_instructions=fma)
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result));return 0 if passed else 10

if __name__=='__main__':raise SystemExit(main())
