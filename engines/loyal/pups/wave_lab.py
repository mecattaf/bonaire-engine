# SPDX-License-Identifier: GPL-3.0-only
"""Collect and verify independent known suffixes in one routed projection. Strix only."""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import subprocess
import tempfile

from . import verify_lab as v
from .layer_lab import AVAILABLE, SLOT, MIB, check, sha

PIN='faf0f29e2045a53d3a6911d62ec6962243f753bc4c4ddc18a1994dd5ea3cd316'
WIDTH=4


def unpack(stream,sizes):
    """Demultiplex one layer at a time, retaining the rank order inside a suffix."""
    check(1<=len(sizes)<=WIDTH and all(1<=n<=64 for n in sizes))
    buffers=[bytearray() for _ in sizes]
    for layer in range(40):
        for buf,n in zip(buffers,sizes,strict=True):
            raw=stream.read(n*256)
            check(len(raw)==n*256)
            buf.extend(raw)
    return list(map(bytes,buffers))


def check_doc(doc,ref):
    check_equivalence(doc,ref)
    replay=json.loads((v.ARCHIVE/'seek_lab/replay.json').read_bytes())
    key=f"{ref['panel']}-{ref['mode']}"
    expected,=(p['four_suffixes'] for p in replay['panels'] if p['name']==key)
    cohorts=expected['cohorts']
    check(doc['misses_sha256']==expected['u32_misses_sha256'] and
          counts(doc)==[expected['prefix'],[g['suffix'] for g in cohorts],
                        [f for g in cohorts for f in g['feedback']]])


def check_equivalence(doc,ref):
    check(doc['binary']==PIN and doc['prefix']==ref['prefix'] and doc['mode']==ref['mode'] and
          doc['prefix_ranks_sha256']==ref['prefix_ranks_sha256'] and
          doc['prefix_expert_bytes']==ref['prefix_expert_bytes'] and
          doc['prefix_expert_bytes']%SLOT==0 and not doc['console_qualified'] and
          doc['slots']==ref['slots'] and 1<=doc['cap']==ref['cap']<=64)
    group=max(4,min(8,(doc['prefix']+63)//64))
    check(doc['extra']==ref['extra']+(12*group+8+228)*MIB and
          doc['extra']+3440*MIB+doc['slots']*SLOT<=AVAILABLE)
    jobs=doc['jobs']
    check(len(doc['groups'])==(len(jobs)+WIDTH-1)//WIDTH)
    for i,group in enumerate(doc['groups']):
        check(group['start']==WIDTH*i and group['count']==min(WIDTH,len(jobs)-WIDTH*i) and
              group['suffixes']['expert_bytes']%SLOT==0)
    for i,(r,prior) in enumerate(zip(jobs,ref['jobs'],strict=True)):
        check(r['job']==prior['job']==i)
        check(all(prior[k]==r[k] for k in ('prompt','prompt_sha256','case','positions','stop',
                                           'output','scores_sha256','ranks_sha256','blocks',
                                           'matches','offered','executed','rejected_blocks','rewound')))
        check(r['peak_kib']*1024+432*MIB<=AVAILABLE and r['decode']['expert_bytes']%SLOT==0)


def inspect(path,ref):
    header,*body,last=map(json.loads,path.read_bytes().splitlines())
    check(not header['console_qualified'] and header['scope']=='Strix mock greedy verification')
    groups=[]
    jobs=[]
    records=iter(body)
    n=ref['prefix']
    with path.with_suffix('.ranks').open('rb') as stream:
        prefix=stream.read(n*v.STEP)
        check(len(prefix)==n*v.STEP)
        for start in range(0,len(ref['jobs']),WIDTH):
            refs=ref['jobs'][start:start+WIDTH]
            group=next(records)
            check(group['start']==start and group['count']==len(refs))
            groups.append(group)
            prompts=unpack(stream,[r['prompt']-n for r in refs])
            for prior,prompt in zip(refs,prompts,strict=True):
                row=next(records)
                check(row['job']==len(jobs) and len(prompt)==(row['prompt']-n)*v.STEP)
                feedback,stats=v.checked_blocks(stream,row.pop('blocks'),row['output'],header['mode'],ref['cap'])
                check(row.pop('proposed_matches')==stats['matches'] and
                      row.pop('rejections')==stats['rejected_blocks'])
                jobs.append(dict(**row,**stats,case=prior['case'],prompt_sha256=prior['prompt_sha256'],
                                 ranks_sha256=hashlib.sha256(prompt+feedback).hexdigest()))
        check(next(records,None) is None and not stream.read(1))
    doc=dict(**header,binary=PIN,panel=ref['panel'],trial_sha256=sha(path),groups=groups,jobs=jobs,
             prefix_ranks_sha256=hashlib.sha256(prefix).hexdigest(),misses_sha256=last['misses_sha256'],
             raw_ranks_sha256=sha(path.with_suffix('.ranks')))
    check_equivalence(doc,ref)
    return doc


def counts(doc):
    return [doc['prefix_expert_bytes']//SLOT,
            [g['suffixes']['expert_bytes']//SLOT for g in doc['groups']],
            [j['decode']['expert_bytes']//SLOT for j in doc['jobs']]]


def run(name,mode,execute):
    check(platform.node()=='strix-coordinator' and sha(Path('test-wave'))==PIN and
          sha(Path('../bank/receipt.json'))==v.e.BANK and sha(Path('../pages/receipt.json'))==v.e.PAGES)
    ref=json.loads((v.ARCHIVE/'morning'/(name+'.json')).read_bytes())[mode]
    check(ref['binary']==v.BINARY and ref['panel']==name and ref['mode']==mode)
    path=Path(f'wave-{name}-{mode}.jsonl')
    if execute:
        with tempfile.TemporaryDirectory(dir='.') as tmp:
            n,files=v.files(name,Path(tmp))
            check(n==ref['prefix'])
            with path.open('xb') as out,path.with_suffix('.ranks').open('xb') as ranks:
                subprocess.run(['./test-wave','../source','..','mock',str(n),'64','2048',str(mode),*files],
                               env={'PUPS_RANKS':'1'},stdout=out,stderr=ranks,check=True)
    doc=inspect(path,ref)
    check_doc(doc,ref)
    with path.with_suffix('.json').open('x') as out:
        print(json.dumps(doc,indent=2,allow_nan=False),file=out)
    print(name,mode,counts(doc),doc['misses_sha256'])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('name',choices=v.SOURCES)
    p.add_argument('mode',type=int,choices=(0,1))
    p.add_argument('--run',action='store_true')
    a=p.parse_args()
    run(a.name,a.mode,a.run)
