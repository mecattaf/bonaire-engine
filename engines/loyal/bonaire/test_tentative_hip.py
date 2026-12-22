# SPDX-License-Identifier: GPL-3.0-only
"""Strix alone. Execute full Pups paths with speculative updates, accept and reject."""
import argparse
import ctypes as c
import hashlib
import json
from pathlib import Path

import numpy as np

from engines.loyal.prepare import verify
from engines.loyal.plan import REVISION
from references.loyal_gpu.device import Device, digest
from references.loyal_gpu.step import Graph
from references.loyal_trace import Dense

# Fixed inputs replay positions without conditioning the next ID on model output.
TOKENS = [292,271,727,1822,4406,198,262,264,1513,422,348,655,13]
RAW = 8192*4


class Probe(Device):
    armed = False

    def begin(self):
        if self.armed:
            raise ValueError('nested probe')
        self.armed = True
        self.conv = []
        self.delta = []
        # Poison stale journal entries before every attempt.
        self.journal = self.write('journal',np.full(2006528//4,np.nan,np.float32))

    def ptr(self, offset):
        return c.c_void_p(self.journal.value + offset)

    def launch(self, name, groups, *args):
        if self.armed and name == 'loyal_conv':
            x,w,ring,slot = args
            if len(self.conv)>=31 or not 0<=slot<9:
                raise ValueError('ring bounds')
            raw = self.ptr(len(self.conv)*RAW)
            super().launch('loyal_conv_probe',groups,x,w,ring,raw,slot)
            self.conv.append((raw,c.c_void_p(ring.value + RAW*slot)))
        elif self.armed and name == 'loyal_delta_step':
            index = len(self.delta)
            if index>=30:
                raise ValueError('state bounds')
            saved = self.ptr((31+index)*RAW)
            sp = self.ptr(61*RAW + index*64*4)
            super().launch('loyal_delta_probe',groups,*args,saved,sp)
            self.delta.append((saved,sp,*args[2:]))
        else:
            super().launch(name,groups,*args)

    def resolve(self,accept):
        if not self.armed or len(self.conv)!=31 or len(self.delta)!=30:
            raise ValueError('incomplete journal')
        self.armed = False
        if not np.isfinite(self.read('journal')).all():
            raise ValueError('missing or nonfinite journal entry')
        if accept:
            for args in self.conv:
                self.launch('loyal_conv_commit',32,*args)
            for args in self.delta:
                self.launch('loyal_delta_step',4096,*args)
            self.sync()


def recurrent(d):
    # State and causal convolution rings only. Deliberately exclude KV past the frontier.
    code = hashlib.sha256()
    n = 0
    for name in sorted(k for k in d.buffers if isinstance(k,str) and k.endswith(('.state','.history'))):
        data = d.read(name)
        n += data.nbytes
        code.update(data.tobytes())
    if n != 66158592:
        raise ValueError(f'wrong state coverage {n}')
    return code.hexdigest()


def append(g,token):
    routes,logits,hidden,routers = g.append(token,capture=True)
    if routes.shape != (40,8) or len(hidden)!=40 or len(routers)!=40 or logits.shape!=(248320,):
        raise ValueError('partial step')
    def sig(x): return hashlib.sha256(np.asarray(x).tobytes()).hexdigest()
    return dict(routes=sig(routes),logits=sig(logits),hidden=sig(hidden),routers=sig(routers))


def run(args,tentative):
    d = Probe(args.lab,Dense(args.root/'source'))
    g = None
    rows = []
    try:
        g = Graph(d,args.root/'bank',args.root/'pages',512,512,indexed=True)
        if tentative:
            d.load('loyal-tentative','tentative.cl')
        for pos,token in enumerate(TOKENS):
            if tentative and pos:
                before = recurrent(d)
                if pos in (2,3,7,9,10,11):
                    history = list(g.history)
                    snap = {k:bytes(state) for k,(state,_,_) in g.index.by_layer.items()}
                    if len(snap)!=10:
                        raise ValueError('incomplete host index')
                    d.begin()
                    append(g,(token+1234)%248320)
                    d.resolve(False)
                    if before!=recurrent(d):
                        raise ValueError('rejection mutated recurrent state')
                    # The lab restores its own Python index, independently of the C host.
                    for k,(state,_,_) in g.index.by_layer.items():
                        c.memmove(c.byref(state),snap[k],len(snap[k]))
                    g.pos = pos
                    g.history = history
                d.begin()
                row = append(g,token)
                if before!=recurrent(d):
                    raise ValueError('probe mutated recurrent state')
                d.resolve(True)
            else:
                row = append(g,token)
            row['recurrent'] = recurrent(d)
            rows.append(row)
        return rows,d.hip.name,d.hashes
    finally:
        if g is not None: g.close()
        d.close()


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    p.add_argument('lab',type=Path)
    args = p.parse_args()
    verify(args.root/'source')
    expected,device,mods = run(args,False)
    got,device2,mods2 = run(args,True)
    if device!=device2 or any(mods2[k]!=v for k,v in mods.items()):
        raise ValueError('device or base modules changed')
    if got!=expected:
        raise ValueError([(i,k) for i,(a,b) in enumerate(zip(got,expected,strict=True)) for k in a if a[k]!=b[k]])
    print(json.dumps(dict(device=device,revision=REVISION,modules=mods2,
        test_sha256=digest(Path(__file__)),tokens=TOKENS,results=got,
        scope='Strix indexed HIP, fixed IDs, complete graph at each position. Independent Python host rollback.',
        full_logits_exact=True,recurrent_exact=True,rejected=6,accepted=12,console_qualified=False),indent=2))
