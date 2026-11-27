#!/usr/bin/env python3
"""Actual-weight Bonsai9B DeltaNet block: full mixer/FFN/residual R4 slice.

Frozen gate: NMSE<=1e-7 for raw unsigned-norm alpha/beta, QKV/Z projections,
final block output and recurrent state at requested checkpoints1/64/16384.
At16K state NMSE must also stay <=max(1e-12,2*the64-step state NMSE).
Actual source hashes/imports and model-specific R1/R2 must pass first. GPU
weights remain PTQ/F32; decoded FP64 weights exist only in the Strix oracle.
Passing this recurrent block does not qualify the attention block/full model.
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
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'tools/compile'))
from lab_hip import Hip
from packages.build_package import tensor_action
from references.ptq_codec import decode_numpy,repack_numpy
from references.fwht import transform_numpy
from references.deltanet_lab import reference_step,nmse


class Layer:
    def __init__(self,a):
        self.hip=Hip('/nix/store/v3d00ng6wksn9ygxzbbn1nshxbnsxfq5-clr-7.2.3/lib/libamdhip64.so')
        self.modules={};self.module_records={}
        for key,folder,source in [('ptq','ptq-lab','kernels/ptq1_0/bonaire.cl'),
                                  ('basics','qwen35-basics-lab','kernels/qwen35/basics.cl'),
                                  ('state','deltanet-lab','kernels/deltanet/prism.cl'),
                                  ('layer','layer-primitives-lab','kernels/qwen35/layer.cl')]:
            path=a.artifacts/folder;m=json.loads((path/'manifest.json').read_text())
            raw=(path/'kernels.hsaco').read_bytes()
            if (m['target']!='gfx1151' or m['wavefront_size']!=64 or
                hashlib.sha256(raw).hexdigest()!=m['module_sha256'] or
                hashlib.sha256((ROOT/source).read_bytes()).hexdigest()!=m['source_sha256']):
                raise ValueError('wrong/stale source-retargeted module')
            module=c.c_void_p();self.hip.call('hipModuleLoad',c.byref(module),os.fsencode(path/'kernels.hsaco'))
            self.modules[key]=module;self.module_records[key]=dict(module_sha256=m['module_sha256'],source_sha256=m['source_sha256'])
        self.info=json.loads(a.inventory.read_text());self.desc=json.loads(a.descriptor.read_text())
        self.proof=json.loads(a.r1.read_text());r2=json.loads(a.r2.read_text())
        self.source=self.info['source'];self.meta=self.info['metadata']
        if self.proof['status']!='pass' or r2['status']!='pass':raise ValueError('R1/R2 prerequisite failed')
        for p in (self.proof,r2):
            if not any(s.get('sha256')==self.source['published_sha256'] for s in p['sources']):raise ValueError('source/prerequisite differs')
        if self.desc['hidden_size']!=4096 or self.desc['trunk_layers']!=32 or self.desc['layer_types'][0]!='deltanet':
            raise ValueError('this fixture requires the published Bonsai9B block0')
        self.tables={t['name']:t for t in self.info['tensors']}
        self.r1={t['name']:t for t in self.proof['tensors']}
        self.weights={};self.devices={};self.imports=[]
        names=['attn_norm.weight','post_attention_norm.weight','attn_qkv.weight','attn_gate.weight',
               'ssm_alpha.weight','ssm_beta.weight','ssm_conv1d.weight','ssm_a','ssm_dt.bias','ssm_norm.weight',
               'ssm_out.weight','ffn_gate.weight','ffn_up.weight','ffn_down.weight']
        with a.model.open('rb') as source:
            for stem in names:
                name='blk.0.'+stem;t=self.tables[name];source.seek(t['absolute_offset']);raw=source.read(t['bytes'])
                digest=hashlib.sha256(raw).hexdigest();proof=self.r1[name]
                if digest!=proof.get('source_sha256',proof.get('sha256')):raise ValueError('actual tensor hash differs from all-block R1')
                action=tensor_action(t,self.desc);perm=action['permutation']
                if t['codec']=='PTQ1_0':
                    columns,rows=t['dims'];data=np.frombuffer(raw,dtype=np.uint8).reshape(rows,columns//128*28)
                    if perm is not None:data=data[perm]
                    trits,d=decode_numpy(data.tobytes())
                    matrix=((trits.astype(np.float64)-1)*d.view('<f2').astype(np.float64)[:,None]).reshape(rows,columns)
                    self.weights[stem]=matrix
                    packed=np.frombuffer(repack_numpy(data.tobytes(),rows,columns),dtype=np.uint8)
                    self.devices[stem]=self.hip.buffer(packed)
                elif t['codec']=='F32':
                    data=np.frombuffer(raw,dtype='<f4').copy().reshape(tuple(reversed(t['dims'])))
                    if perm is not None:data=data[perm]
                    self.weights[stem]=data.astype(np.float64)
                    self.devices[stem]=self.hip.buffer(np.ascontiguousarray(data))
                else:raise ValueError('unexpected source tensor precision')
                self.imports.append(dict(name=name,codec=t['codec'],source_sha256=digest,action=action['kind']))
        if not (self.weights['ssm_a']<0).all():raise ValueError('ssm_a is already negative-exp; do not fold again')
        signs=self.meta['prism.hadamard.sign_values'];offset=0;self.signs={};self.sign_devices={}
        for width in self.meta['prism.hadamard.sign_widths']:
            v=np.array(signs[offset:offset+width],dtype=np.float32);offset+=width
            if len(v)!=width or not np.isin(v,[-1,1]).all():raise ValueError('bad exact signs')
            self.signs[width]=v;self.sign_devices[width]=self.hip.buffer(v)
        self.buffers={}
        for name,count in [('x',4096),('norm',4096),('rot',12288),('sums',96),('projected',12352),
                           ('delta',4096),('mix',4096),('gate',12288),('up',12288),('act',12288),('down',4096)]:
            self.buffers[name]=self.hip.buffer(np.zeros(count,dtype=np.float32))
        self.state=np.zeros((32,128,128),dtype=np.float32);self.history=np.zeros((8192,3),dtype=np.float32)
        self.state_dev=self.hip.buffer(self.state);self.history_dev=self.hip.buffer(self.history)
        self.oracle_state=self.state.astype(np.float64);self.oracle_history=self.history.astype(np.float64)
        self.eps=float(self.meta['qwen35.attention.layer_norm_rms_epsilon'])

    def launch(self,module,name,groups,local,args):
        self.hip.module=self.modules[module];self.hip.launch(name,groups,local,args)

    def norm(self,x,weight,out):
        self.launch('layer','norm_f32',1,256,[x,self.devices[weight],out,c.c_uint(4096),c.c_float(self.eps)])

    def rotate(self,x,width):
        self.launch('basics','fwht_4096',width//4096,256,[x,self.sign_devices[width],self.buffers['rot'],c.c_uint(width)])
        self.launch('layer','sum128_f32',width//128,64,[self.buffers['rot'],self.buffers['sums']])

    def matvec(self,weight,out):
        rows,columns=self.weights[weight].shape
        self.launch('ptq','ta_mv',rows//64,256,[self.devices[weight],self.buffers['rot'],self.buffers['sums'],out,c.c_uint(columns//128)])

    def ref_norm(self,x,weight):
        y=x.astype(np.float64);return (y/np.sqrt(np.mean(y*y)+self.eps)*self.weights[weight]).astype(np.float32)

    def ref_rot(self,x):
        n=len(x);signs=self.signs[n]
        return transform_numpy(x,signs,4096)

    def ref_mat(self,weight,x):return (self.weights[weight]@x.astype(np.float64)).astype(np.float32)

    def step(self,x,checkpoint,output_checkpoints_only=False):
        b=self.buffers;self.hip.call('hipMemcpy',b['x'],x.ctypes.data,x.nbytes,1)
        self.norm(b['x'],'attn_norm.weight',b['norm']);self.rotate(b['norm'],4096)
        self.matvec('attn_qkv.weight',b['projected'])
        z=c.c_void_p(b['projected'].value+8192*4);beta=c.c_void_p(b['projected'].value+12288*4);alpha=c.c_void_p(b['projected'].value+12320*4)
        self.matvec('attn_gate.weight',z)
        for stem,out in [('ssm_alpha.weight',alpha),('ssm_beta.weight',beta)]:
            self.launch('basics','f32_gate',32,64,[self.devices[stem],b['norm'],out,c.c_uint(32),c.c_uint(4096)])
        norm=self.ref_norm(x,'attn_norm.weight');rot=self.ref_rot(norm)
        projected=np.concatenate([self.ref_mat('attn_qkv.weight',rot),self.ref_mat('attn_gate.weight',rot),
                                  self.ref_mat('ssm_beta.weight',norm),self.ref_mat('ssm_alpha.weight',norm)])
        metrics={}
        if checkpoint:
            actual=np.empty(12352,dtype=np.float32);self.hip.read(b['projected'],actual)
            metrics.update(qkv_nmse=nmse(actual[:8192],projected[:8192]),z_nmse=nmse(actual[8192:12288],projected[8192:12288]),
                           beta_unsigned_norm_nmse=nmse(actual[12288:12320],projected[12288:12320]),
                           alpha_unsigned_norm_nmse=nmse(actual[12320:],projected[12320:]))
        self.launch('state','conv_silu_prism',32,256,[b['projected'],self.devices['ssm_conv1d.weight'],self.history_dev,c.c_uint(8192)])
        self.launch('state','delta_step_prism',32,256,[b['projected'],self.devices['ssm_a'],self.devices['ssm_dt.bias'],self.state_dev,
                      self.devices['ssm_norm.weight'],b['delta'],c.c_uint(16),c.c_uint(32),c.c_float(self.eps)])
        delta=reference_step(projected,self.weights['ssm_conv1d.weight'],self.oracle_history,self.oracle_state,
                             self.weights['ssm_a'],self.weights['ssm_dt.bias'],self.weights['ssm_norm.weight'],16,32,self.eps).astype(np.float32).reshape(-1)
        # Inputs are copied anew each token. Only the conv/recurrent states
        # above persist; output projection and FFN do not feed either state.
        if output_checkpoints_only and not checkpoint:return metrics
        self.rotate(b['delta'],4096);self.matvec('ssm_out.weight',b['mix'])
        self.launch('layer','residual_f32',16,256,[b['x'],b['mix'],c.c_uint(4096)])
        mixed=self.ref_mat('ssm_out.weight',self.ref_rot(delta));residual=(x+mixed).astype(np.float32)
        self.norm(b['x'],'post_attention_norm.weight',b['norm']);self.rotate(b['norm'],4096)
        self.matvec('ffn_gate.weight',b['gate']);self.matvec('ffn_up.weight',b['up'])
        self.launch('layer','silu_mul_f32',48,256,[b['gate'],b['up'],b['act'],c.c_uint(12288)])
        self.rotate(b['act'],12288);self.matvec('ffn_down.weight',b['down'])
        self.launch('layer','residual_f32',16,256,[b['x'],b['down'],c.c_uint(4096)])
        ffn_norm=self.ref_norm(residual,'post_attention_norm.weight');ffn_rot=self.ref_rot(ffn_norm)
        gate=self.ref_mat('ffn_gate.weight',ffn_rot);up=self.ref_mat('ffn_up.weight',ffn_rot)
        act=(gate.astype(np.float64)/(1+np.exp(-gate.astype(np.float64)))*up.astype(np.float64)).astype(np.float32)
        expected=(residual+self.ref_mat('ffn_down.weight',self.ref_rot(act))).astype(np.float32)
        if checkpoint:
            actual=np.empty(4096,dtype=np.float32);self.hip.read(b['x'],actual);self.hip.read(self.state_dev,self.state);self.hip.read(self.history_dev,self.history)
            metrics.update(output_nmse=nmse(actual,expected),state_nmse=nmse(self.state,self.oracle_state),
                           conv_history_nmse=nmse(self.history,self.oracle_history))
        return metrics

    def close(self):
        self.hip.release_buffers()
        for module in self.modules.values():self.hip.call('hipModuleUnload',module)
        self.hip.module=c.c_void_p();self.hip.close()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--model',type=Path,default=Path('/tmp/bonaire-models/Ternary-Bonsai-2-9B-PTQ1_0.gguf'))
    p.add_argument('--inventory',type=Path,default=ROOT/'packages/inventories/bonsai-9b.json')
    p.add_argument('--descriptor',type=Path,default=ROOT/'engines/qwen35/descriptors/ternary-bonsai-2-9b.json')
    p.add_argument('--r1',type=Path,required=True);p.add_argument('--r2',type=Path,required=True)
    p.add_argument('--artifacts',type=Path,default=ROOT/'artifacts');p.add_argument('--steps',type=int,choices=[1,64,16384],default=64)
    p.add_argument('--output-checkpoints-only',action='store_true',
                   help='run full recurrent update each token; output/FFN only at declared endpoints')
    p.add_argument('--criterion-snapshot',type=Path,
                   help='JSON criterion_commit and source_files SHA map checked before GPU use')
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    if socket.gethostname()!='strix-coordinator':p.exit(30,'Strix only\n')
    snapshot=None
    if a.criterion_snapshot:
        snapshot=json.loads(a.criterion_snapshot.read_text())
        if not snapshot.get('criterion_commit') or not snapshot.get('source_files'):
            p.exit(20,'incomplete criterion snapshot\n')
        for relative,expected in snapshot['source_files'].items():
            path=Path(relative)
            if path.is_absolute() or '..' in path.parts or hashlib.sha256((ROOT/path).read_bytes()).hexdigest()!=expected:
                p.exit(20,'staged source differs from criterion snapshot: '+relative+'\n')
    result=dict(schema_version=1,gate='B1-R4-recurrent-layer',status='running',evidence_location='gfx1151-wave64-lab',
                package='ternary-bonsai-2-9b',layer=0,steps_requested=a.steps,scope='complete actual-weight recurrent block; attention layer/full model not qualified',
                output_schedule='checkpoints-only; recurrent state updated everytoken' if a.output_checkpoints_only else 'full block everytoken',
                criterion_snapshot=snapshot,
                criterion=dict(nmse_max=1e-7,state_16k_vs64='<=max(1e-12,2*state_nmse64)',
                               alpha_beta_input='unsigned unrotated norm; signs only in FWHT'),checkpoints=[])
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n')
    layer=Layer(a);result.update(source=layer.source,modules=layer.module_records,imports=layer.imports)
    rng=np.random.default_rng(8042)
    try:
        for step in range(1,a.steps+1):
            x=rng.standard_normal(4096).astype(np.float32)*np.float32(0.2)
            check=step in (1,64,16384) or step==a.steps
            metrics=layer.step(x,check,a.output_checkpoints_only)
            if check:
                passed=all(v<=1e-7 for v in metrics.values())
                if step==16384:
                    baseline=next(p['state_nmse'] for p in result['checkpoints'] if p['steps']==64)
                    limit=max(1e-12,2*baseline)
                    passed=passed and metrics['state_nmse']<=limit
                    metrics['state_drift_limit']=limit
                result['checkpoints'].append(dict(steps=step,**metrics,pass_gate=passed))
                a.output.write_text(json.dumps(result,indent=2)+'\n')
                print(json.dumps(result['checkpoints'][-1]),flush=True)
        result['status']='pass' if all(p['pass_gate'] for p in result['checkpoints']) else 'fail'
    finally:
        layer.close();a.output.write_text(json.dumps(result,indent=2)+'\n')
    return 0 if result['status']=='pass' else 10


if __name__=='__main__':raise SystemExit(main())
