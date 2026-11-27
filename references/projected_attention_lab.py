#!/usr/bin/env python3
"""Complete actual-weight Bonsai9B attention block3 and FFN, T1/64/16384.

Predeclared gate: every checkpoint projection/Q/FP16-KV/attention/final-output
NMSE<=1e-7 against NP64. Shared source R1/R2 prerequisite. F16 cache rounds
before oracle attention; Q/gate is interleaved per head and gamma folded.
Text MRoPE uses equal positions in all sections, NeoX64 of head256.
This fixture qualifies one attention block, not full-model decode or quality.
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
from references.projected_layer_lab import Layer
from references.deltanet_lab import nmse


class AttentionLayer(Layer):
    def __init__(self,a):
        self.hip=Hip('/nix/store/v3d00ng6wksn9ygxzbbn1nshxbnsxfq5-clr-7.2.3/lib/libamdhip64.so')
        self.modules={};self.module_records={}
        for key,folder,source in [('ptq','ptq-lab','kernels/ptq1_0/bonaire.cl'),
                                  ('basics','qwen35-basics-lab','kernels/qwen35/basics.cl'),
                                  ('attention','attn-f16-lab','kernels/attn/f16.cl'),
                                  ('prepare','attention-prepare-lab','kernels/attn/prepare.cl'),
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
        if self.desc['hidden_size']!=4096 or self.desc['trunk_layers']!=32 or self.desc['layer_types'][3]!='attention':
            raise ValueError('this fixture requires the published Bonsai9B block3')
        self.tables={t['name']:t for t in self.info['tensors']}
        self.r1={t['name']:t for t in self.proof['tensors']}
        self.weights={};self.devices={};self.imports=[]
        names=['attn_norm.weight','post_attention_norm.weight','attn_q.weight','attn_k.weight',
               'attn_v.weight','attn_q_norm.weight','attn_k_norm.weight','attn_output.weight',
               'ffn_gate.weight','ffn_up.weight','ffn_down.weight']
        with a.model.open('rb') as source:
            for stem in names:
                name='blk.3.'+stem;t=self.tables[name];source.seek(t['absolute_offset']);raw=source.read(t['bytes'])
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
        signs=self.meta['prism.hadamard.sign_values'];offset=0;self.signs={};self.sign_devices={}
        for width in self.meta['prism.hadamard.sign_widths']:
            v=np.array(signs[offset:offset+width],dtype=np.float32);offset+=width
            if len(v)!=width or not np.isin(v,[-1,1]).all():raise ValueError('bad exact signs')
            self.signs[width]=v;self.sign_devices[width]=self.hip.buffer(v)
        self.buffers={}
        for name,count in [('x',4096),('norm',4096),('rot',12288),('sums',96),('projected',8192),
                           ('k',1024),('v',1024),('q',4096),('attn_gate',4096),('attention',4096),
                           ('gated',4096),('mix',4096),('gate',12288),('up',12288),('act',12288),('down',4096),
                           ('partial',((a.steps+127)//128)*4096),('stats',((a.steps+127)//128)*32)]:
            self.buffers[name]=self.hip.buffer(np.zeros(count,dtype=np.float32))
        self.kcache=np.zeros((a.steps,4,256),dtype=np.float16);self.vcache=self.kcache.copy()
        self.kdev=self.hip.buffer(self.kcache);self.vdev=self.hip.buffer(self.vcache)
        self.eps=float(self.meta['qwen35.attention.layer_norm_rms_epsilon'])
        # GGML text MRoPE has equal T/H/W positions. All32 frequencies advance
        # together across sections11/11/10, using FP32 iterative theta scaling.
        theta_scale=np.float32(float(self.desc['rope_theta'])**(-2/64))
        theta=np.arange(a.position_base,a.position_base+a.steps,dtype=np.float32)
        self.rope=np.empty((a.steps,32,2),dtype=np.float32)
        for pair in range(32):
            self.rope[:,pair,0]=np.cos(theta.astype(np.float64)).astype(np.float32)
            self.rope[:,pair,1]=np.sin(theta.astype(np.float64)).astype(np.float32)
            theta*=theta_scale
        python_rope=self.rope.copy()
        build=json.loads(a.rope_oracle.with_suffix('.build.json').read_text())
        oracle_source=ROOT/'references/prism/rope_oracle.c'
        if (hashlib.sha256(oracle_source.read_bytes()).hexdigest()!=build['source_sha256'] or
            hashlib.sha256(a.rope_oracle.read_bytes()).hexdigest()!=build['module_sha256']):
            raise ValueError('stale pinned C RoPE oracle/source')
        if (self.desc['rope_dims']!=64 or self.desc['rope_theta']!=10000000 or self.desc['head_dim']!=256 or
            self.meta['qwen35.rope.dimension_sections']!=[11,11,10,0] or
            any('rope.scaling' in key for key in self.meta) or
            any('rope_freq' in name for name in self.tables)):
            raise ValueError('C oracle only supports the exact unscaled published text MRoPE convention')
        oracle=c.CDLL(str(a.rope_oracle))
        oracle.prism_qwen35_text_rope.argtypes=[c.c_void_p,c.c_uint32,c.c_uint32,c.c_float]
        oracle.prism_qwen35_text_rope.restype=None
        oracle.prism_qwen35_text_rope(self.rope.ctypes.data,a.position_base,a.steps,c.c_float(self.desc['rope_theta']))
        table_error=nmse(python_rope,self.rope.astype(np.float64))
        self.table_report=dict(build=build,table_sha256=hashlib.sha256(self.rope.tobytes()).hexdigest(),
                               independent_python_nmse=table_error,
                               independent_python_bit_mismatches=int(np.sum(python_rope.view(np.uint32)!=self.rope.view(np.uint32))),
                               independent_python_max_abs=float(np.max(np.abs(python_rope.astype(np.float64)-self.rope))),
                               pass_gate=table_error<=1e-7)
        if not self.table_report['pass_gate']:raise ValueError('independent Python/C RoPE table NMSE exceeds gate')
        self.ropedev=self.hip.buffer(self.rope)

    def ref_qk(self,x,weight,position):
        norm=(x.astype(np.float64)/np.sqrt(np.mean(x.astype(np.float64)**2,axis=1,keepdims=True)+self.eps)*self.weights[weight]).astype(np.float32)
        out=norm.copy();co=self.rope[position,:,0];si=self.rope[position,:,1]
        # Scalar products/adds follow Prism non-fused F32 rotate_pairs.
        out[:,:32]=(norm[:,:32]*co-norm[:,32:64]*si).astype(np.float32)
        out[:,32:64]=(norm[:,:32]*si+norm[:,32:64]*co).astype(np.float32)
        return out

    def step(self,x,position,checkpoint,output_checkpoints_only=False):
        b=self.buffers;self.hip.call('hipMemcpy',b['x'],x.ctypes.data,x.nbytes,1)
        self.norm(b['x'],'attn_norm.weight',b['norm']);self.rotate(b['norm'],4096)
        self.matvec('attn_q.weight',b['projected']);self.matvec('attn_k.weight',b['k']);self.matvec('attn_v.weight',b['v'])
        rot=self.ref_rot(self.ref_norm(x,'attn_norm.weight'))
        qg=self.ref_mat('attn_q.weight',rot).reshape(16,512)
        k=self.ref_mat('attn_k.weight',rot).reshape(4,256);v=self.ref_mat('attn_v.weight',rot).reshape(4,256)
        q=self.ref_qk(qg[:,:256],'attn_q_norm.weight',position)
        self.kcache[position]=self.ref_qk(k,'attn_k_norm.weight',position).astype(np.float16)
        self.vcache[position]=v.astype(np.float16)
        self.launch('prepare','qk_rope_f16',20,256,[b['projected'],b['k'],b['v'],self.devices['attn_q_norm.weight'],
                    self.devices['attn_k_norm.weight'],self.ropedev,b['q'],self.kdev,self.vdev,b['attn_gate'],c.c_uint(position),c.c_float(self.eps)])
        # New external x is copied at the next token. Only K/V persists;
        # attention/output/FFN do not feed the next token's cache write.
        if output_checkpoints_only and not checkpoint:return {}
        sequence=position+1
        parts=(sequence+127)//128
        self.launch('attention','attn_part_f16_r4',4*parts,256,[b['q'],self.kdev,self.vdev,b['partial'],b['stats'],
                    c.c_uint(sequence),c.c_uint(4),c.c_uint(128)])
        self.launch('attention','attn_merge_f16',16,64,[b['partial'],b['stats'],b['attention'],c.c_uint(16),c.c_uint(parts)])
        self.launch('prepare','sigmoid_gate_f32',16,256,[b['attention'],b['attn_gate'],b['gated'],c.c_uint(4096)])
        expected_attn=np.empty((16,256),dtype=np.float64)
        for kv in range(4):
            keys=self.kcache[:sequence,kv].astype(np.float64);values=self.vcache[:sequence,kv].astype(np.float64)
            scores=(keys@q[kv*4:kv*4+4].astype(np.float64).T)/16
            prob=np.exp(scores-np.max(scores,axis=0,keepdims=True));prob/=prob.sum(axis=0,keepdims=True)
            expected_attn[kv*4:kv*4+4]=prob.T@values
        gated=(expected_attn/(1+np.exp(-qg[:,256:].astype(np.float64)))).astype(np.float32).reshape(-1)
        self.rotate(b['gated'],4096);self.matvec('attn_output.weight',b['mix'])
        self.launch('layer','residual_f32',16,256,[b['x'],b['mix'],c.c_uint(4096)])
        residual=(x+self.ref_mat('attn_output.weight',self.ref_rot(gated))).astype(np.float32)
        self.norm(b['x'],'post_attention_norm.weight',b['norm']);self.rotate(b['norm'],4096)
        self.matvec('ffn_gate.weight',b['gate']);self.matvec('ffn_up.weight',b['up'])
        self.launch('layer','silu_mul_f32',48,256,[b['gate'],b['up'],b['act'],c.c_uint(12288)])
        self.rotate(b['act'],12288);self.matvec('ffn_down.weight',b['down'])
        self.launch('layer','residual_f32',16,256,[b['x'],b['down'],c.c_uint(4096)])
        ffnrot=self.ref_rot(self.ref_norm(residual,'post_attention_norm.weight'))
        gate=self.ref_mat('ffn_gate.weight',ffnrot);up=self.ref_mat('ffn_up.weight',ffnrot)
        act=(gate.astype(np.float64)/(1+np.exp(-gate.astype(np.float64)))*up.astype(np.float64)).astype(np.float32)
        expected=(residual+self.ref_mat('ffn_down.weight',self.ref_rot(act))).astype(np.float32)
        metrics={}
        if checkpoint:
            for name,want in [('projected',qg.reshape(-1)),('q',q.reshape(-1)),('attention',expected_attn.reshape(-1)),('x',expected)]:
                actual=np.empty(want.shape,dtype=np.float32);self.hip.read(b[name],actual)
                metrics[name+'_nmse']=nmse(actual,want)
            for name,device,want in [('kcache',self.kdev,self.kcache),('vcache',self.vdev,self.vcache)]:
                actual=np.empty_like(want);self.hip.read(device,actual)
                metrics[name+'_nmse']=nmse(actual[:sequence].astype(np.float32),want[:sequence].astype(np.float32))
                metrics[name+'_half_bit_mismatches']=int(np.sum(actual[:sequence].view(np.uint16)!=want[:sequence].view(np.uint16)))
        return metrics


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--model',type=Path,default=Path('/tmp/bonaire-models/Ternary-Bonsai-2-9B-PTQ1_0.gguf'))
    p.add_argument('--inventory',type=Path,default=ROOT/'packages/inventories/bonsai-9b.json')
    p.add_argument('--descriptor',type=Path,default=ROOT/'engines/qwen35/descriptors/ternary-bonsai-2-9b.json')
    p.add_argument('--r1',type=Path,required=True);p.add_argument('--r2',type=Path,required=True)
    p.add_argument('--artifacts',type=Path,default=ROOT/'artifacts');p.add_argument('--steps',type=int,choices=[1,64,16384],default=64)
    p.add_argument('--position-base',type=int,choices=[0,16320],default=0)
    p.add_argument('--rope-oracle',type=Path,default=Path('/tmp/bonaire-rope-oracle.so'))
    p.add_argument('--output-checkpoints-only',action='store_true',
                   help='write every KV position; full attention/output/FFN only at declared endpoints')
    p.add_argument('--criterion-snapshot',type=Path,
                   help='JSON criterion_commit and source_files SHA map checked before GPU use')
    p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if socket.gethostname()!='strix-coordinator':p.exit(30,'Strix only\n')
    if a.position_base+a.steps>16384:p.exit(20,'fixture positions must remain within16K\n')
    snapshot=None
    if a.criterion_snapshot:
        snapshot=json.loads(a.criterion_snapshot.read_text())
        if not snapshot.get('criterion_commit') or not snapshot.get('source_files'):
            p.exit(20,'incomplete criterion snapshot\n')
        for relative,expected in snapshot['source_files'].items():
            path=Path(relative)
            if path.is_absolute() or '..' in path.parts or hashlib.sha256((ROOT/path).read_bytes()).hexdigest()!=expected:
                p.exit(20,'staged source differs from criterion snapshot: '+relative+'\n')
    result=dict(schema_version=1,gate='B1-R4-attention-layer',status='running',evidence_location='gfx1151-wave64-lab',
                package='ternary-bonsai-2-9b',layer=3,steps_requested=a.steps,position_base=a.position_base,
                scope='complete actual-weight attention block with F16 KV; full-model not qualified',
                cache_history_tokens=a.steps,
                output_schedule='full block outputs at1/64/16K; every KV position written' if a.output_checkpoints_only else 'full block everytoken',
                criterion_snapshot=snapshot,
                criterion=dict(nmse_max=1e-7,rope_table='pinned C powf/cosf/sinf text specialization; independent Python NMSE<=1e-7',
                               half_bit_mismatches='reported; NMSE gate includes mandatory F16 rounding'),checkpoints=[])
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n')
    try:layer=AttentionLayer(a)
    except (ValueError,OSError,RuntimeError) as error:
        result.update(status='infrastructure_error',error=str(error));a.output.write_text(json.dumps(result,indent=2)+'\n');raise
    canonical=lambda value:hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    result.update(source=layer.source,modules=layer.module_records,imports=layer.imports,rope_table=layer.table_report,
                  descriptor_sha256=canonical(layer.desc),inventory_sha256=canonical(layer.info),
                  r1_receipt_sha256=hashlib.sha256(a.r1.read_bytes()).hexdigest(),
                  r2_receipt_sha256=hashlib.sha256(a.r2.read_bytes()).hexdigest())
    rng=np.random.default_rng(8053)
    try:
        for position in range(a.steps):
            x=rng.standard_normal(4096).astype(np.float32)*np.float32(0.2)
            metrics=layer.step(x,position,position in (0,63,16383) or position==a.steps-1,a.output_checkpoints_only)
            if metrics:
                passed=all(v<=1e-7 for k,v in metrics.items() if k.endswith('_nmse'))
                result['checkpoints'].append(dict(steps=position+1,absolute_position=a.position_base+position,**metrics,pass_gate=passed))
                a.output.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result['checkpoints'][-1]),flush=True)
        result['status']='pass' if all(p['pass_gate'] for p in result['checkpoints']) else 'fail'
    finally:
        layer.close();a.output.write_text(json.dumps(result,indent=2)+'\n')
    return 0 if result['status']=='pass' else 10


if __name__=='__main__':raise SystemExit(main())
