# SPDX-License-Identifier: GPL-3.0-only
"""Controlled CPU comparisons on one Strix CPU set, with unchanged input and score hashes."""
import argparse
import hashlib
import itertools
import json
from pathlib import Path
import platform
import shutil
import subprocess

from .layer_lab import AVAILABLE, LAYER, MIB, SLOT, check, sha
from .group_lab import BINARY as GROUP
from .verify_lab import ARCHIVE

PANEL = ('ABC','BCA','CAB','CBA','ACB','BAC')
STAGE = tuple(s.translate(str.maketrans('ABC','BSX')) for s in PANEL)
TILES = tuple(s.translate(str.maketrans('ABC','CTZ')) for s in PANEL)
NAMES = {'A':'test-pups','B':'test-layer','C':'test-group','S':'test-stage','X':'test-exchange',
         'T':'test-tiled','Z':'test-both'}
PINS = {'A':'95cb0faa68bde7f7fa69838b88e3c3e467d76502ea7977d329421b4ec5b0b596',
        'B':LAYER,'C':GROUP,'S':'f54858afb1b90b48715ae3727f872963d5cc25b2058933b13241725400f9a9fb',
        'X':'8a40f08cf1d52fc9d69e7183ff276b52971ae45298e5b991d4c45e15bbb98199',
        'T':'451984e3b3f3bc583ce4784c8df72288fd258ae2697495d492d824638dbe643b',
        'Z':'1aa1100347d206f7fddfd8b5a6f25a122e147af5245728cd8af28ed4f5257633'}


def schedule(design):
    if design=='order':
        return [(i//3,arm,f'{i:02}-{arm}') for i,arm in enumerate(''.join(PANEL))]
    if design=='stage':
        return [(i,arm,f'stage-{i}-{arm}') for i,arms in enumerate(STAGE) for arm in arms]
    if design=='optimized':
        return [(i,arm,f'opt-{i}-{arm}') for i,arms in enumerate(TILES) for arm in arms]
    raise ValueError('unknown design')


def panel_row(path,arm,ref):
    records=list(map(json.loads,path.read_bytes().splitlines()))
    plan=0
    if arm in 'CTZ':
        check(records.pop(0)==dict(group=8,group_bytes=104*MIB))
        plan+=104*MIB
    if arm!='A':
        check(records.pop(0)==dict(layer_chunks=7,extra_bytes=18*MIB,console_qualified=False))
        plan+=18*MIB
    h=records.pop(0)
    check(h['scope']=='Strix lab, synthetic telemetry' and h['slots']==2048 and
          h['chunk']==64 and h['context']==16384 and h['depth']==4 and h['policy']==2 and
          not any(h[k] for k in ('direct','aio_overlap','excluded')) and
          3440*MIB+plan+h['slots']*SLOT<=AVAILABLE)
    if arm in 'CTZ':
        check(records.pop(2)==dict(batches=8393,split_records=481))
    check(len(records)==102 and sha(path.with_suffix('.ranks'))==ref['raw_ranks_sha256'])
    chain=''.join(r['scores_sha256'] for r in records[::2])
    check(hashlib.sha256(chain.encode()).hexdigest()==ref['scores_sha256'])
    rows=records[1::2]
    first,last=rows[0],rows[-1]
    for i,r in enumerate(rows):
        check(not r['console_qualified'] and r['positions']==443+i and
              r['expert_bytes_total']==(r['unique_total']-r['hits_total'])*SLOT and
              r['unique_total']==(7689 if arm in 'CTZ' else 25913)+320*i and
              r['step_ms']>0 and (r['top5'][0] in (248044,248046))==(i==50))
    check(last['engram_bytes_total']==ref['eng_bytes'])
    if arm!='A':
        check(first['expert_bytes_total']==7689*SLOT and last['expert_bytes_total']==11013*SLOT)
    return dict(arm=arm,trial_sha256=sha(path),slots=h['slots'],extra_bytes=plan,
                load_ms=h['load_ms'],prefill_ms=first['step_ms'],
                decode_ms=round(sum(r['step_ms'] for r in rows[1:]),3),
                mlp_ms=first['mlp_ms_total'],blocked_ms=first['blocked_ms_total'],
                decode_blocked_ms=round(last['blocked_ms_total']-first['blocked_ms_total'],3),
                peak_kib=last['peak_kib'],expert_bytes=last['expert_bytes_total'],
                prompt_bytes=first['expert_bytes_total'],voluntary=last['voluntary'],
                involuntary=last['involuntary'],major_faults=last['major_faults'])


def compare(design,run):
    check(platform.node()=='strix-coordinator')
    path=ARCHIVE/'layer/check-443.json'
    doc=json.loads(path.read_bytes())
    prompt=Path('../stripe/443.u32')
    check(sha(prompt)==doc['input_sha256'] and doc['stock']==PINS['A'] and doc['layer']==LAYER)
    check(set(PANEL)=={''.join(p) for p in itertools.permutations('ABC')})
    refs={r['name']:r for r in doc['results']}
    rows=[]
    pins={}
    for pair,arm,name in schedule(design):
        binary=Path('..','all-rows',NAMES[arm]) if arm in 'ABC' else Path(NAMES[arm])
        check(sha(binary)==PINS[arm])
        pins[arm]=PINS[arm]
        data=Path(name+'.jsonl')
        if run:
            env={'PUPS_RANKS':'1','PUPS_SCORES':'1','PUPS_SLOTS':'2048'}
            if arm!='A':
                env['PUPS_LAYER_CHUNKS']='7'
            if arm in 'CTZ':
                env['PUPS_GROUP']='8'
            program=shutil.which('taskset')
            check(program is not None)
            with data.open('xb') as out,data.with_suffix('.ranks').open('xb') as ranks:
                subprocess.run([program,'-c','8-15',binary.resolve(),'../source','..','mock',prompt,'64'],
                               stdout=out,stderr=ranks,env=env,check=True)
            print(name,flush=True)
        row=panel_row(data,arm,refs['cold' if arm=='A' else 'layer'])
        rows.append(dict(pair=pair,**row))
    for arm in pins:
        check(len({(r['expert_bytes'],r['prompt_bytes']) for r in rows if r['arm']==arm})==1)
    return dict(scope='Shared Strix, CPUs 8-15. Real local files. Fresh process and synthetic admission per run.',
                console_qualified=False,design=design,binaries=pins,source_sha256=sha(path),
                prompt_sha256=sha(prompt),scores_sha256=refs['layer']['scores_sha256'],
                prompt=443,predictions=51,runs=rows)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('design',choices=('order','stage','optimized'))
    p.add_argument('--run',action='store_true',help='create traces, otherwise verify existing traces')
    args=p.parse_args()
    result=compare(args.design,args.run)
    with Path(args.design+'.json').open('x') as out:
        print(json.dumps(result,indent=2,allow_nan=False),file=out)
    print(result['design'],len(result['runs']))
