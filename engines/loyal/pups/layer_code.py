# SPDX-License-Identifier: GPL-3.0-only
"""Replay the same repository question on increasingly long unpadded C++ prompts."""
from pathlib import Path
import argparse
import hashlib
import json
import platform
import re
import tempfile

import numpy as np
from references.loyal_memory.window import renderer
from references.loyal_memory.split_host import packed
from .layer_lab import sha, check, BINARY, LAYER, decode, counts, STOP, SLOT

REV = '6a6960e5dcb1b793ef0c052a0dc171349ddf695c'
FILES = {
    "experts.h": "92aae340716a7009c074e7c3e3060163da32fd2d6ce86d020f643e47d5b9d718",
    "graph.h": "b87a93f8fe9983c7c24f22cef720703581c7c36e45cf98ac1b0521eaf0380bca",
    "runtime.h": "05474eaf775d0aa69bde7faa960bef81a883f000bdb463dd6fb41b15f71dc57a",
    "weights.h": "4e7cfb96de7d0131f544c292bc0c03b3798df5b501021d6d9037e3830e4ac2f0",
    "trial.cpp": "aecbc3fcdd8538b6367ff39331f400dc85b66989a53fe670c98562560e0a9d48"
}
ASK = ('For the ExpertCache constructor in this revision, if mode is 1 and slots is 256, '
       'what is the initial value of protected_limit? Reply with only the decimal integer.')


def prepare(directory, source, out=None):
    encode, _ = renderer(source)
    parts = []
    for name, digest in FILES.items():
        check(sha(directory/name)==digest)
        parts.append('// '+name+'\n'+(directory/name).read_text())
    for count in (1, 3, 5):
        body = 'C++ source follows.\n\n'+'\n'.join(parts[:count])+'\n'+ASK
        ids = encode([dict(role='user',content=body)], [])
        check(0 < len(ids) <= 16320)
        with ((out or directory)/f'{count}.u32').open('xb') as f:
            f.write(packed(ids))
        print(count,len(ids))


def assess(root, name, size, n):
    path = root/f'{name}-{size}.jsonl'
    head, *events = map(json.loads,path.read_bytes().splitlines())
    width = 1
    if name=='layer':
        width = (n+63)//64
        check(head['layer_chunks']==width and head['extra_bytes']==(width*2+4)*1048576)
        head = events.pop(0)
    check(head['scope']=='Strix lab, synthetic telemetry' and head['slots']==2048 and
          head['context']==16384 and head['chunk']==64 and head['depth']==4 and head['policy']==2
          and not any(head[k] for k in ('direct','aio_overlap','excluded')))
    rows = events[1::2]
    sums = [r['scores_sha256'] for r in events[::2]]
    check(1 <= len(rows) <= 16 and len(events)==2*len(rows))
    check(all(re.fullmatch('[a-f0-9]{64}',s) for s in sums))
    ids = [r['top5'][0] for r in rows]
    check(not set(STOP).intersection(ids[:-1]) and (ids[-1] in STOP or len(ids)==16))
    ranks = path.with_suffix('.ranks')
    norm = decode(np.fromfile(ranks,dtype=np.uint8),n,width,len(ids)-1)
    distinct,groups,floor = counts(norm,n,width)
    for i,r in enumerate(rows):
        check(r['positions']==n+i and not r['console_qualified'] and
              r['unique_total']==distinct+i*320 and
              r['expert_bytes_total']==SLOT*(r['unique_total']-r['hits_total']))
    first,last = rows[0],rows[-1]
    fills = first['expert_bytes_total']//SLOT
    check(floor<=fills<=groups)
    return ids, dict(name=name,rank_sha256=hashlib.sha256(norm).hexdigest(),
                     raw_rank_sha256=sha(ranks),trial_sha256=sha(path),peak_kib=last['peak_kib'],
                     scores_sha256=hashlib.sha256(''.join(sums).encode()).hexdigest(),
                     expert_bytes=last['expert_bytes_total'],engram_bytes=last['engram_bytes_total'],
                     chunk_distinct=distinct,cold_floor=floor,prefill_fills=fills,
                     decode_fills=last['expert_bytes_total']//SLOT-fills)


def summary(root, source):
    check(platform.node()=='strix-coordinator')
    for name,pin in [('test-pups',BINARY),('test-layer',LAYER)]:
        check(sha(root/'../layer-build'/name)==pin)
    _,tok = renderer(source)
    result = []
    with tempfile.TemporaryDirectory() as tmp:
        prepare(root,source,Path(tmp))
        for size in (1,3,5):
            path = root/f'{size}.u32'
            n = path.stat().st_size//4
            check(sha(path)==sha(Path(tmp)/path.name))
            ids,a = assess(root,'pups',size,n)
            new,b = assess(root,'layer',size,n)
            check(ids==new and all(a[k]==b[k] for k in ('rank_sha256','scores_sha256',
                  'chunk_distinct','cold_floor','engram_bytes')))
            stopped = ids[-1] in STOP
            passed = stopped and tok.decode(ids[:-1],skip_special_tokens=False).strip()=='192'
            result.append(dict(files=size,prompt=n,prompt_sha256=sha(path),output=len(ids),
                               stopped=stopped,correct=passed,results=[a,b]))
    return dict(scope='Strix lab. One question at three lengths on repository code. No dispatch.',
                console_qualified=False,stock=BINARY,layer=LAYER,source_revision=REV,
                slots=2048,output_cap=16,cases=result)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path)
    parser.add_argument('source',type=Path)
    parser.add_argument('--report',type=Path)
    opt = parser.parse_args()
    if opt.report:
        report = summary(opt.directory,opt.source)
        with opt.report.open('x') as out:
            print(json.dumps(report,indent=2,allow_nan=False),file=out)
    else:
        prepare(opt.directory,opt.source)
