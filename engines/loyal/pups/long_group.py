# SPDX-License-Identifier: GPL-3.0-only
"""Long-prompt checks for the tiled CPU projection against the locked grouped trial."""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import shutil
import subprocess

from .crossover import NAMES, PINS
from .verify_lab import ARCHIVE, MIB, SLOT, AVAILABLE, check, sha

GATHER='27f49c7d58a5d735c28fadae97709ea77365363359cfd511543fce5e9aca6732'


def gather_charge(n):
    chunks=(n+63)//64
    return ((chunks*64*708+MIB-1)//MIB+1)*MIB


def run_trial(n,arm,cpus,run):
    check(platform.node()=='strix-coordinator')
    reference=ARCHIVE/f'layer/checked-{n}.json'
    locked=json.loads(reference.read_bytes())
    ref,=(r for r in locked['results'] if r['group']==8)
    original=Path(f'../stripe/group-{n}-8.jsonl')
    source=ARCHIVE/f'layer/check-{n}.json'
    d=json.loads(source.read_bytes())
    check(sha(source)==locked['check_sha256'] and locked['binary']==PINS['C'] and
          sha(original)==ref['trial_sha256'])
    prompt=Path(f'../stripe/{n}.u32')
    check(sha(prompt)==d['input_sha256'] and prompt.stat().st_size==4*n)
    slots=1920 if n==16320 else 2048
    check(ref['slots']==slots)
    if arm=='E':
        binary=Path('test-gather')
        pin=GATHER
        filename=Path(f'gather-{n}.jsonl')
    else:
        binary=Path('..','all-rows',NAMES[arm]) if arm=='C' else Path(NAMES[arm])
        pin=PINS[arm]
        filename=Path(f'long-{n}-{arm}.jsonl')
    check(sha(binary)==pin)
    ranks=filename.with_suffix('.ranks')
    if run:
        env=dict(PUPS_RANKS='1',PUPS_SCORES='1',PUPS_SLOTS=str(slots),
                 PUPS_LAYER_CHUNKS=str((n+63)//64),PUPS_GROUP='8')
        with filename.open('xb') as out,ranks.open('xb') as err:
            subprocess.run([shutil.which('taskset'),'-c',cpus,binary.resolve(),'../source','..',
                            'mock',prompt,'64'],env=env,stdout=out,stderr=err,check=True)
    check(sha(ranks)==locked['raw_ranks_sha256'])
    plan,width,h,*events=map(json.loads,filename.read_bytes().splitlines())
    p0,w0,h0,*baseline=map(json.loads,original.read_bytes().splitlines())
    if arm=='E':
        w0['extra_bytes']+=gather_charge(n)
        sweep=ARCHIVE/'morning/sweep.json'
        trace,=(r for r in json.loads(sweep.read_bytes())['traces'] if r['prompt']==n)
        check(trace['input_sha256']==sha(prompt))
        first_read,final_read=trace['results'][0],trace['results'][-1]
        check(first_read['width']==64 and final_read['width']==n)
    check(plan==p0 and width==w0 and h['scope']=='Strix lab, synthetic telemetry' and
          h['slots']==slots and h['context']==16384 and h['policy']==2 and
          h['chunk']==64 and h['depth']==4 and not any(h[k] for k in ('direct','aio_overlap','excluded')))
    charge=3440*MIB+width['extra_bytes']+plan['group_bytes']+slots*SLOT
    check(charge<=AVAILABLE)
    stats=events.pop(2)
    check(stats==baseline.pop(2) and len(events)==2*(locked['feedback']+1))
    for i,(r,b) in enumerate(zip(events,baseline,strict=True)):
        if not i%2:
            check(r==b)
            continue
        check(r['positions']==n+i//2 and not r['console_qualified'] and
              r['expert_bytes_total']==SLOT*(r['unique_total']-r['hits_total']))
        if arm=='E':
            if i==1 or i==len(events)-1:
                feedback=i>1
                for event,study in [(r,final_read),(b,first_read)]:
                    pages=study['prompt_pages']+feedback*study['feedback_pages']
                    check(event['engram_bytes_total']==4096*pages)
            check(r['engram_bytes_total']%4096==0)
        else:
            check(r['engram_bytes_total']==b['engram_bytes_total'])
        for key in ('top5','logits','expert_bytes_total','unique_total','hits_total'):
            check(r[key]==b[key])
    chain=''.join(r['scores_sha256'] for r in events[::2])
    check(hashlib.sha256(chain.encode()).hexdigest()==locked['scores_sha256'])
    first,last=events[1],events[-1]
    check(last['expert_bytes_total']==ref['expert_bytes'] and last['peak_kib']*1024+432*MIB<=AVAILABLE)
    if arm=='E':
        stats.update(storage_sha256=sha(sweep),sweep_extra_bytes=gather_charge(n),
                     prompt_pages=first['engram_bytes_total']//4096)
    return dict(scope='Shared Strix. Synthetic admission. CPU grouped projection.',
                console_qualified=False,arm=arm,binary=pin,trial_sha256=sha(filename),
                source_sha256=sha(reference),prompt=n,predictions=len(events)//2,slots=slots,
                charge_bytes=charge,peak_kib=last['peak_kib'],prefill_ms=first['step_ms'],
                load_ms=h['load_ms'],mlp_ms=first['mlp_ms_total'],blocked_ms=first['blocked_ms_total'],
                decode_ms=round(sum(r['step_ms'] for r in events[3::2]),3),
                expert_bytes=last['expert_bytes_total'],engram_bytes=last['engram_bytes_total'],
                scores_sha256=locked['scores_sha256'],raw_ranks_sha256=locked['raw_ranks_sha256'],**stats)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('n',type=int,choices=(443,4096,16320))
    p.add_argument('arm',choices=('C','T','Z','E'))
    p.add_argument('--cpus',default='16-23')
    p.add_argument('--run',action='store_true')
    a=p.parse_args()
    result=run_trial(a.n,a.arm,a.cpus,a.run)
    name=f'gather-{a.n}' if a.arm=='E' else f'long-{a.n}-{a.arm}'
    with Path(name+'.json').open('x') as out:
        print(json.dumps(result,indent=2,allow_nan=False),file=out)
    print(a.n,a.arm,result['prefill_ms'],result['mlp_ms'],result['peak_kib'])
