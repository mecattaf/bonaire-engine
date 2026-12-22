# SPDX-License-Identifier: GPL-3.0-only
"""After the shared working buffers die, test a separately owned feedback slab."""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import subprocess
import tempfile
import time

from .fixed_group import AVAILABLE, ARCHIVE, MIB, SLOT, check, sha, reserve

PIN='0385504f197fbfb2b9ff34decf0575ae3743a3178cdb03600fe291fc9dbb8f23'


def command(n,steps):
    check(platform.node()=='strix-coordinator' and sha(Path('test-reclaim'))==PIN)
    p=Path(f'../stripe/{n}.u32')
    doc=json.loads((ARCHIVE/f'layer/check-{n}.json').read_bytes())
    check(sha(p)==doc['input_sha256'] and p.stat().st_size==4*n)
    width=(n+63)//64
    return ['./test-reclaim','../source','..','mock',p,str(steps)],dict(
        PUPS_SCORES='1',PUPS_RANKS='1',PUPS_LAYER_CHUNKS=str(width),PUPS_GROUP=str(min(width,8)))


def fail():
    argv,env=command(443,2)
    del env['PUPS_RANKS']
    def probe(key,code,msg,command=argv,**args):
        p=subprocess.run(command,env={**env,**args},capture_output=True)
        check(p.returncode==code and msg.encode() in p.stderr)
        check(b'feedback_slots' not in p.stdout)
        outputs=p.stdout.count(b'top5')
        check(outputs==(1 if code==40 else 0))
        return dict(case=key,exit=code,predictions=outputs)
    cases=[probe('fixed geometry',3,'growth requires',PUPS_LAYER_CHUNKS='1'),
           probe('slot override',3,'growth requires',PUPS_SLOTS='512'),
           probe('withdraw at transition',40,'admission withdrawn',PUPS_RECLAIM_TRIP='1')]
    with tempfile.TemporaryDirectory(dir='.') as folder:
        tiny=Path(folder)/'one.u32'
        tiny.write_bytes(Path(argv[4]).read_bytes()[:4])
        cases.append(probe('one byte short after growth allocation',40,'admission withdrawn',
                           argv[:4]+[tiny,'2'],PUPS_LAYER_CHUNKS='1',PUPS_GROUP='1',
                           PUPS_RECLAIM_PRESSURE='1'))
        for steps in (64,1):
            size=16385-steps
            path=Path(folder)/'one-too-many.u32'
            path.write_bytes(bytes(4*size))
            cases.append(probe(f'{size}+{steps}',3,'reply budget',argv[:4]+[path,str(steps)],
                               PUPS_LAYER_CHUNKS='256',PUPS_GROUP='8'))
    return dict(cases=cases)


def experiment(n,run):
    argv,env=command(n,64)
    path=Path(f'reclaim-{n}.jsonl')
    if run:
        with path.open('xb') as out,path.with_suffix('.ranks').open('xb') as ranks:
            start=time.monotonic_ns()
            subprocess.run(argv,env=env,stdout=out,stderr=ranks,check=True)
            wall=time.monotonic_ns()-start
        path.with_suffix('.ns').write_text(str(wall)+'\n')
    doc=json.loads((ARCHIVE/f'layer/checked-{n}.json').read_bytes())
    prior,=(r for r in doc['results'] if r['group']==8)
    group,layer,header,*events=map(json.loads,path.read_bytes().splitlines())
    chunks=(n+63)//64
    width=min(chunks,8)
    initial=(AVAILABLE-reserve(n))//SLOT
    final=(AVAILABLE-3440*MIB)//SLOT
    check(layer==dict(console_qualified=False,layer_chunks=chunks,extra_bytes=(2*chunks+4)*MIB) and
          group==dict(group=width,group_bytes=(12*width+8)*MIB))
    check(header['scope']=='Strix lab, synthetic telemetry' and header['slots']==initial and
          header['policy']==2 and header['chunk']==64 and header['depth']==4 and
          all(not header[k] for k in ('direct','aio_overlap','excluded')))
    stats=events.pop(2)
    change=events.pop(2)
    check(stats=={k:prior[k] for k in ('batches','split_records')} and
          change==dict(prefill_slots=initial,feedback_slots=final,new_bytes=(final-initial)*SLOT))
    check(len(events)==102 and sha(path.with_suffix('.ranks'))==doc['raw_ranks_sha256'])
    chain=''.join(r['scores_sha256'] for r in events[::2])
    check(hashlib.sha256(chain.encode()).hexdigest()==doc['scores_sha256'])
    rows=events[1::2]
    first,last=rows[0],rows[-1]
    check(first['expert_bytes_total']==prior['prefill_fills']*SLOT)
    for i,r in enumerate(rows):
        check(r['positions']==n+i and not r['console_qualified'] and
              r['expert_bytes_total']==SLOT*(r['unique_total']-r['hits_total']) and
              ((r['top5'][0] in (248044,248046))==(i==50)))
    peak=last['peak_kib']
    check(peak*1024+432*MIB<=AVAILABLE)
    return dict(prompt=n,trial_sha256=sha(path),raw_ranks_sha256=doc['raw_ranks_sha256'],
                scores_sha256=doc['scores_sha256'],predictions=len(rows),**change,
                prefill_fills=prior['prefill_fills'],prefill_peak_kib=first['peak_kib'],peak_kib=peak,
                feedback_fills=(last['expert_bytes_total']-first['expert_bytes_total'])//SLOT,
                wall_ns=int(path.with_suffix('.ns').read_text()),expert_bytes=last['expert_bytes_total'],
                engram_bytes=last['engram_bytes_total'])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('n',type=int,choices=(0,443,4096,16320),help='0 for negative controls')
    p.add_argument('--run',action='store_true')
    a=p.parse_args()
    result=fail() if a.n==0 else experiment(a.n,a.run)
    result.update(scope='Strix lab, synthetic availability, distinct feedback slab',
                  binary=PIN,console_qualified=False)
    with Path(f'reclaim-{a.n}.json').open('x') as out:
        print(json.dumps(result,indent=2,allow_nan=False),file=out)
    print(a.n,result.get('feedback_fills'),result.get('peak_kib'))
