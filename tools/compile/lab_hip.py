#!/usr/bin/env python3
"""Small HIP module correctness lab. No hand-built PM4 or service mutation.

Run inside runtime-test --allow-gpu on strix-coordinator. Synthetic PTQ inputs
qualify the source algorithm; the resulting RDNA ISA is not Bonaire execution.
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

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from references.ptq_codec import decode_numpy,repack_numpy
from references.fwht import transform
from references.kquant_codec import decode as decode_kquant

HIP='/nix/store/v3d00ng6wksn9ygxzbbn1nshxbnsxfq5-clr-7.2.3/lib/libamdhip64.so'


def resolve_hip_library(path=None):
    """Honor the declared lab environment before historical caller defaults.

    An explicit missing override is an error. There is no loader search or
    installation fallback; the old receipt path works only while it exists.
    """
    selected = os.environ.get('BONAIRE_HIP_LIBRARY')
    if selected is None:
        selected = HIP if path is None else path
    candidate = Path(selected).expanduser()
    if not candidate.is_file():
        raise RuntimeError('HIP library is missing: ' + str(candidate) +
                           '; enter the pinned gpuLab shell or set BONAIRE_HIP_LIBRARY')
    return candidate.resolve()


class Hip:
    def __init__(self,path=None):
        self.library_path=resolve_hip_library(path)
        self.api=c.CDLL(str(self.library_path))
        self.api.hipGetErrorString.restype=c.c_char_p
        signatures={
            'hipGetDeviceCount':[c.POINTER(c.c_int)],'hipSetDevice':[c.c_int],
            'hipDeviceGetName':[c.c_char_p,c.c_int,c.c_int],
            'hipMalloc':[c.POINTER(c.c_void_p),c.c_size_t],
            'hipFree':[c.c_void_p],
            'hipMemcpy':[c.c_void_p,c.c_void_p,c.c_size_t,c.c_int],
            'hipModuleLoad':[c.POINTER(c.c_void_p),c.c_char_p],
            'hipModuleUnload':[c.c_void_p],
            'hipModuleGetFunction':[c.POINTER(c.c_void_p),c.c_void_p,c.c_char_p],
            'hipModuleLaunchKernel':[c.c_void_p,*([c.c_uint]*7),c.c_void_p,c.POINTER(c.c_void_p),c.POINTER(c.c_void_p)],
            'hipStreamCreate':[c.POINTER(c.c_void_p)],
            'hipStreamSynchronize':[c.c_void_p],'hipStreamDestroy':[c.c_void_p]}
        for name,args in signatures.items():
            getattr(self.api,name).argtypes=args
            getattr(self.api,name).restype=c.c_int
        count=c.c_int()
        self.call('hipGetDeviceCount',c.byref(count))
        if count.value!=1:raise RuntimeError('lab requires exactly one selected GPU')
        self.call('hipSetDevice',0)
        name=c.create_string_buffer(256)
        self.call('hipDeviceGetName',name,256,0)
        self.name=name.value.decode()
        self.buffers=[]
        self.module=c.c_void_p();self.stream=c.c_void_p()
        self.call('hipStreamCreate',c.byref(self.stream))

    def call(self,name,*args):
        result=getattr(self.api,name)(*args)
        if result:
            message=self.api.hipGetErrorString(result)
            raise RuntimeError(f'{name}: HIP {result}: {message.decode() if message else "unknown"}')

    def load(self,path):
        self.call('hipModuleLoad',c.byref(self.module),os.fsencode(path))

    def buffer(self,array):
        p=c.c_void_p()
        self.call('hipMalloc',c.byref(p),array.nbytes)
        self.buffers.append(p)
        self.call('hipMemcpy',p,array.ctypes.data,array.nbytes,1)
        return p

    def read(self,p,array):
        self.call('hipMemcpy',array.ctypes.data,p,array.nbytes,2)

    def launch(self,name,groups,local,args):
        f=c.c_void_p()
        self.call('hipModuleGetFunction',c.byref(f),self.module,name.encode())
        params=(c.c_void_p*len(args))(*[c.cast(c.byref(arg),c.c_void_p) for arg in args])
        self.call('hipModuleLaunchKernel',f,groups,1,1,local,1,1,0,self.stream,params,None)
        self.call('hipStreamSynchronize',self.stream)

    def release_buffers(self):
        for p in reversed(self.buffers):self.call('hipFree',p)
        self.buffers=[]

    def close(self):
        self.release_buffers()
        if self.module.value:self.call('hipModuleUnload',self.module)
        self.call('hipStreamDestroy',self.stream)


def make_z(x):
    z=x.copy()
    for begin,width,levels in ((0,16,5),(80,8,5),(120,2,4)):
        for level in range(levels-1):
            offset=begin+level*width
            z[:,offset:offset+width]=x[:,offset:offset+width]-np.float32(3)*x[:,offset+width:offset+2*width]
    return z


def ptq_case(hip,rows,columns,metadata,scale_bits=0x3400,raw_input=None):
    rng=np.random.default_rng(rows+columns)
    nb=columns//128
    if raw_input is None:
        raw=rng.integers(0,256,(rows*nb,28),dtype=np.uint8)
        raw[:,26]=scale_bits&255;raw[:,27]=scale_bits>>8
    else:
        raw=np.frombuffer(raw_input,dtype=np.uint8).reshape(rows*nb,28)
    x=rng.uniform(-1,1,(nb,128)).astype(np.float32)
    z=make_z(x)
    xsum=x.sum(axis=1,dtype=np.float32)
    expected=np.empty(rows,dtype=np.float64)
    expected_parts=np.empty((nb,rows),dtype=np.float64)
    for row in range(0,rows,64):
        codes,d=decode_numpy(raw[row*nb:(row+64)*nb].tobytes())
        weights=(codes.astype(np.int16)-1).astype(np.float64)*d.view('<f2').astype(np.float64)[:,None]
        products=(weights.reshape(64,nb,128)*x.astype(np.float64)).sum(axis=2)
        expected[row:row+64]=products.sum(axis=1)
        expected_parts[:,row:row+64]=products.T
    packed=np.frombuffer(repack_numpy(raw.tobytes(),rows,columns),dtype=np.uint8).copy()
    w=hip.buffer(packed);a=hip.buffer(x);zs=hip.buffer(z);sums=hip.buffer(xsum)
    out=np.zeros(rows,dtype=np.float32);o=hip.buffer(out)
    part=np.zeros((nb,rows),dtype=np.float32);p=hip.buffer(part)
    cases=[]
    for name,act,output,groups,reference in (
        ('ta_mv',a,o,rows//64,expected),('ta2_mv',zs,o,rows//64,expected),
        ('tb_mv',a,p,nb,expected_parts)):
        record=metadata['kernels'][name]
        if record['local_dims']!=[256,1,1] or record['wavefront_size']!=64:
            raise ValueError('lab kernel dimensions/wave contract differs')
        args=[w,act,sums,output,c.c_uint(nb)]
        if name=='tb_mv':args.append(c.c_uint(rows//64))
        hip.launch(name,groups,256,args)
        actual=out if name!='tb_mv' else part
        hip.read(output,actual)
        delta=actual.astype(np.float64)-reference
        nmse=float(np.sum(delta*delta)/max(np.sum(reference*reference),1e-30))
        cases.append(dict(kernel=name,rows=rows,columns=columns,scale_bits=scale_bits if raw_input is None else None,nmse=nmse,
                          max_abs_error=float(np.max(np.abs(delta))),pass_gate=nmse<=1e-7))
    hip.release_buffers()
    return cases


def basic_cases(hip,metadata):
    cases=[]
    for n in (1024,4096):
        rng=np.random.default_rng(n)
        signs=rng.choice([-1,1],n).astype(np.float32)
        fixtures=[np.zeros(n,dtype=np.float32),np.eye(1,n,17,dtype=np.float32).reshape(-1),
                  rng.standard_normal(n).astype(np.float32)]
        for fi,x in enumerate(fixtures):
            a=hip.buffer(x);s=hip.buffer(signs)
            for inverse in (False,True):
                name=('ifwht_' if inverse else 'fwht_')+str(n)
                out=np.full(n,np.nan,dtype=np.float32);o=hip.buffer(out)
                hip.launch(name,1,256,[a,s,o,c.c_uint(n)])
                hip.read(o,out)
                expected=np.array(transform(x.tolist(),signs.tolist(),inverse=inverse),dtype=np.float32)
                mismatches=int(np.count_nonzero(out.view(np.uint32)!=expected.view(np.uint32)))
                cases.append(dict(kernel=name,fixture=fi,block=n,bit_mismatches=mismatches,
                                  pass_gate=mismatches==0))
            hip.release_buffers()
    for rows,columns in ((32,4096),(48,5120)):
        rng=np.random.default_rng(rows+columns)
        w=rng.standard_normal((rows,columns)).astype(np.float32)
        x=rng.standard_normal(columns).astype(np.float32)
        out=np.full(rows,np.nan,dtype=np.float32)
        a=hip.buffer(w);b=hip.buffer(x);o=hip.buffer(out)
        hip.launch('f32_gate',rows,64,[a,b,o,c.c_uint(rows),c.c_uint(columns)])
        hip.read(o,out)
        expected=w.astype(np.float64)@x.astype(np.float64)
        delta=out.astype(np.float64)-expected
        nmse=float(np.sum(delta*delta)/max(np.sum(expected*expected),1e-30))
        cases.append(dict(kernel='f32_gate',rows=rows,columns=columns,nmse=nmse,
                          max_abs_error=float(np.max(np.abs(delta))),pass_gate=nmse<=1e-7))
        hip.release_buffers()
    return cases


def diagnostic_cases(hip):
    cases=[]
    for n in (1,255,256,257,16387,262147):
        rng=np.random.default_rng(n)
        original=rng.integers(0,1<<32,n+16,dtype=np.uint32)
        actual=original.copy();data=hip.buffer(actual)
        salt=np.uint32(0x1234abcd)
        hip.launch('xor_u32',(n+255)//256,256,[data,c.c_uint(n),c.c_uint(int(salt))])
        hip.read(data,actual)
        expected=original.copy()
        expected[:n]^=salt+np.arange(n,dtype=np.uint32)*np.uint32(0x9e3779b9)
        cases.append(dict(kernel='xor_u32',elements=n,
                          output_mismatches=int(np.count_nonzero(actual[:n]!=expected[:n])),
                          tail_mismatches=int(np.count_nonzero(actual[n:]!=original[n:])),
                          pass_gate=bool(np.array_equal(actual,expected))))
        hip.release_buffers()
        data=hip.buffer(original)
        sums=np.full(144,0xdecafbad,dtype=np.uint32)
        output=hip.buffer(sums)
        hip.launch('checksum_u32',64,256,[data,output,c.c_uint(n)])
        hip.read(output,sums)
        sum_expected=int(original[:n].astype(np.uint64).sum())&0xffffffff
        index=np.arange(n,dtype=np.uint32)
        mixed=original[:n]^(index*np.uint32(0x85ebca6b))
        mixed^=mixed>>16;mixed*=np.uint32(0x7feb352d);mixed^=mixed>>15
        mixed*=np.uint32(0x846ca68b);mixed^=mixed>>16
        sum_expected=int(mixed.astype(np.uint64).sum())&0xffffffff
        shift=index&np.uint32(31)
        rotated=(mixed<<shift)|(mixed>>((np.uint32(32)-shift)&np.uint32(31)))
        xor_expected=int(np.bitwise_xor.reduce(rotated))
        sum_actual=int(sums[:128:2].astype(np.uint64).sum())&0xffffffff
        xor_actual=int(np.bitwise_xor.reduce(sums[1:128:2]))
        tail=int(np.count_nonzero(sums[128:]!=np.uint32(0xdecafbad)))
        zero_rejected=(sum_expected,xor_expected)!=(0,0)
        cases.append(dict(kernel='checksum_u32',algorithm='mix-sum32-xor32-v1',elements=n,groups=64,output_bytes=512,
                          sum_matches=sum_actual==sum_expected,xor_matches=xor_actual==xor_expected,
                          tail_mismatches=tail,constant_zero_rejected=zero_rejected,
                          pass_gate=sum_actual==sum_expected and xor_actual==xor_expected and tail==0 and zero_rejected))
        hip.release_buffers()
    return cases


def kquant_cases(hip,real_shapes):
    cases=[]
    shapes=[(32,4096),(33,4096),(48,5120)]
    if real_shapes:shapes.extend([(4096,4096),(4096,12288)])
    for codec,symbol,size in [('Q4_K','q4k_mv',144),('Q6_K','q6k_mv',210)]:
        for rows,columns in shapes:
            rng=np.random.default_rng(rows+columns+size)
            nb=columns//256
            raw=rng.integers(0,256,(rows*nb,size),dtype=np.uint8)
            if codec=='Q4_K':raw[:,0]=0;raw[:,1]=0x24;raw[:,2]=0;raw[:,3]=0x20
            else:raw[:,208]=0;raw[:,209]=0x24
            x=rng.uniform(-1,1,columns).astype(np.float32)
            reference=np.empty(rows,dtype=np.float64)
            for row in range(0,rows,64):
                count=min(64,rows-row)
                values=decode_kquant(raw[row*nb:(row+count)*nb].tobytes(),codec).reshape(count,columns)
                reference[row:row+count]=values.astype(np.float64)@x.astype(np.float64)
            out=np.full(rows+16,np.nan,dtype=np.float32)
            w=hip.buffer(raw);a=hip.buffer(x);o=hip.buffer(out)
            hip.launch(symbol,rows+1,64,[w,a,o,c.c_uint(rows),c.c_uint(columns)])
            hip.read(o,out)
            delta=out[:rows].astype(np.float64)-reference
            nmse=float(np.sum(delta*delta)/max(np.sum(reference*reference),1e-30))
            untouched=bool(np.isnan(out[rows:]).all())
            cases.append(dict(kernel=symbol,codec=codec,rows=rows,columns=columns,nmse=nmse,
                              tail_guard_unchanged=untouched,pass_gate=nmse<=1e-7 and untouched))
            hip.release_buffers()
    return cases


def attention_cases(hip,real_shapes):
    cases=[]
    for ratio in (4,6):
        specifications=[(n,'random') for n in ([1,64,129,4097,16384] if real_shapes else [1,64])]
        specifications.append((64,'fp16-subnormal'))
        for sequence,dataset in specifications:
            kv_heads=4;q_heads=kv_heads*ratio;part_length=128;parts=(sequence+127)//128
            rng=np.random.default_rng(sequence+ratio)
            q=rng.standard_normal((q_heads,256)).astype(np.float32)
            k=rng.standard_normal((sequence,kv_heads,256)).astype(np.float16)
            v=rng.standard_normal((sequence,kv_heads,256)).astype(np.float16)
            if dataset=='fp16-subnormal':
                k=rng.integers(1,1024,k.shape,dtype=np.uint16).view(np.float16)
                v=rng.integers(1,1024,v.shape,dtype=np.uint16).view(np.float16)
            expected=np.empty((q_heads,256),dtype=np.float64)
            for h in range(q_heads):
                scores=(k[:,h//ratio,:].astype(np.float64)@q[h].astype(np.float64))*0.0625
                weights=np.exp(scores-scores.max());weights/=weights.sum()
                expected[h]=weights@v[:,h//ratio,:].astype(np.float64)
            partial=np.full((parts,q_heads,256),np.nan,dtype=np.float32)
            stats=np.full((parts,q_heads,2),np.nan,dtype=np.float32)
            out=np.full((q_heads,256),np.nan,dtype=np.float32)
            a=hip.buffer(q);b=hip.buffer(k);cv=hip.buffer(v);p=hip.buffer(partial);s=hip.buffer(stats);o=hip.buffer(out)
            hip.launch('attn_part_f16_r'+str(ratio),kv_heads*parts,256,
                       [a,b,cv,p,s,c.c_uint(sequence),c.c_uint(kv_heads),c.c_uint(part_length)])
            hip.launch('attn_merge_f16',q_heads,64,[p,s,o,c.c_uint(q_heads),c.c_uint(parts)])
            hip.read(o,out);hip.read(s,stats)
            delta=out.astype(np.float64)-expected
            nmse=float(np.sum(delta*delta)/max(np.sum(expected*expected),1e-30))
            finite=bool(np.isfinite(out).all() and np.isfinite(stats).all())
            per_head=[float(np.sum(delta[h]*delta[h])/max(np.sum(expected[h]*expected[h]),1e-30)) for h in range(q_heads)]
            subnormal_preserved=dataset!='fp16-subnormal' or bool((out>0).all())
            passed=finite and nmse<=1e-7 and all(error<=1e-7 for error in per_head) and subnormal_preserved
            cases.append(dict(kernel='attn_part_f16_r'+str(ratio),ratio=ratio,sequence=sequence,kv_heads=kv_heads,
                              components=['attn_part_f16_r'+str(ratio),'attn_merge_f16'],
                              query_heads=q_heads,parts=parts,kv_dtype='f16',dataset=dataset,
                              subnormal_preserved=subnormal_preserved,all_heads_written=finite,
                              nmse=nmse,per_head_nmse=per_head,pass_gate=passed))
            hip.release_buffers()
            if not passed:return cases
    return cases


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--module',type=Path,required=True)
    p.add_argument('--manifest',type=Path,required=True)
    p.add_argument('--hip-library',default=HIP)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--real-shapes',action='store_true')
    p.add_argument('--suite',choices=['ptq','basics','diagnostics','kquant','attention'],default='ptq')
    a=p.parse_args()
    if socket.gethostname()!='strix-coordinator':p.exit(30,'lab runs only on Strix\n')
    metadata=json.loads(a.manifest.read_text())
    if metadata['target']!='gfx1151' or metadata['wavefront_size']!=64:
        p.exit(20,'wrong lab target\n')
    if hashlib.sha256(a.module.read_bytes()).hexdigest()!=metadata['module_sha256']:
        p.exit(20,'lab module hash mismatch\n')
    result=dict(schema_version=1,gate={'ptq':'B3-R3','basics':'B3-R2/R3-basics','diagnostics':'A2-diagnostic-source-lab','kquant':'B3-R3-kquant','attention':'B3-R3-attention'}[a.suite],evidence_location='gfx1151-wave64-lab',
                input='synthetic deterministic, no model weights',criterion=dict(nmse_max=1e-7),
                source_sha256=metadata['source_sha256'],module_sha256=metadata['module_sha256'],cases=[],status='running')
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,indent=2)+'\n')
    hip=None
    try:
        hip=Hip(a.hip_library)
        result['device_name']=hip.name
        hip.load(a.module)
        if a.suite=='ptq':
            shapes=[(64,128),(512,4096)]
            if a.real_shapes:shapes.extend([(4096,4096),(12288,4096),(4096,12288)])
            for rows,columns in shapes:
                result['cases'].extend(ptq_case(hip,rows,columns,metadata))
                a.output.write_text(json.dumps(result,indent=2)+'\n')
            for bits in (1,0x3ff,0x400):
                result['cases'].extend(ptq_case(hip,64,128,metadata,scale_bits=bits))
        elif a.suite=='basics':
            result['cases'].extend(basic_cases(hip,metadata))
        elif a.suite=='diagnostics':
            result['cases'].extend(diagnostic_cases(hip))
        elif a.suite=='kquant':
            result['cases'].extend(kquant_cases(hip,a.real_shapes))
        else:
            result['cases'].extend(attention_cases(hip,a.real_shapes))
        result['status']='pass' if all(r['pass_gate'] for r in result['cases']) else 'fail'
    except (ValueError,OSError,RuntimeError) as exc:
        result['status']='infrastructure_error'
        result['error']=str(exc)
        raise
    finally:
        if hip is not None:hip.close()
        a.output.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))
    raise SystemExit(0 if result['status']=='pass' else 10)


if __name__=='__main__':
    try:main()
    except (ValueError,OSError,RuntimeError) as exc:
        print(f'lab_hip: {exc}',file=sys.stderr)
        raise SystemExit(20)
