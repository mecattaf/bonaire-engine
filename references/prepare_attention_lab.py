#!/usr/bin/env python3
"""Frozen attention preparation gate: F16 subnormal stores/strides/tails.

Q/K NMSE<=1e-7 vs FP64 RMS; V cache bytes exact for subnormal/normal/signed
zero values. Unwritten cache positions remain bitwise sentinel, raw per-head
gate bytes exact, gated attention NMSE<=1e-7. Source/module hashes must match.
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
sys.path.insert(0,str(ROOT/'tools/compile'))
from lab_hip import Hip


def nmse(a,b):
    a=a.astype(np.float64);b=b.astype(np.float64)
    return float(np.sum((a-b)**2)/max(np.sum(b*b),1e-30))


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--artifacts',type=Path,default=ROOT/'artifacts')
    p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if socket.gethostname()!='strix-coordinator':p.exit(30,'Strix only\n')
    folder=a.artifacts/'attention-prepare-lab';m=json.loads((folder/'manifest.json').read_text())
    if (m['target']!='gfx1151' or m['wavefront_size']!=64 or
        hashlib.sha256((folder/'kernels.hsaco').read_bytes()).hexdigest()!=m['module_sha256'] or
        hashlib.sha256((ROOT/'kernels/attn/prepare.cl').read_bytes()).hexdigest()!=m['source_sha256']):
        p.exit(20,'stale source/module\n')
    result=dict(schema_version=1,gate='B3-R3-attention-prepare',status='running',evidence_location='gfx1151-wave64-lab',
                source_sha256=m['source_sha256'],module_sha256=m['module_sha256'],
                criterion=dict(nmse_max=1e-7,v_half_bytes_exact=True,gate_bytes_exact=True,unwritten_cache_exact=True),cases=[])
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n')
    hip=Hip('/nix/store/v3d00ng6wksn9ygxzbbn1nshxbnsxfq5-clr-7.2.3/lib/libamdhip64.so');hip.load(folder/'kernels.hsaco')
    try:
        for position,zeroq in [(0,False),(1,True),(63,False)]:
            rng=np.random.default_rng(9200+position);qg=rng.standard_normal((16,512)).astype(np.float32)
            k=rng.standard_normal((4,256)).astype(np.float32);qg[:,:256]*=0 if zeroq else 1
            v=np.resize(np.array([1,0x3ff,0x400,0x3555,0x8001,0x83ff,0x8400,0,0x8000,0x7bff],dtype=np.uint16).view(np.float16),(4,256)).astype(np.float32)
            qn=np.ones(256,dtype=np.float32);kn=qn.copy();eps=np.float32(1e-6)
            tables=np.empty((64,32,2),dtype=np.float32)
            theta=np.arange(32,dtype=np.float64)*0.19
            tables[:,:,0]=np.cos(theta);tables[:,:,1]=np.sin(theta)
            q=np.full((16,256),np.nan,dtype=np.float32);gate=q.copy()
            kc=np.full((64,4,256),0x7bff,dtype=np.uint16).view(np.float16);vc=kc.copy()
            untouched=kc.copy();gated=q.copy();attention=rng.standard_normal((16,256)).astype(np.float32)
            inputs=[qg,k,v,qn,kn,tables,q,kc,vc,gate];dev=[hip.buffer(x) for x in inputs]
            hip.launch('qk_rope_f16',20,256,[*dev,c.c_uint(position),c.c_float(eps)])
            for d,x in zip(dev[6:],inputs[6:]):hip.read(d,x)
            def expected(x):
                y=(x.astype(np.float64)/np.sqrt(np.mean(x.astype(np.float64)**2,axis=1,keepdims=True)+float(eps))).astype(np.float32)
                out=y.copy();co=tables[position,:,0];si=tables[position,:,1]
                out[:,:32]=y[:,:32]*co-y[:,32:64]*si;out[:,32:64]=y[:,:32]*si+y[:,32:64]*co
                return out
            qerror=nmse(q,expected(qg[:,:256]));kerror=nmse(kc[position].astype(np.float32),expected(k).astype(np.float16).astype(np.float32))
            vexact=bool(np.array_equal(vc[position].view(np.uint16),v.astype(np.float16).view(np.uint16)))
            gateexact=bool(gate.tobytes()==qg[:,256:].tobytes())
            mask=np.arange(64)!=position
            tails=bool(kc[mask].tobytes()==untouched[mask].tobytes() and vc[mask].tobytes()==untouched[mask].tobytes())
            ai=hip.buffer(attention);out=hip.buffer(gated)
            hip.launch('sigmoid_gate_f32',16,256,[ai,dev[-1],out,c.c_uint(4096)]);hip.read(out,gated)
            gerror=nmse(gated,attention.astype(np.float64)/(1+np.exp(-qg[:,256:].astype(np.float64))))
            passed=qerror<=1e-7 and kerror<=1e-7 and gerror<=1e-7 and vexact and gateexact and tails
            result['cases'].append(dict(position=position,zero_query=zeroq,components=['qk_rope_f16','sigmoid_gate_f32'],
                                       q_nmse=qerror,kcache_nmse=kerror,gated_nmse=gerror,v_half_bytes_exact=vexact,
                                       raw_gate_exact=gateexact,unwritten_cache_exact=tails,pass_gate=passed))
            hip.release_buffers()
        result['status']='pass' if all(x['pass_gate'] for x in result['cases']) else 'fail'
    finally:
        hip.close();a.output.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result));return 0 if result['status']=='pass' else 10


if __name__=='__main__':raise SystemExit(main())
