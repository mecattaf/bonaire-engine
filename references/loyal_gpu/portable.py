"""Run the native BNE schedule as HIP source equivalents on Strix.
Only symbolic calls and logical buffers are used. No console code is executed.
"""
import argparse
import ctypes as c
import json
import os
from pathlib import Path
import subprocess
import tempfile

import numpy as np

from engines.loyal.plan import REVISION, SLOT
from engines.loyal.prepare import verify
from references.loyal_gpu.device import Device, ROOT, digest
from references.loyal_gpu.step import Graph, MODULES
from references.loyal_trace import Dense

P, U, L = c.c_void_p, c.c_uint32, c.c_uint64
SEND = c.CFUNCTYPE(c.c_int, c.c_char_p, U, U, U, c.POINTER(U), c.POINTER(L))
DRAIN = c.CFUNCTYPE(c.c_int)


def build():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)/'portable.so'
        src = ROOT/'engines/loyal'
        objs = ['common/hash','device/runtime','device/mock','device/pm4','engines/common/engine',
                'diag/pkrn','references/loyal_gpu/portable']
        objs += ['engines/loyal/'+p for p in ('index','bank','cache','readers','storage/storage',
                 'storage/records','bonaire/host','bonaire/graph','bonaire/bindings')]
        includes = [src, src/'storage',src/'bonaire',*(ROOT/d for d in ('common','diag','device','engines/common'))]
        subprocess.run([os.environ.get('BONAIRE_LOYAL_CLANG','clang'),'-O3','-march=btver2',
                        '-ffp-contract=off','-fPIC','-fvisibility=hidden','-ffunction-sections',
                        '-fdata-sections','-Wl,--gc-sections','-Wl,-z,defs','-shared',
                        '-std=c11','-Wall','-Wextra','-Werror','-pthread',
                        *['-I'+str(p) for p in includes],*[str(ROOT/(p+'.c')) for p in objs],
                        '-lm','-o',str(path)],check=True)
        lib = c.CDLL(str(path))
    lib.portable_age32.argtypes = [P]
    lib.portable_counts.argtypes = [P,P]
    lib.portable_bytes.argtypes = [U,U]
    lib.portable_bytes.restype = L
    lib.portable_open.argtypes = [c.c_char_p,c.c_char_p,P,P,U,P,L,P,P,SEND,DRAIN]
    lib.portable_open.restype = P
    lib.portable_close.argtypes = [P]
    lib.portable_step.argtypes = [P,U,U,P,P,P]
    return lib


class Native:
    def __init__(self, dev, source, cache, slots=1958, host=3400):
        self.lib = build()
        self.dev = dev
        self.alloc = {}
        self.problem = None
        self.handle = None
        self.sent = self.waits = 0
        self.counters = np.zeros(2,dtype='<u8')
        self.send = SEND(self.dispatch)
        self.wait = DRAIN(self.sync)
        self.host = np.empty(host*SLOT,dtype='u1')
        try:
            for name, file in {**MODULES, 'loyal-graph-index':'index.cl'}.items():
                dev.load(name,file)
            self.sizes = {i:self.lib.portable_bytes(i,slots) for i in range(1,9)}
            contents = {1:source/'shared.safetensors',2:source/'small.safetensors',3:cache/'emb/head.bin'}
            if digest(contents[3]) != 'a6db948ba7cb1d5dccaba63ca3efbef44b07e0ecb86dad3c565a6e5acc0ebd92':
                raise ValueError('head integrity')
            self.buffers = {}
            small = np.memmap(contents[2],'<u1','r')
            for i,size in self.sizes.items():
                if i in (4,7,8):
                    cpu, gpu = P(), P()
                    dev.hip.call('hipHostMalloc',c.byref(cpu),L(size),U(0x40000002))
                    self.alloc[i] = cpu
                    dev.hip.call('hipHostGetDevicePointer',c.byref(gpu),cpu,U(0))
                    self.buffers[i] = gpu.value
                else:
                    data = np.memmap(contents[i],'<u1','r') if i in contents else None
                    self.buffers[i] = dev.buffer(str(i),size,data).value
            self.handle = self.lib.portable_open(bytes(ROOT/'kernels'),bytes(cache),small.ctypes.data,
                self.alloc[4],slots,self.host.ctypes.data,self.host.nbytes,self.alloc[8],self.alloc[7],
                self.send,self.wait)
            if not self.handle:
                raise RuntimeError('native host failed to initialize')
        except Exception:
            self.close()
            raise

    def age32(self):
        if self.lib.portable_age32(self.handle):
            raise RuntimeError('invalid cache mode transition')

    def transfers(self):
        counters = np.empty(6, dtype='<u8')
        if self.lib.portable_counts(self.handle, counters.ctypes.data):
            raise RuntimeError('streaming counters unavailable')
        fields = ['routes', 'file', 'gpu_hit', 'host_hit', 'gpu_writes', 'gpu_reads']
        return dict(zip(fields, map(int, counters), strict=True))

    def close(self):
        self.dev.sync()
        if self.handle and self.lib.portable_close(self.handle):
            raise RuntimeError('native cleanup failed')
        self.handle = None
        for ptr in self.alloc.values():
            self.dev.hip.call('hipHostFree',ptr)
        self.alloc.clear()

    def dispatch(self, op, groups, threads, count, ids, offsets):
        try:
            name = op.decode()
            if self.dev.functions[name][1] != threads:
                raise ValueError('wrong module geometry')
            args = []
            for j in range(count):
                i, off = ids[j], offsets[j]
                if i and off >= self.sizes[i]:
                    raise ValueError('out of range')
                args.append(P(self.buffers[i]+off) if i else off)
            self.dev.launch(name,groups,*args)
            self.sent += 1
            return 0
        except BaseException as e:
            self.problem = e
            return 1

    def sync(self):
        try:
            self.dev.sync()
            self.waits += 1
            return 0
        except BaseException as e:
            self.problem = e
            return 1

    def step(self,position,token,head=True):
        routes = np.empty((40,8),dtype='<u4')
        scores = np.empty(248320,dtype='<f4') if head else None
        rc = self.lib.portable_step(self.handle,position,token,routes.ctypes.data,
                scores.ctypes.data if head else None,self.counters.ctypes.data)
        if self.problem:
            raise self.problem
        if rc or (head and not np.isfinite(scores).all()):
            raise ValueError(f'native schedule failed at {position}, {self.sent} calls')
        return routes,scores


def compare(source,cache,modules,tokens,extra):
    if not tokens or extra<0 or len(tokens)+extra>16384 or any(type(x)!=int or not 0<=x<248320 for x in tokens):
        raise ValueError('invalid token sequence')
    checked = verify(source)
    dev = Device(modules,None)
    ref = Device(modules,Dense(source))
    native = graph = None
    try:
        native = Native(dev,source,cache)
        graph = Graph(ref,cache/'bank',cache/'pages',1958,3400,4,indexed=True)
        errors = []
        generated = []
        same = sets = picks = top5 = 0
        for i in range(len(tokens)+extra):
            tok = tokens[i] if i<len(tokens) else int(order[0])
            if i>=len(tokens):
                generated.append(tok)
            got,scores = native.step(i,tok)
            expected,logits,_,_ = graph.append(tok)
            order = np.argsort(-scores)[:5]
            other = np.argsort(-logits)[:5]
            same += int((got==expected).sum())
            sets += int((np.sort(got)==np.sort(expected)).all(axis=1).sum())
            top5 += int(np.array_equal(order,other))
            picks += int(order[0]==other[0])
            errors.append(float(np.linalg.norm(scores-logits)/np.linalg.norm(logits)))
        return dict(revision=REVISION,verified=checked,device=dev.hip.name,steps=len(errors),
            generated=generated,ordered_expert_ids=same,expert_sets=sets,top1=picks,ordered_top5=top5,
            max_relative_l2=max(errors),logits_compared=248320*len(errors),calls=native.sent,
            waits=native.waits,expert_bytes=int(native.counters[0]),engram_bytes=int(native.counters[1]),
            modules=dev.hashes,console_qualified=False,
            scope='BNE portable schedule vs independent HIP graph, same gfx1151 kernels. No PM4 or gfx704 execution.')
    finally:
        if native:
            native.close()
        if graph:
            graph.close()
        dev.close()
        ref.close()


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('source','cache','modules','tokens'):
        p.add_argument(name,type=Path)
    p.add_argument('--extra',type=int,default=0)
    a = p.parse_args()
    print(json.dumps(compare(a.source,a.cache,a.modules,json.loads(a.tokens.read_text()),a.extra),indent=2))
