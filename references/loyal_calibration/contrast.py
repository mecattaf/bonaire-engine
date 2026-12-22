# SPDX-License-Identifier: GPL-3.0-only
"""Controlled source revisions and a fresh comparison of two instruction sets."""
import argparse
import ast
from dataclasses import replace
import json
from pathlib import Path
from types import SimpleNamespace
from . import fresh, compact, panel, regrade, summary
from .contrast_rule import AMENDED
from .summary import require

STUDIES=('revised','amended','blind','contrast')
CONTROLS=(('native','reference'),('compact','bare'))
LOCK='109f459a8685b2ac61f779d07236af12c29c2c2941e9ee9f016100c81eea3861'


def revised():
    """Relocate all definitions and rotate all code values without changing a request."""
    projects={}
    replacements={}
    for project,p in fresh.PROJECTS.items():
        source=p.source
        changes={}
        for node in ast.parse(source).body:
            if isinstance(node,ast.Assign) and isinstance(node.value,ast.Constant):
                s=node.value.value
                require(isinstance(s,str) and len(s)==3 and s[1:].isdigit(),project)
                changes[s]=s[0]+f'{(int(s[1:])+37)%100:02d}'
        for old,new in changes.items():
            require(new not in p.source,project)
            source=source.replace('"'+old+'"','"'+new+'"')
        projects[project]=replace(p,source='\n'*100+source)
        replacements[project]=changes
    keys={}
    for job in fresh.CASES:
        key=fresh.KEYS[job.key]
        if key.group=='needs_source':
            args=dict(key.args)
            if key.tool=='read':
                args['offset']+=100
            else:
                args['pattern']=replacements[job.project][args['pattern']]
            key=replace(key,args=tuple(args.items()))
        keys[job.key]=key
    return SimpleNamespace(PROJECTS=projects,KEYS=keys,CASES=fresh.CASES)


def design(name):
    if name in ('blind','contrast'):
        from . import blind
        data=blind
    else:
        require(name in ('amended','revised'),name)
        data=revised() if name=='revised' else fresh
    return data,AMENDED if name in ('amended','contrast') else compact.RULE


def locks(source):
    table={}
    for name in STUDIES:
        data,rule=design(name)
        table[name]=compact.plan(data,source,rule)
    return table


def review(root,source):
    table=summary.load(root/'contrast-lock.json')
    require(panel.digest(table)==LOCK and locks(source)==table,'input locks')
    experiments={}
    specs=[(name,'compact','reference') for name in STUDIES]
    for name,fmt,arm in specs+[('blind',*control) for control in CONTROLS]:
        data,rule=design(name)
        ids,n,tok=compact.inputs(data,source,fmt,arm,rule)
        outcomes={}
        logical=predictions=0
        prefix=None
        for part in (0,1):
            path=root/f'{name}-{fmt}-{arm}-{part}.jsonl'
            doc=summary.load(path.with_suffix('.json'))
            chunk=slice(part*9,part*9+9)
            require(doc['binary']==table[name]['binary'] and doc['panel']==name and
                    doc['plan']==panel.digest(table[name]) and doc['shared']==n and doc['part']==part and
                    doc['arm']==arm and doc['format']==fmt and not doc['console_qualified'],name)
            regrade.batch(path,doc,data,fmt,arm,data.CASES[chunk],ids[chunk],n,tok)
            require(prefix is None or prefix==doc['prefix_rank_sha256'],name)
            prefix=doc['prefix_rank_sha256']
            logical+=doc['expert_bytes']
            for row in doc['jobs']:
                hidden=row['group']=='needs_source' and arm!='reference'
                outcomes[row['case']]=summary.outcome(row,hidden,fmt)
                predictions+=row['output']
        require(len(outcomes)==18,name)
        key=f'{name}-{fmt}-{arm}' if (fmt,arm) in CONTROLS else name
        experiments[key]=dict(outcomes=outcomes,counts=summary.counts(data,outcomes,arm),
                               cost=dict(expert_bytes=logical,predictions=predictions,
                                         prompt_positions=sum(map(len,ids))-16*n,prefix=n))
    original=summary.report(root)['panels']['fresh']['compact']['arms']['reference']['outcomes']
    pairs={name:summary.compare(fresh,original,experiments[name]['outcomes']) for name in ('revised','amended')}
    pairs['blind']=summary.compare(design('blind')[0],experiments['blind']['outcomes'],
                                   experiments['contrast']['outcomes'])
    return dict(scope='Offline synthetic requests. No dispatch. Exploratory follow-up.',
                console_qualified=False,plan_sha256=panel.digest(table),comparisons=pairs,studies=experiments)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=('freeze','review',*STUDIES))
    p.add_argument('--lock')
    p.add_argument('--control',choices=('native-reference','compact-bare'))
    p.add_argument('--part',type=int,choices=(0,1))
    args=p.parse_args()
    if args.control and args.action!='blind':
        p.error('supplementary controls apply to blind only')
    source=Path('../source')
    if args.action=='freeze':
        table=locks(source)
        with Path('contrast-lock.json').open('x') as out:
            print(json.dumps(table,indent=2),file=out)
        print(panel.digest(table))
    elif args.action=='review':
        print(json.dumps(review(Path('.'),source),indent=2))
    else:
        table=summary.load(Path('contrast-lock.json'))
        require(panel.digest(table)==args.lock==LOCK and args.part in (0,1),'experiment identity')
        data,rule=design(args.action)
        fmt,arm=(args.control or 'compact-reference').split('-')
        compact.experiment(data,args.action,fmt,arm,args.part,panel.digest(table[args.action]),rule)
