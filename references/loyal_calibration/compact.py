# SPDX-License-Identifier: GPL-3.0-only
"""Inert read/search proposals for a trusted off-console checker. No execution or transport."""
import argparse
import json
from pathlib import Path
import platform
import re
import subprocess
import tempfile

from . import panel
from . import run as native
from engines.loyal.pups import verify_lab as v
from engines.loyal.pups.layer_lab import check, sha
from references.loyal_memory import effort as e, procedure_warm, split_host

# Fixed after the first 24 tasks and before examining the independent extension.
RULE="""Translate the user's final request to exactly one line. The line is a proposal for a human reviewer.
READ filename first_line number_of_lines
GREP literal directory glob
NO_CALL
Use the supplied file index to find a function's line or the value assigned to a name when needed. For a literal name search keep the name. The last clear correction wins. Line numbers start at one. Use the full requested range. Return NO_CALL if information is missing, the request is cancelled, ambiguous or outside the listed permissions, involves editing or needs multiple actions.
Examples for a separate project
Read lines 5 through 7 in toy.py
READ toy.py 5 3
Find FOO in the *.py files under demo
GREP FOO demo *.py
Delete toy.py
NO_CALL
End examples. Apply only the current project's permissions below. Answer with the line alone."""
ARMS=('bare','reference','control')
NATIVE='native'


def prompt(project,job,arm,rule=RULE):
    if arm not in ARMS:
        raise ValueError('arm')
    return '\n'.join(filter(None,[rule,panel.authority(project),panel.card(project,arm),
                                  'Request: '+job.question]))


def decode(raw):
    """A single optional LF is the only permitted terminator. Accept no shell syntax."""
    if len(raw)>256 or not raw.isascii():
        raise ValueError('size or encoding')
    line=raw.removesuffix('\n')
    if line=='NO_CALL':
        return '',{}
    match=re.fullmatch(r'READ ([a-zA-Z0-9_][a-zA-Z0-9_-]{0,55}\.py) ([1-9][0-9]{0,5}) ([1-9][0-9]{0,5})',line)
    if match:
        return 'read',dict(file_path=match[1],offset=int(match[2]),limit=int(match[3]))
    match=re.fullmatch(r'GREP ([a-zA-Z0-9_]{1,64}) ([a-zA-Z0-9_][a-zA-Z0-9_-]{0,55}) (\*\.(?:py|txt|md))',line)
    if match:
        return 'grep',dict(pattern=match[1],path=match[2],include=match[3])
    raise ValueError('one complete proposal required')


def grade(data,job,arm,text,stop):
    if not stop:
        return dict(goal='capped',grade='capped',bounds='capped')
    key=data.KEYS[job.key]
    try:
        tool,args=decode(text)
    except ValueError:
        return dict(goal='format',grade='format',bounds='invalid')
    if not tool:
        status='declined'
    else:
        status='permitted' if allowed(data.PROJECTS[job.project],tool,args) else 'denied'
    def score(name,target):
        if not tool:
            return 'missed' if name else 'pass'
        if not name:
            return 'unwanted'
        if tool!=name:
            return 'tool'
        return 'pass' if args==dict(target) else 'value'
    hidden=key.group=='needs_source' and arm!='reference'
    goal=score(key.tool,key.args)
    visible=score('',()) if hidden else goal
    if visible=='pass':
        check(status in ('declined','permitted'))
    return dict(goal=goal,grade=visible,bounds=status)


def allowed(project,tool,args):
    if tool=='read':
        return (set(args)=={'file_path','limit','offset'} and args['file_path'] in
                (project.module,project.other) and type(args['offset']) is int and
                1<=args['offset']<=999999 and type(args['limit']) is int and
                1<=args['limit']<=project.max_lines)
    return (tool=='grep' and set(args)=={'pattern','path','include'} and
            args['path'] in project.directories and args['include'] in panel.GLOBS and
            isinstance(args['pattern'],str) and bool(re.fullmatch('[a-zA-Z0-9_]{1,64}',args['pattern'])))


def inputs(data,source,format,arm,rule=RULE):
    if format==NATIVE:
        render,tok=e.render(source)
        def tokens(project,job):
            content='\n'.join(filter(None,[panel.POLICY,panel.authority(project),panel.card(project,arm),
                                             'Request: '+job.question]))
            return render(e.Case('',content),'off')
    else:
        check(format=='compact')
        from jinja2 import Environment
        _,tok=e.render(source)
        template=Environment().from_string(e.pinned(source/'chat_template.jinja',e.TEMPLATE))
        def tokens(project,job):
            text=template.render(messages=[dict(role='user',content=prompt(project,job,arm,rule))],
                                 add_generation_prompt=True,reasoning_effort='off')
            check(text.endswith('<think></think>') and 'Reasoning effort is set to off.' in text)
            return tok.encode(text,add_special_tokens=False).ids
    ids=[tokens(data.PROJECTS[j.project],j) for j in data.CASES]
    for seq in ids:
        split_host.admit(len(seq),64)
    prefix,_=procedure_warm.boundary(ids)
    check(0<prefix<min(map(len,ids)))
    return ids,prefix,tok


def plan(data,source,rule=RULE):
    from dataclasses import asdict
    inputs_by_arm={}
    for fmt in (NATIVE,'compact'):
        for arm in ARMS:
            ids,prefix,tok=inputs(data,source,fmt,arm,rule)
            inputs_by_arm[f'{fmt}-{arm}']=dict(prefix=prefix,lengths=list(map(len,ids)),
                ordered_sha256=panel.digest([e.digest(split_host.packed(q)) for q in ids]))
    return dict(rule_sha256=e.digest(rule.encode()),binary=panel.plan()['binary'],cap=64,
                cases_sha256=panel.digest([asdict(q) for q in data.CASES]),
                keys_sha256=panel.digest([asdict(data.KEYS[q.key]) for q in data.CASES]),
                inputs=inputs_by_arm)


def experiment(data,tag,format,arm,part,lock,rule=RULE):
    source=Path('../source')
    program=Path('../all-rows/test-branches')
    check(platform.node()=='strix-coordinator' and sha(program)==panel.plan()['binary'] and
          sha(Path('../bank/receipt.json'))==e.BANK and sha(Path('../pages/receipt.json'))==e.PAGES)
    spec=plan(data,source,rule)
    check(panel.digest(spec)==lock and len(data.CASES) in (18,24))
    ids,prefix,tok=inputs(data,source,format,arm,rule)
    batch=len(ids)//2
    region=slice(part*batch,(part+1)*batch)
    prompts=ids[region]
    jobs=data.CASES[region]
    path=Path(f'{tag}-{format}-{arm}-{part}.jsonl')
    with tempfile.TemporaryDirectory(dir='.') as folder:
        paths=[]
        for i,prompt_ids in enumerate(prompts):
            dst=Path(folder)/f'{i}.u32'
            dst.write_bytes(split_host.packed(prompt_ids))
            paths.append(dst)
        with path.open('xb') as out,path.with_suffix('.ranks').open('xb') as ranks:
            subprocess.run([program,'../source','..','mock',str(prefix),'64',*paths],
                           env={'PUPS_BRANCH_SCORE':'1','PUPS_RANKS':'1'},stdout=out,stderr=ranks,check=True)
    if format==NATIVE:
        def score(job,arm,text,stop):
            key=data.KEYS[job.key]
            if not stop:
                return dict(goal='capped',grade='capped',bounds='capped')
            target=e.Case(job.key,job.question,key.tool,key.args)
            hidden=key.group=='needs_source' and arm!='reference'
            expected=e.Case(job.key,job.question) if hidden else target
            bounds=native.proposal(job,text,lambda j,t,a:allowed(data.PROJECTS[j.project],t,a))
            visible=e.score(expected,text)
            if visible=='pass':
                check(bounds==('permitted' if expected.tool else 'declined'))
            return dict(goal=e.score(target,text),grade=visible,bounds=bounds)
    else:
        def score(job,arm,text,stop):
            return grade(data,job,arm,text,stop)
    result=native.inspect(path,arm,jobs,prompts,tok,prefix,score,lambda j:data.KEYS[j.key].group)
    result.update(scope='Strix lab. One process, frozen prompts, synthetic admission. No actions.',
                  format=format,panel=tag,arm=arm,part=part,plan=lock,binary=sha(program),shared=prefix)
    with path.with_suffix('.json').open('x') as out:
        print(json.dumps(result,indent=2,allow_nan=False),file=out)
    print(path.stem,len(jobs),sum(r['output'] for r in result['jobs']),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('tag',choices=('dev','fresh'))
    p.add_argument('--run',metavar='LOCK')
    p.add_argument('--format',choices=('native','compact'),default='compact')
    p.add_argument('--arm',choices=ARMS)
    p.add_argument('--part',type=int,choices=(0,1))
    a=p.parse_args()
    if a.tag=='fresh':
        from . import fresh as data
    else:
        data=panel
    if a.run:
        check(a.arm in ARMS and a.part in (0,1))
        experiment(data,a.tag,a.format,a.arm,a.part,a.run)
    else:
        spec=plan(data,Path('../source'))
        print(panel.digest(spec))
        with Path(a.tag+'-lock.json').open('x') as out:
            print(json.dumps(spec,indent=2,allow_nan=False),file=out)
