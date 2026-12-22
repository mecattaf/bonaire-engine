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
from references.loyal_memory import effort as e, split_host

ARMS=('bare','reference','selective')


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
    require(panel.digest(plan(table,n))==lock,'plan')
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


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=('freeze',*ARMS))
    p.add_argument('--run',action='store_true')
    p.add_argument('--lock')
    a=p.parse_args()
    if a.action=='freeze':
        table,n,_=inputs(Path('../source'))
        spec=plan(table,n)
        with Path('checkpoint-lock.json').open('x') as out:
            print(json.dumps(spec,indent=2),file=out)
        print(panel.digest(spec),n,spec['picks'])
    else:
        run(a.action,a.lock,a.run)
