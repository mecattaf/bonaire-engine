# SPDX-License-Identifier: GPL-3.0-only
"""Combine the two private memory optimizations, paying for both from one fixed budget."""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import subprocess

from .fixed_group import AVAILABLE, ARCHIVE, MIB, SLOT, check, sha, reserve
from .long_group import GATHER, gather_charge
from ..residency import growth as g

PIN='6dd9ef887b8d8fd3483d705b2d0f33eba92827bb9527e1fe0d02a12253a8e32a'
SWEEP='bdb0ad6da5eefa756560f01ad667932d768bad89c3891c1ec820ae358d5b36ef'


def predict(folder,n):
    source=ARCHIVE/'layer/recycled.json'
    check(sha(source)==g.RECYCLED)
    prior,=(item for item in json.loads(source.read_bytes())['results'] if item['prompt']==n)
    ids,_,digest=g.read_trace(folder,prior)
    reserve_bytes=reserve(n)+gather_charge(n)
    start=(AVAILABLE-reserve_bytes)//SLOT
    final=(AVAILABLE-g.BASE)//SLOT
    check(512<=start<final<=4096)
    queue,head=g.prefill(ids[:n],start,8)
    steps=g.feedback(queue,ids[n:],final)
    return dict(prompt=n,input_sha256=digest,prefill_slots=start,feedback_slots=final,
                reserve=reserve_bytes,prefill_fills=head['prefill_fills'],by_step=steps['by_step'],
                feedback_fills=steps['decode_fills'],feedback_misses_sha256=steps['decode_misses_sha256'],
                scores_sha256=prior['scores_sha256'],raw_ranks_sha256=prior['raw_ranks_sha256'])


def check_run(n,execute):
    check(platform.node()=='strix-coordinator' and sha(Path('test-combined'))==PIN)
    folder=Path('../stripe')
    plan=predict(folder,n)
    path=Path(f'combined-{n}.jsonl')
    width=(n+63)//64
    group=min(width,8)
    ids=folder/f'{n}.u32'
    check(sha(ids)==plan['input_sha256'] and ids.stat().st_size==4*n)
    # Bind the integrated control to the independent whole-prompt storage run
    # before spending any work on inference. Feedback excludes the final stop.
    ref=(ARCHIVE/f'morning/gather-{n}.json').read_bytes()
    expect=json.loads(ref)
    raw=(ARCHIVE/'morning/sweep.json').read_bytes()
    check(hashlib.sha256(raw).hexdigest()==SWEEP==expect['storage_sha256'])
    sweep=json.loads(raw)
    check(sweep['console_qualified'] is False and expect['console_qualified'] is False and
          expect['binary']==GATHER and expect['arm']=='E' and expect['prompt']==n)
    trace,=(r for r in sweep['traces'] if r['kind']=='log' and r['prompt']==n)
    check(trace['input_sha256']==plan['input_sha256'] and
          trace['feedback']==len(plan['by_step'])==expect['predictions']-1)
    full,=(r for r in trace['results'] if r['width']==n)
    prompt_bytes=4096*full['prompt_pages']
    engram_bytes=prompt_bytes+4096*full['feedback_pages']
    check(expect['prompt_pages']==full['prompt_pages'] and expect['engram_bytes']==engram_bytes)
    if execute:
        with path.open('xb') as out,path.with_suffix('.ranks').open('xb') as ranks:
            subprocess.run(['./test-combined','../source','..','mock',ids,'64'],
                           env=dict(PUPS_SCORES='1',PUPS_RANKS='1',PUPS_LAYER_CHUNKS=str(width),
                                    PUPS_GROUP=str(group)),stdout=out,stderr=ranks,check=True)
    check(sha(path.with_suffix('.ranks'))==plan['raw_ranks_sha256']==expect['raw_ranks_sha256'])
    config,layer,header,*events=map(json.loads,path.read_bytes().splitlines())
    check(config==dict(group=group,group_bytes=(12*group+8)*MIB))
    check(layer==dict(layer_chunks=width,extra_bytes=(2*width+4)*MIB+gather_charge(n),console_qualified=False))
    check(header['scope']=='Strix lab, synthetic telemetry' and header['slots']==plan['prefill_slots']
          and header['context']==16384 and header['chunk']==64 and header['policy']==2 and header['depth']==4
          and not any(header[k] for k in ('direct','aio_overlap','excluded')))
    check(events.pop(2)=={k:expect[k] for k in ('batches','split_records')})
    check(events.pop(2)==dict(prefill_slots=plan['prefill_slots'],feedback_slots=plan['feedback_slots'],
                              new_bytes=(plan['feedback_slots']-plan['prefill_slots'])*SLOT))
    chain=''.join(row['scores_sha256'] for row in events[::2])
    check(hashlib.sha256(chain.encode()).hexdigest()==plan['scores_sha256']==expect['scores_sha256'])
    trial=events[1::2]
    check(len(trial)==51==len(plan['by_step'])+1 and len(events)==102)
    total=peak=0
    for i,(r,fills) in enumerate(zip(trial,[plan['prefill_fills']]+plan['by_step'],strict=True)):
        total+=fills
        check(type(r['peak_kib']) is int and r['peak_kib']>0 and r['peak_kib']>=peak)
        peak=r['peak_kib']
        check(not r['console_qualified'] and r['positions']==n+i and
              r['expert_bytes_total']==total*SLOT==(r['unique_total']-r['hits_total'])*SLOT and
              (r['top5'][0] in (248044,248046))==(i==50) and r['peak_kib']*1024+432*MIB<=AVAILABLE)
    check(trial[0]['engram_bytes_total']==prompt_bytes and trial[-1]['engram_bytes_total']==engram_bytes)
    return dict(scope='Shared Strix, synthetic admission. All per-step fill counts checked. Miss order predicted.',
                console_qualified=False,binary=PIN,trial_sha256=sha(path),gather_sha256=hashlib.sha256(ref).hexdigest(),
                plan=plan,predictions=len(trial),peak_kib=peak,
                expert_bytes=total*SLOT,engram_bytes=engram_bytes)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('n',type=int,choices=g.LENGTHS)
    p.add_argument('--run',action='store_true')
    a=p.parse_args()
    result=check_run(a.n,a.run)
    with Path(f'combined-{a.n}.json').open('x') as out:
        print(json.dumps(result,indent=2),file=out)
    print(a.n,result['plan']['feedback_fills'],result['expert_bytes'],result['engram_bytes'])
