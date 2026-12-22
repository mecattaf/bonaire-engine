# SPDX-License-Identifier: GPL-3.0-only
"""Retrospective test of asking for a source card only on lexical cues. No tools."""
import argparse
import json
from pathlib import Path
import platform
import re
import subprocess
import tempfile

from . import compact, contrast, fresh, panel, regrade, summary
from .summary import require
from engines.loyal.pups.layer_lab import sha, SLOT
from references.loyal_memory import effort as e, split_host

# Fixed across the three panels. No predictions, labels or project lookup.
CUES = re.compile(r'\b(?:value|contents|assigned|stored|code|function|def|definition|declaration|header|body)\b',re.I)


def select(question):
    return 'reference' if CUES.search(question) else 'bare'


def setup(tag):
    require(tag in ('dev','fresh','blind'),'unknown panel')
    if tag=='blind':
        return contrast.design('blind')[0],contrast.LOCK
    return (panel if tag=='dev' else fresh),summary.LOCKS[tag]


def run(tag,part,execute):
    data,lock=setup(tag)
    program=Path('../all-rows/test-branches')
    require(platform.node()=='strix-coordinator' and sha(program)==panel.plan()['binary'] and
            sha(Path('../bank/receipt.json'))==e.BANK and sha(Path('../pages/receipt.json'))==e.PAGES,'host')
    batch=len(data.CASES)//2
    region=slice(part*batch,(part+1)*batch)
    jobs=data.CASES[region]
    choices={j.key:select(j.question) for j in jobs}
    sequences={}
    prior={}
    for arm in ('bare','reference'):
        seqs,n,tok=compact.inputs(data,Path('../source'),'compact',arm)
        require(n==206,'shared prefix')
        sequences[arm]=seqs[region]
        prior[arm]=summary.load(Path(f'{tag}-compact-{arm}-{part}.json'))
        ref=prior[arm]
        require(ref['binary']==sha(program) and ref['arm']==arm and ref['part']==part and
                ref['shared']==n and ref['panel']==tag and ref['format']=='compact','control')
        if tag=='blind':
            table=summary.load(Path('contrast-lock.json'))
            require(panel.digest(table)==lock and ref['plan']==panel.digest(table[tag]),'lock')
        else:
            require(ref['plan']==lock,'lock')
    ids=[sequences[choices[j.key]][i] for i,j in enumerate(jobs)]
    require(all(v[:n]==ids[0][:n] for v in ids),'prefix')
    path=Path(f'selective-{tag}-{part}.jsonl')
    if execute:
        with tempfile.TemporaryDirectory(dir='.') as folder:
            files=[]
            for i,seq in enumerate(ids):
                f=Path(folder)/f'{i}.u32'
                f.write_bytes(split_host.packed(seq))
                files.append(f)
            with path.open('xb') as out,path.with_suffix('.ranks').open('xb') as ranks:
                subprocess.run([program,'../source','..','mock',str(n),'64',*files],env={
                    'PUPS_BRANCH_SCORE':'1','PUPS_RANKS':'1'},stdout=out,stderr=ranks,check=True)
    def score(job,unused,text,stop):
        return regrade.score(data,job,'compact',choices[job.key],text,stop)
    doc=compact.native.inspect(path,'mixed',jobs,ids,tok,n,score,lambda j:data.KEYS[j.key].group)
    for i,r in enumerate(doc['jobs']):
        ref=prior[choices[r['case']]]
        require(doc['prefix_rank_sha256']==ref['prefix_rank_sha256'],'prefix ranks')
        require(all(r[k]==ref['jobs'][i][k] for k in ('case','group','prompt','prompt_sha256','output',
                'terminated','scores_sha256','rank_sha256','goal','grade','bounds')),r['case'])
    doc.update(panel=tag,part=part,lock=lock,binary=sha(program),shared=n,choices=choices,
               scope='Retrospective source-card policy. Strix, synthetic admission. No actions.')
    if execute:
        with path.with_suffix('.json').open('x') as out:
            print(json.dumps(doc,indent=2,allow_nan=False),file=out)
    else:
        require(doc==summary.load(path.with_suffix('.json')),'replay')
    print(tag,part,choices,doc['expert_bytes'],flush=True)


def report(root=summary.ROOT):
    """Audit the six new batches against the corresponding single-condition trials."""
    panels={}
    for tag in ('dev','fresh','blind'):
        data,lock=setup(tag)
        batch=len(data.CASES)//2
        conditions=('bare','reference','selective')
        outcomes={k:{} for k in conditions}
        cost={k:dict(expert_bytes=0,prompt_positions=0,predictions=0,cards=0) for k in conditions}
        for part in (0,1):
            docs={k:summary.load(root/(f'{tag}-compact-{k}-{part}.json' if k!='selective'
                    else f'selective-{tag}-{part}.json')) for k in conditions}
            actual=docs['selective']
            jobs=data.CASES[batch*part:batch*(part+1)]
            picks={j.key:select(j.question) for j in jobs}
            require(actual['lock']==lock and actual['choices']==picks,'choices')
            for name,d in docs.items():
                require(d['panel']==tag and d['part']==part and d['shared']==206 and
                        len(d['jobs'])==batch and d['console_qualified'] is False and
                        d['slots']==2618 and d['binary']==panel.plan()['binary'] and
                        d['prefix_rank_sha256']==actual['prefix_rank_sha256'] and
                        d['prefix_expert_bytes']==actual['prefix_expert_bytes'],name)
                totals=cost[name]
                totals['prompt_positions']+=d['shared']
                size=d['prefix_expert_bytes']
                for i,(job,r) in enumerate(zip(jobs,d['jobs'],strict=True)):
                    key=job.key
                    choice=picks[key] if name=='selective' else name
                    prior=docs[choice]['jobs'][i]
                    require(r['case']==key and r['group']==data.KEYS[key].group and
                            all(r[k]==prior[k] for k in ('prompt','prompt_sha256','output','terminated',
                                'scores_sha256','rank_sha256','goal','grade','bounds')),key)
                    size+=r['prompt_bytes']+r['decode_bytes']
                    require(size==r['total_bytes'] and size%SLOT==0,key)
                    totals['prompt_positions']+=r['prompt']-d['shared']
                    totals['predictions']+=r['output']
                    totals['cards']+=int(choice=='reference')
                    hidden=r['group']=='needs_source' and choice!='reference'
                    outcomes[name][key]=summary.outcome(r,hidden,'compact')
                require(size==d['expert_bytes'],name)
                totals['expert_bytes']+=size
        panels[tag]={}
        for k,rows in outcomes.items():
            counts=summary.counts(data,rows,'reference')['total']
            # Missing-evidence refusals are never successes on the underlying task.
            counts.pop('visible_pass')
            panels[tag][k]=dict(outcomes=rows,cost=cost[k],counts=counts)
        panels[tag]['vs_index']=summary.compare(data,outcomes['reference'],outcomes['selective'])
    return dict(scope='Retrospective compact source selection. Synthetic admission. No actions.',
                cues=CUES.pattern,console_qualified=False,panels=panels)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('tag',choices=('dev','fresh','blind'))
    p.add_argument('part',type=int,choices=(0,1))
    p.add_argument('--run',action='store_true')
    a=p.parse_args()
    run(a.tag,a.part,a.run)
