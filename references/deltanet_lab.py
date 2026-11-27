#!/usr/bin/env python3
"""B3 grouped DeltaNet/conv source parity and bounded state trajectories.

Frozen criteria: output/state/conv-history NMSE<=1e-7 at1,64,16384 steps;
16K state error <=max(1e-12,2*64-step error). A near-zero Q/K fixture uses
Prism 1/max(sqrt(sum),eps), not the original Garlic rsq(sum+1e-6).
This is the recurrent operator chain, not a complete projected model layer.
"""
import argparse
import ctypes as c
import hashlib
import json
import os
from pathlib import Path
import socket
import sys
os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools/compile'))
from lab_hip import Hip


def nmse(actual,expected):
    d=actual.astype(np.float64)-expected
    return float(np.sum(d*d)/max(np.sum(expected*expected),1e-30))


def reference_step(x,weights,history,state,A,dt,gamma,nk,nv,eps):
    kd=nk*128;vd=nv*128;n=2*kd+vd
    cur=x.astype(np.float64).copy()
    conv=(history*weights[:,:3]).sum(axis=1)+cur[:n]*weights[:,3]
    history[:,0]=history[:,1];history[:,1]=history[:,2];history[:,2]=cur[:n]
    cur[:n]=conv/(1+np.exp(-conv))
    q=cur[:kd].reshape(nk,128);k=cur[kd:2*kd].reshape(nk,128)
    q=q/np.maximum(np.sqrt((q*q).sum(axis=1,keepdims=True)),eps)
    k=k/np.maximum(np.sqrt((k*k).sum(axis=1,keepdims=True)),eps)
    q=q/np.sqrt(128)
    heads=np.arange(nv)//(nv//nk);q=q[heads];k=k[heads]
    v=cur[2*kd:2*kd+vd].reshape(nv,128);z=cur[2*kd+vd:2*kd+2*vd].reshape(nv,128)
    beta=1/(1+np.exp(-cur[2*kd+2*vd:2*kd+2*vd+nv]))
    alpha=cur[2*kd+2*vd+nv:]
    decay=np.exp(A*np.log1p(np.exp(alpha+dt)))
    state*=decay[:,None,None]
    delta=(v-np.einsum('hkv,hk->hv',state,k))*beta[:,None]
    state+=k[:,:,None]*delta[:,None,:]
    out=np.einsum('hkv,hk->hv',state,q)
    out=out/np.sqrt((out*out).mean(axis=1,keepdims=True)+eps)*gamma[None,:]*(z/(1+np.exp(-z)))
    return out


def run_case(hip,nv,steps,near_zero=False):
    nk=16;kd=nk*128;vd=nv*128;n=2*kd+vd;eps=np.float32(1e-6)
    rng=np.random.default_rng(700+nv)
    w=(rng.standard_normal((n,4))*0.1).astype(np.float32)
    A=(-np.exp(rng.standard_normal(nv)*0.1)).astype(np.float32)
    dt=(rng.standard_normal(nv)*0.1).astype(np.float32)
    gamma=(1+rng.standard_normal(128)*0.05).astype(np.float32)
    state=(rng.standard_normal((nv,128,128))*0.01).astype(np.float32)
    history=np.zeros((n,3),dtype=np.float32);out=np.empty((nv,128),dtype=np.float32)
    x=np.empty(2*kd+2*vd+2*nv,dtype=np.float32)
    xs=hip.buffer(x);ws=hip.buffer(w);As=hip.buffer(A);dts=hip.buffer(dt);gs=hip.buffer(gamma)
    ss=hip.buffer(state);hs=hip.buffer(history);osv=hip.buffer(out)
    expected_state=state.astype(np.float64);expected_history=history.astype(np.float64)
    rw=w.astype(np.float64);ra=A.astype(np.float64);rdt=dt.astype(np.float64);rg=gamma.astype(np.float64)
    checkpoints=[]
    for step in range(1,steps+1):
        x[:]=(rng.standard_normal(len(x))*0.25).astype(np.float32)
        if near_zero:x[:2*kd]*=np.float32(1e-9)
        hip.call('hipMemcpy',xs,x.ctypes.data,x.nbytes,1)
        hip.launch('conv_silu_prism',(n+255)//256,256,[xs,ws,hs,c.c_uint(n)])
        hip.launch('delta_step_prism',nv,256,[xs,As,dts,ss,gs,osv,c.c_uint(nk),c.c_uint(nv),c.c_float(float(eps))])
        expected_out=reference_step(x,rw,expected_history,expected_state,ra,rdt,rg,nk,nv,float(eps))
        if step in (1,64,16384) or step==steps:
            hip.read(ss,state);hip.read(hs,history);hip.read(osv,out)
            errors=dict(output_nmse=nmse(out,expected_out),state_nmse=nmse(state,expected_state),
                        conv_history_nmse=nmse(history,expected_history))
            checkpoints.append(dict(steps=step,**errors,pass_gate=all(e<=1e-7 for e in errors.values())))
    drift=True
    if steps==16384:
        e64=next(p['state_nmse'] for p in checkpoints if p['steps']==64)
        drift=checkpoints[-1]['state_nmse']<=max(1e-12,2*e64)
    hip.release_buffers()
    return dict(value_heads=nv,key_heads=nk,near_zero_qk=near_zero,state_dtype='f32',
                checkpoints=checkpoints,non_growing_drift=drift,
                pass_gate=all(p['pass_gate'] for p in checkpoints) and drift)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--module',type=Path,required=True);p.add_argument('--manifest',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True);p.add_argument('--long-state',action='store_true')
    a=p.parse_args()
    if socket.gethostname()!='strix-coordinator':p.exit(30,'Strix only\n')
    m=json.loads(a.manifest.read_text())
    if m['target']!='gfx1151' or m['wavefront_size']!=64:raise ValueError('wrong lab target')
    if hashlib.sha256(a.module.read_bytes()).hexdigest()!=m['module_sha256']:raise ValueError('module hash mismatch')
    result=dict(schema_version=1,gate='B3-R3-recurrent-state',status='running',
                evidence_location='gfx1151-wave64-lab',source_sha256=m['source_sha256'],
                module_sha256=m['module_sha256'],scope='conv plus recurrent operator; not complete model layer',cases=[])
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n')
    hip=Hip('/nix/store/v3d00ng6wksn9ygxzbbn1nshxbnsxfq5-clr-7.2.3/lib/libamdhip64.so');hip.load(a.module)
    try:
        for nv in (32,48):
            result['cases'].append(run_case(hip,nv,1,True))
            result['cases'].append(run_case(hip,nv,16384 if a.long_state else 64))
            a.output.write_text(json.dumps(result,indent=2)+'\n')
        result['status']='pass' if all(c['pass_gate'] for c in result['cases']) else 'fail'
    finally:
        hip.close();a.output.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result));return 0 if result['status']=='pass' else 10


if __name__=='__main__':raise SystemExit(main())
