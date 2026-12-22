# SPDX-License-Identifier: GPL-3.0-only
"""Fixed source-selection test on twelve new jobs. Isolated Strix only."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
import platform
import subprocess
import tempfile

from . import checkpoint as data, compact, panel, regrade, selective, summary
from .summary import require
from engines.loyal.pups.layer_lab import sha, SLOT
from engines.loyal.plan import LAYERS, TOP_K
from references.loyal_memory import effort as e, split_host

ARMS=('bare','reference','selective')
LOCK='46156493f67bf821e1dd79b976360d17d50c0e000aaa75a898a93d2dc6cd5cb4'


def choices(name):
    require(name in ARMS,'unknown policy')
    return {j.key:(selective.select(j.question) if name=='selective' else name) for j in data.CASES}


def inputs(source):
    table={}
    for arm in ARMS[:2]:
        ids,n,tok=compact.inputs(data,source,'compact',arm)
        table[arm]=ids
    all_ids=table['bare']+table['reference']
    n,_=compact.procedure_warm.boundary(all_ids)
    require(0<n<min(map(len,all_ids)) and len(all_ids)==24,'prompt count')
    return table,n,tok


def plan(table,n):
    return dict(binary=panel.plan()['binary'],prefix=n,
                rule_sha256=e.digest(compact.RULE.encode()),
                files={x:sha(Path(__file__).with_name(x+'.py')) for x in ('checkpoint','selective')},
                questions=panel.digest([asdict(q) for q in data.CASES]),
                keys=panel.digest([asdict(data.KEYS[q.key]) for q in data.CASES]),
                prompts={k:[e.digest(split_host.packed(v)) for v in rows] for k,rows in table.items()},
                picks=choices('selective'))


def run(name,lock,execute):
    binary=Path('../all-rows/test-branches')
    require(platform.node()=='strix-coordinator' and sha(binary)==panel.plan()['binary'] and
            sha(Path('../bank/receipt.json'))==e.BANK and sha(Path('../pages/receipt.json'))==e.PAGES,'host')
    table,n,tok=inputs(Path('../source'))
    require(panel.digest(plan(table,n))==lock==LOCK,'plan')
    picks=choices(name)
    ids=[table[picks[j.key]][i] for i,j in enumerate(data.CASES)]
    path=Path(f'checkpoint-{name}.jsonl')
    if execute:
        with tempfile.TemporaryDirectory(dir='.') as folder:
            files=[]
            for i,seq in enumerate(ids):
                f=Path(folder)/f'{i}.u32'
                f.write_bytes(split_host.packed(seq))
                files.append(f)
            with path.open('xb') as out,path.with_suffix('.ranks').open('xb') as ranks:
                subprocess.run([binary,'../source','..','mock',str(n),'64',*files],env={
                    'PUPS_BRANCH_SCORE':'1','PUPS_RANKS':'1'},stdout=out,stderr=ranks,check=True)
    def score(job,unused,text,stop):
        return regrade.score(data,job,'compact',picks[job.key],text,stop)
    doc=compact.native.inspect(path,name,data.CASES,ids,tok,n,score,lambda j:data.KEYS[j.key].group)
    doc.update(arm=name,shared=n,lock=lock,binary=sha(binary),
               scope='Strix, synthetic admission. Twelve inert source-selection requests.')
    if execute:
        with path.with_suffix('.json').open('x') as out:
            print(json.dumps(doc,indent=2,allow_nan=False),file=out)
    else:
        require(doc==summary.load(path.with_suffix('.json')),'replay')
    print(name,doc['expert_bytes'],flush=True)


def review(root=summary.ROOT):
    spec=summary.load(root/'checkpoint-lock.json')
    require(panel.digest(spec)==LOCK and spec['picks']==choices('selective'),'lock')
    docs={arm:summary.load(root/f'checkpoint-{arm}.json') for arm in ARMS}
    report={}
    for arm,doc in docs.items():
        picks=choices(arm)
        require(doc['shared']==spec['prefix'] and doc['arm']==arm and doc['binary']==spec['binary']
                and doc['lock']==LOCK and doc['console_qualified'] is False and doc['slots']==2618
                and len(doc['jobs'])==12,'experiment')
        outcomes={}
        head=doc['prefix_expert_bytes']
        prompt=doc['shared']
        predictions=0
        total=head
        for i,(job,row) in enumerate(zip(data.CASES,doc['jobs'],strict=True)):
            key=job.key
            picked=picks[key]
            prior=docs[picked]
            require(row['case']==key and row['group']==data.KEYS[key].group and
                    doc['prefix_rank_sha256']==prior['prefix_rank_sha256'] and
                    head==prior['prefix_expert_bytes'] and
                    all(row[k]==prior['jobs'][i][k] for k in ('prompt','output','terminated',
                        'scores_sha256','rank_sha256','goal','grade','bounds')) and
                    row['prompt_sha256']==spec['prompts'][picked][i],key)
            for k,positions in [('prompt_bytes',row['prompt']-doc['shared']),
                                ('decode_bytes',row['output']-1)]:
                require(type(row[k]) is int and 0<=row[k]<=positions*SLOT*LAYERS*TOP_K
                        and row[k]%SLOT==0,key)
            total+=row['prompt_bytes']+row['decode_bytes']
            require(total==row['total_bytes'] and total%SLOT==0,key)
            prompt+=row['prompt']-doc['shared']
            predictions+=row['output']
            hidden=row['group']=='needs_source' and picked!='reference'
            outcomes[key]=summary.outcome(row,hidden,'compact')
        require(total==doc['expert_bytes'],arm)
        counts=summary.counts(data,outcomes,'reference')['total']
        counts.pop('visible_pass')
        report[arm]=dict(counts=counts,outcomes=outcomes,prompt_positions=prompt,
                         predictions=predictions,expert_bytes=total,cards=list(picks.values()).count('reference'))
    return dict(console_qualified=False,lock=LOCK,arms=report,
                vs_index=summary.compare(data,report['reference']['outcomes'],report['selective']['outcomes']))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=('freeze','review',*ARMS))
    p.add_argument('--run',action='store_true')
    p.add_argument('--lock')
    a=p.parse_args()
    if a.action=='review':
        print(json.dumps(review(),indent=2))
    elif a.action=='freeze':
        table,n,_=inputs(Path('../source'))
        spec=plan(table,n)
        with Path('checkpoint-lock.json').open('x') as out:
            print(json.dumps(spec,indent=2),file=out)
        print(panel.digest(spec),n,spec['picks'])
    else:
        run(a.action,a.lock,a.run)
