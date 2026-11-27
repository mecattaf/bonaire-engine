#!/usr/bin/env python3
"""Investigate frozen projected-state failure, without changing its criterion.

Four trajectories isolate projection rounding, rounding the decay coefficient
once toF32, and rounding only stored state toF32 at each update. These are
numerical diagnosis, not replacements for the required unrounded NP64 gate.
GPU uses unchanged compiled modules and actual published block0 weights.
"""
import argparse
import ctypes as c
import hashlib
import json
import os
from pathlib import Path
import socket
os.environ.setdefault('OMP_NUM_THREADS','4');os.environ.setdefault('OPENBLAS_NUM_THREADS','4')
import numpy as np
from projected_layer_lab import Layer,ROOT
from deltanet_lab import nmse


def coefficients(projected,w,history,A,dt):
    x=projected.astype(np.float64);n=8192
    conv=(history*w[:,:3]).sum(axis=1)+x[:n]*w[:,3]
    history[:,0]=history[:,1];history[:,1]=history[:,2];history[:,2]=x[:n]
    cur=conv/(1+np.exp(-conv));q=cur[:2048].reshape(16,128);k=cur[2048:4096].reshape(16,128)
    q=q/np.maximum(np.sqrt((q*q).sum(axis=1,keepdims=True)),1e-6)/np.sqrt(128)
    k=k/np.maximum(np.sqrt((k*k).sum(axis=1,keepdims=True)),1e-6)
    heads=np.arange(32)//2
    beta=1/(1+np.exp(-x[12288:12320]));decay=np.exp(A*np.log1p(np.exp(x[12320:]+dt)))
    return q[heads],k[heads],cur[4096:].reshape(32,128),beta,decay


def advance(state,coeff,decay32=False,store32=False):
    q,k,v,beta,decay=coeff
    if decay32:decay=decay.astype(np.float32).astype(np.float64)
    state*=decay[:,None,None]
    delta=(v-np.einsum('hkv,hk->hv',state,k))*beta[:,None]
    state+=k[:,:,None]*delta[:,None,:]
    if store32:state[:]=state.astype(np.float32)


def errors(a,b):return [nmse(x,y) for x,y in zip(a,b)]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--model',type=Path,default=Path('/tmp/bonaire-models/Ternary-Bonsai-2-9B-PTQ1_0.gguf'))
    p.add_argument('--inventory',type=Path,default=ROOT/'packages/inventories/bonsai-9b.json')
    p.add_argument('--descriptor',type=Path,default=ROOT/'engines/qwen35/descriptors/ternary-bonsai-2-9b.json')
    p.add_argument('--r1',type=Path,required=True);p.add_argument('--r2',type=Path,required=True)
    p.add_argument('--artifacts',type=Path,default=ROOT/'artifacts');p.add_argument('--steps',type=int,choices=[64,4096,16384],default=16384)
    p.add_argument('--state-variant',choices=['original','candidate','candidate2'],default='original')
    p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if socket.gethostname()!='strix-coordinator':p.exit(30,'Strix only\n')
    result=dict(schema_version=1,kind='recurrent-drift-diagnosis',status='running',qualification_claim=False,
                original_criterion='021795f:state16K<=max(1e-12,2*state64); unchanged',
                fixture_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),checkpoints=[])
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n')
    layer=Layer(a)
    if a.state_variant!='original':
        path=a.artifacts/('deltanet-'+a.state_variant+'-lab');m=json.loads((path/'manifest.json').read_text())
        if (m['target']!='gfx1151' or m['wavefront_size']!=64 or
            hashlib.sha256((path/'kernels.hsaco').read_bytes()).hexdigest()!=m['module_sha256'] or
            hashlib.sha256((ROOT/('references/diagnostic/deltanet_'+a.state_variant+'.cl')).read_bytes()).hexdigest()!=m['source_sha256']):
            raise ValueError('stale diagnostic candidate source/module')
        module=c.c_void_p();layer.hip.call('hipModuleLoad',c.byref(module),os.fsencode(path/'kernels.hsaco'))
        layer.hip.call('hipModuleUnload',layer.modules['state']);layer.modules['state']=module
        layer.module_records['state']=dict(module_sha256=m['module_sha256'],source_sha256=m['source_sha256'])
    b=layer.buffers;states={n:np.zeros((32,128,128),dtype=np.float64) for n in ('ideal','fed','decay32','store32','both32')}
    histories={n:np.zeros((8192,3),dtype=np.float64) for n in ('ideal','fed')}
    A=layer.weights['ssm_a'];dt=layer.weights['ssm_dt.bias'];w=layer.weights['ssm_conv1d.weight']
    result.update(modules=layer.module_records,source=layer.source,variant=a.state_variant,ssm_a=A.tolist(),
                  ssm_a_range=[float(A.min()),float(A.max())])
    rng=np.random.default_rng(8042);actual=np.empty(12352,dtype=np.float32)
    rounded_one=np.zeros(32,dtype=np.int64);mindecay=np.ones(32);maxdecay=np.zeros(32)
    try:
        for step in range(1,a.steps+1):
            x=rng.standard_normal(4096).astype(np.float32)*np.float32(0.2)
            layer.hip.call('hipMemcpy',b['x'],x.ctypes.data,x.nbytes,1)
            layer.norm(b['x'],'attn_norm.weight',b['norm']);layer.rotate(b['norm'],4096)
            layer.matvec('attn_qkv.weight',b['projected'])
            z=c.c_void_p(b['projected'].value+8192*4);beta=c.c_void_p(b['projected'].value+12288*4);alpha=c.c_void_p(b['projected'].value+12320*4)
            layer.matvec('attn_gate.weight',z)
            for stem,out in [('ssm_alpha.weight',alpha),('ssm_beta.weight',beta)]:
                layer.launch('basics','f32_gate',32,64,[layer.devices[stem],b['norm'],out,c.c_uint(32),c.c_uint(4096)])
            layer.hip.read(b['projected'],actual)
            norm=layer.ref_norm(x,'attn_norm.weight');rot=layer.ref_rot(norm)
            ideal=np.concatenate([layer.ref_mat('attn_qkv.weight',rot),layer.ref_mat('attn_gate.weight',rot),
                                  layer.ref_mat('ssm_beta.weight',norm),layer.ref_mat('ssm_alpha.weight',norm)])
            ideal_coeff=coefficients(ideal,w,histories['ideal'],A,dt);fed_coeff=coefficients(actual,w,histories['fed'],A,dt)
            advance(states['ideal'],ideal_coeff);advance(states['fed'],fed_coeff)
            advance(states['decay32'],fed_coeff,decay32=True);advance(states['store32'],fed_coeff,store32=True)
            advance(states['both32'],fed_coeff,decay32=True,store32=True)
            decay=fed_coeff[-1];rounded_one+=decay.astype(np.float32)==1;mindecay=np.minimum(mindecay,decay);maxdecay=np.maximum(maxdecay,decay)
            layer.launch('state','conv_silu_prism',32,256,[b['projected'],layer.devices['ssm_conv1d.weight'],layer.history_dev,c.c_uint(8192)])
            layer.launch('state','delta_step_prism',32,256,[b['projected'],layer.devices['ssm_a'],layer.devices['ssm_dt.bias'],layer.state_dev,
                         layer.devices['ssm_norm.weight'],b['delta'],c.c_uint(16),c.c_uint(32),c.c_float(layer.eps)])
            if step in (1,64,512,4096,16384) or step==a.steps:
                layer.hip.read(layer.state_dev,layer.state)
                metric=dict(steps=step,gpu_vs_ideal=nmse(layer.state,states['ideal']),gpu_vs_fed=nmse(layer.state,states['fed']),
                            projection_only=nmse(states['fed'],states['ideal']),decay32_only=nmse(states['decay32'],states['fed']),
                            store32_only=nmse(states['store32'],states['fed']),gpu_vs_decay32=nmse(layer.state,states['decay32']),
                            combined_decay_store32_only=nmse(states['both32'],states['fed']),
                            gpu_vs_store32=nmse(layer.state,states['store32']),
                            per_head_gpu_vs_fed=errors(layer.state,states['fed']),per_head_decay32=errors(states['decay32'],states['fed']),
                            per_head_store32=errors(states['store32'],states['fed']),
                            decay_min=mindecay.tolist(),decay_max=maxdecay.tolist(),decay_rounded_to_one_counts=rounded_one.tolist())
                result['checkpoints'].append(metric);a.output.write_text(json.dumps(result,indent=2)+'\n')
                print(json.dumps({k:v for k,v in metric.items() if not isinstance(v,list)}),flush=True)
        result['status']='complete'
    finally:
        layer.close();a.output.write_text(json.dumps(result,indent=2)+'\n')
    return 0


if __name__=='__main__':raise SystemExit(main())
