#!/usr/bin/env python3
"""Frozen R10 gate: actual Bonsai27B unsigned-basis F32 alpha/beta.

Run on Strix only, after the verifier/criteria source checkpoint. All 48
recurrent layers use the exact published norm and two 48x5120 F32 tensors.
The oracle is numpy FP64 on an explicitly rounded F32 norm output; it is not
Prism CPU's Q8 matmul. Wrong signed/rotated/sign-folded/refolded inputs must
exceed NMSE 1e-3 on every nonzero fixture. Correct F32 projections must stay
within NMSE 1e-7. Compensated sign folding is an exact diagnostic identity,
never a change to a published weight file or package. No model inference,
recurrent-state, full-layer, performance or PS4 qualification follows.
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
os.environ.setdefault('OMP_NUM_THREADS','4')
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from references.fwht import transform_numpy

PIN='28a7093cc25bc151cc2b284c5570f12ce343fdcf'
MODEL_SHA='929560ec9d37cf3cadd4b00cc87b51c570082a628dd830b4692dc0b2ed18dbbe'
MODEL_BYTES=5993834848
GPU_LAYERS=(0,30,62)
CRITERIA={
    'positive_nmse_max':1e-7,
    'negative_nmse_min':1e-3,
    'norm_formula':'f32(x_f64/sqrt(mean(x_f64*x_f64)+published_epsilon)*published_norm_f64)',
    'canonical_projection':'published_gate_f64 @ unsigned_unrotated_norm_f32.astype(f64)',
    'cpu_projection':'published_gate_f32 @ unsigned_unrotated_norm_f32',
    'negative_controls':['wrong_signed_input','wrong_rotated_input','wrong_sign_folded_norm','wrong_refolded_1_plus_w_norm'],
    'negative_fixture_rule':'every nonzero fixture, both gates, all48 recurrent layers',
    'bit_exact_expectations':['published selected tensor bytes match complete R1 SHA256',
        'unsigned norm survives independent FWHT preparation unchanged',
        'sign-folded norm bits equal signed canonical norm bits',
        'NP64 compensated (W*D)@(D*x) bits equal W@x bits',
        'zero fixture yields positive-zero F32 outputs',
        'optional GPU compensated-fold output bits equal canonical GPU output bits'],
    'fixtures':['zero','negative_sign_impulse','gaussian_seed_20261127','gaussian_seed_20261128',
                'near_zero_seed_20261129_scale_1e-12','alternating_quarter'],
    'cpu_layers':'all48 published recurrent layers',
    'gpu_layers':list(GPU_LAYERS),
    'gpu_scope':'optional existing gfx1151-wave64 f32_gate only; norm/rotation prepared by host',
}

def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def bits_equal(a,b):
    return a.dtype==b.dtype and a.shape==b.shape and a.tobytes()==b.tobytes()

def nmse(actual,expected):
    difference=np.asarray(actual,dtype=np.float64)-expected
    return float(np.sum(difference*difference)/max(float(np.sum(expected*expected)),1e-30))

def norm(x,weight,eps):
    x=x.astype(np.float64)
    return (x/np.sqrt(np.mean(x*x)+eps)*weight.astype(np.float64)).astype(np.float32)

def fixtures(signs,normalizer,alpha,beta):
    choices=np.flatnonzero((signs<0)&(normalizer!=0)&np.any(alpha!=0,axis=0)&np.any(beta!=0,axis=0))
    if not len(choices):raise ValueError('no nonzero published negative-sign impulse column')
    impulse=np.zeros(5120,dtype=np.float32);impulse[int(choices[0])]=1
    return [('zero',np.zeros(5120,dtype=np.float32)),('negative_sign_impulse',impulse),
            ('gaussian_seed_20261127',np.random.default_rng(20261127).standard_normal(5120).astype(np.float32)),
            ('gaussian_seed_20261128',np.random.default_rng(20261128).standard_normal(5120).astype(np.float32)),
            ('near_zero_seed_20261129_scale_1e-12',np.random.default_rng(20261129).standard_normal(5120).astype(np.float32)*np.float32(1e-12)),
            ('alternating_quarter',np.where(np.arange(5120)%2,np.float32(-.25),np.float32(.25)))]

def criterion_snapshot(path,gpu):
    snapshot=json.loads(path.read_text())
    files=snapshot.get('source_files',{})
    required={'references/r10_alpha_beta.py','references/fwht.py','packages/inventories/bonsai-27b.json',
              'qualification/evidence/ptq/r1-bonsai-27b.json'}
    if gpu:required|={'tools/compile/lab_hip.py','kernels/qwen35/basics.cl','qualification/evidence/ptq/basics-lab-manifest.json'}
    if not snapshot.get('criterion_commit') or not required.issubset(files):
        raise ValueError('criterion snapshot omits commit or verifier/reference/input identities')
    for relative,expected in files.items():
        p=Path(relative)
        if p.is_absolute() or '..' in p.parts or sha(ROOT/p)!=expected:
            raise ValueError('source differs from criterion checkpoint: '+relative)
    return snapshot

class GateGpu:
    def __init__(self,directory):
        sys.path.insert(0,str(ROOT/'tools/compile'))
        from lab_hip import Hip,HIP
        self.hip=Hip(HIP);self.record={}
        try:
            manifest=json.loads((directory/'manifest.json').read_text())
            declared=json.loads((ROOT/'qualification/evidence/ptq/basics-lab-manifest.json').read_text())
            if (manifest['target']!='gfx1151' or manifest['wavefront_size']!=64 or
                manifest['source_sha256']!=sha(ROOT/'kernels/qwen35/basics.cl') or
                manifest['module_sha256']!=sha(directory/'kernels.hsaco') or
                manifest['module_sha256']!=declared['module_sha256']):
                raise ValueError('wrong/stale existing source-retargeted gate module')
            kernel=manifest['kernels']['f32_gate']
            if kernel['local_dims']!=[64,1,1] or kernel['wavefront_size']!=64:
                raise ValueError('f32_gate geometry differs')
            self.hip.load(directory/'kernels.hsaco')
            self.record=dict(source_sha256=manifest['source_sha256'],module_sha256=manifest['module_sha256'],
                             helper_sha256=sha(ROOT/'tools/compile/lab_hip.py'),device=self.hip.name,
                             target='gfx1151',wavefront_size=64,hardware='Strix correctness lab only')
        except Exception:
            self.hip.close();raise
    def project(self,weight,x):
        try:
            out=np.zeros(48,dtype=np.float32)
            w=self.hip.buffer(np.ascontiguousarray(weight,dtype=np.float32));v=self.hip.buffer(np.ascontiguousarray(x,dtype=np.float32))
            result=self.hip.buffer(out)
            self.hip.launch('f32_gate',48,64,[w,v,result,c.c_uint(48),c.c_uint(5120)])
            self.hip.read(result,out);return out
        finally:self.hip.release_buffers()
    def close(self):self.hip.close()

def run(a,result):
    snapshot=criterion_snapshot(a.criterion_snapshot,a.gpu_module_dir is not None)
    info=json.loads(a.inventory.read_text());proof=json.loads(a.r1.read_text());m=info['metadata'];source=info['source']
    if (source['revision']!=PIN or source['published_sha256']!=MODEL_SHA or
        source['published_file_bytes']!=MODEL_BYTES or a.model.stat().st_size!=MODEL_BYTES or
        m['general.architecture']!='qwen35' or m['qwen35.block_count']!=64 or
        m['qwen35.embedding_length']!=5120 or m['qwen35.ssm.time_step_rank']!=48):
        raise ValueError('fixture requires the exact published plain Bonsai27B artifact')
    if (proof['status']!='pass' or not any(s.get('sha256')==MODEL_SHA and s.get('verified') is True for s in proof['sources']) or
        any(proof[k] for k in ('trit_mismatches','scale_bit_mismatches','c_oracle_mismatches','mlx_mismatches','repack_mismatches'))):
        raise ValueError('complete exact R1 prerequisite missing or failed')
    with a.model.open('rb') as f:header=f.read(info['data_offset'])
    if hashlib.sha256(header).hexdigest()!=info['header_sha256']:raise ValueError('actual header differs from pinned inventory')
    widths=m['prism.hadamard.sign_widths'];all_signs=np.asarray(m['prism.hadamard.sign_values'],dtype=np.float32)
    if (m['prism.hadamard.block_size']!=1024 or m['prism.hadamard.sign_mode']!='explicit' or
        widths!=[5120,6144,17408] or len(all_signs)!=sum(widths) or not np.isin(all_signs,[-1,1]).all()):
        raise ValueError('published basis metadata differs')
    signs=all_signs[:5120].copy();tensors={t['name']:t for t in info['tensors']};verified={t['name']:t for t in proof['tensors']}
    layers=[i for i in range(64) if (i+1)%m['qwen35.full_attention_interval']]
    if len(layers)!=48:raise ValueError('unexpected recurrent schedule')
    result.update(criterion_snapshot=snapshot,source=dict(source,whole_file_identity='inherited from complete R1; actual selected bytes reverified'),
                  inventory_sha256=sha(a.inventory),r1_sha256=sha(a.r1),header_sha256=info['header_sha256'],
                  signs_f32_sha256=hashlib.sha256(signs.tobytes()).hexdigest(),numpy_version=np.__version__,
                  verifier_sha256=sha(Path(__file__)),fwht_oracle_sha256=sha(ROOT/'references/fwht.py'),
                  cpu_layers=layers,gpu_layers=list(GPU_LAYERS) if a.gpu_module_dir else [],imports=[])
    gpu=GateGpu(a.gpu_module_dir) if a.gpu_module_dir else None
    if gpu:result['gpu_module']=gpu.record
    try:
        with a.model.open('rb') as f:
            for layer in layers:
                weights={}
                for stem,shape in [('attn_norm.weight',(5120,)),('ssm_alpha.weight',(48,5120)),('ssm_beta.weight',(48,5120))]:
                    name=f'blk.{layer}.{stem}';t=tensors[name]
                    if t['codec']!='F32' or tuple(reversed(t['dims']))!=shape:raise ValueError('published gate/norm type or shape differs')
                    if name in m['prism.hadamard.weight_names']:raise ValueError('alpha/beta/norm unexpectedly marked folded PTQ')
                    f.seek(t['absolute_offset']);raw=f.read(t['bytes']);digest=hashlib.sha256(raw).hexdigest()
                    if len(raw)!=t['bytes'] or digest!=verified[name].get('sha256'):raise ValueError('selected tensor differs from complete R1: '+name)
                    weights[stem]=np.frombuffer(raw,dtype='<f4').copy().reshape(shape)
                    if not np.isfinite(weights[stem]).all():raise ValueError('nonfinite published F32 tensor')
                    result['imports'].append(dict(name=name,codec='F32',source_sha256=digest,bytes=len(raw),row_order='published tiled; no row permutation in this gate-only slice'))
                normalizer=weights['attn_norm.weight'];eps=float(m['qwen35.attention.layer_norm_rms_epsilon'])
                for label,x in fixtures(signs,normalizer,weights['ssm_alpha.weight'],weights['ssm_beta.weight']):
                    unsigned=norm(x,normalizer,eps);before=unsigned.tobytes();signed=unsigned*signs
                    rotated=transform_numpy(unsigned,signs,1024)
                    folded=norm(x,normalizer*signs,eps);refolded=norm(x,normalizer+np.float32(1),eps)
                    shared_bits=unsigned.tobytes()==before and bits_equal(folded,signed)
                    for gate in ('ssm_alpha.weight','ssm_beta.weight'):
                        w=weights[gate];w64=w.astype(np.float64);expected=w64@unsigned.astype(np.float64)
                        actual=w@unsigned;compensated=(w64*signs.astype(np.float64))@signed.astype(np.float64)
                        row=dict(layer=layer,gate=gate,fixture=label,rows=48,columns=5120,
                                 fixture_input_sha256=hashlib.sha256(x.tobytes()).hexdigest(),
                                 unsigned_norm_sha256=hashlib.sha256(unsigned.tobytes()).hexdigest(),
                                 expected_f64_sha256=hashlib.sha256(expected.tobytes()).hexdigest(),
                                 cpu_f32_nmse=nmse(actual,expected),input_basis_bits_exact=shared_bits,
                                 np64_compensated_fold_bits_exact=bits_equal(expected,compensated),negative_controls={})
                        passed=row['cpu_f32_nmse']<=1e-7 and shared_bits and row['np64_compensated_fold_bits_exact']
                        if label=='zero':
                            row['zero_output_bits_exact']=not np.any(actual.view(np.uint32))
                            passed=passed and row['zero_output_bits_exact']
                        wrongs={'wrong_signed_input':signed,'wrong_rotated_input':rotated,
                                'wrong_sign_folded_norm':folded,'wrong_refolded_1_plus_w_norm':refolded}
                        canonical_gpu=None
                        if gpu and layer in GPU_LAYERS:
                            canonical_gpu=gpu.project(w,unsigned);restored_gpu=gpu.project(w*signs,signed)
                            row.update(gpu_nmse=nmse(canonical_gpu,expected),gpu_compensated_fold_bits_exact=bits_equal(canonical_gpu,restored_gpu))
                            passed=passed and row['gpu_nmse']<=1e-7 and row['gpu_compensated_fold_bits_exact']
                            if label=='zero':
                                row['gpu_zero_output_bits_exact']=not np.any(canonical_gpu.view(np.uint32));passed=passed and row['gpu_zero_output_bits_exact']
                        for name,value in wrongs.items():
                            wrong=w64@value.astype(np.float64);error=nmse(wrong,expected)
                            negative=dict(nmse_vs_canonical=error,required_detection=label!='zero',detected=error>=1e-3,
                                          input_sha256=hashlib.sha256(value.tobytes()).hexdigest())
                            if label!='zero':passed=passed and negative['detected']
                            if canonical_gpu is not None:
                                bad_gpu=gpu.project(w,value);negative['gpu_nmse_vs_its_np64']=nmse(bad_gpu,wrong)
                                negative['gpu_nmse_vs_canonical']=nmse(bad_gpu,expected)
                                passed=passed and negative['gpu_nmse_vs_its_np64']<=1e-7
                                if label!='zero':passed=passed and negative['gpu_nmse_vs_canonical']>=1e-3
                            row['negative_controls'][name]=negative
                        row['pass_gate']=bool(passed);result['cases'].append(row)
                a.output.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
                print(json.dumps(dict(layer=layer,cases=len(result['cases']),failed=sum(not q['pass_gate'] for q in result['cases']))),flush=True)
    finally:
        if gpu:gpu.close()
    result['status']='pass' if all(q['pass_gate'] for q in result['cases']) and len(result['cases'])==48*6*2 else 'fail'
    result['summary']=dict(cases=len(result['cases']),failures=sum(not q['pass_gate'] for q in result['cases']),
                          gpu_cases=sum('gpu_nmse' in q for q in result['cases']),tensor_imports=len(result['imports']))
    return 0 if result['status']=='pass' else 10

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--model',type=Path,required=True)
    p.add_argument('--inventory',type=Path,default=ROOT/'packages/inventories/bonsai-27b.json')
    p.add_argument('--r1',type=Path,default=ROOT/'qualification/evidence/ptq/r1-bonsai-27b.json')
    p.add_argument('--criterion-snapshot',type=Path,required=True)
    p.add_argument('--gpu-module-dir',type=Path)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    if socket.gethostname()!='strix-coordinator':p.error('run this actual-weight fixture on Strix only')
    if a.output.exists():p.error('refusing to overwrite a prior formal result')
    a.output.parent.mkdir(parents=True,exist_ok=True)
    result=dict(schema_version=1,gate='B1-R10-actual-27b-alpha-beta',status='running',
                evidence_location='Strix-cpu-plus-gfx1151-wave64' if a.gpu_module_dir else 'Strix-cpu',
                criteria=CRITERIA,console_qualified=False,published_weights_modified=False,
                scope='actual F32 gate-basis slice only; no full-block/model/state/performance proof',cases=[])
    a.output.write_text(json.dumps(result,indent=2)+'\n')
    try:code=run(a,result)
    except Exception as error:
        result.update(status='infrastructure_error',error=str(error));code=20
        print(str(error),file=sys.stderr)
    finally:a.output.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    return code

if __name__=='__main__':raise SystemExit(main())
