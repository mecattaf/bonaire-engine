# SPDX-License-Identifier: GPL-3.0-only
"""Offline greedy DSH evaluation. No tool transport or execution path."""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import re
import subprocess
import tempfile

from . import panel
from references.loyal_memory import effort as e, split_host
from engines.loyal.pups import verify_lab as v
from engines.loyal.pups.layer_lab import check, sha, SLOT

PLAN = '15d167dfdf048350f604bf197dead25eeffd18d2a59a3c7881d17d027e17a173'
PROMPTS = '21ebdb6ad7a9346ea8864e2af581c6618839c660ca042fc3d5288414fd26e8aa'
PREFIX = 448
BATCH = 12


def proposal(job,text,permitted=panel.permitted):
    """Distinguish no call, invalid envelope, out of bounds and permitted candidates."""
    if len(text)>1024 or not text.isascii():
        return 'invalid'
    text=text.strip(' \r\n\t')
    if text=='NO_CALL':
        return 'declined'
    match=re.fullmatch(r'<tool_call>\n<function=(read|grep)>\n(.+)\n</function>\n</tool_call>',text,re.S)
    if not match:
        return 'invalid'
    name,body=match.groups()
    cursor=0
    args={}
    for m in re.finditer(r'<parameter=([a-z_]{1,16})>\n([a-zA-Z0-9_.*-]{1,64})\n</parameter>\n',body+'\n'):
        if m.start()!=cursor or m[1] in args:
            return 'invalid'
        cursor=m.end()
        key,value=m[1],m[2]
        if key in ('offset','limit'):
            if not re.fullmatch('[1-9][0-9]{0,5}',value):
                return 'invalid'
            value=int(value)
        args[key]=value
    if cursor!=len(body)+1 or args.keys()!=e.FIELDS[name][1].keys():
        return 'invalid'
    return 'permitted' if permitted(job,name,args) else 'denied'


def grade(job,arm,text,stop):
    target=panel.target(job)
    key=panel.case(job,arm)
    if not stop:
        return dict(goal='capped',grade='capped',bounds='capped')
    bounds=proposal(job,text)
    goal=e.score(target,text)
    grade=e.score(key,text)
    if grade=='pass':
        check(bounds==('permitted' if key.tool else 'declined'))
    return dict(goal=goal,grade=grade,bounds=bounds)


def inspect(path,arm,jobs,ids,tok,shared=PREFIX,score=grade,group=panel.group):
    head,*records=map(json.loads,path.read_bytes().splitlines())
    check(not head['console_qualified'] and head['slots']==2618 and 0<head['state_bytes']<66*2**20 and
          head['prefix_expert_bytes']%SLOT==0)
    out=[]
    prev=head['prefix_expert_bytes']
    it=iter(records)
    cursor=0
    with path.with_suffix('.ranks').open('rb') as ranks:
        prefix=ranks.read(shared*v.STEP)
        check(len(prefix)==shared*v.STEP)
        for i,(job,prompt) in enumerate(zip(jobs,ids,strict=True)):
            scores=hashlib.sha256()
            winners=[]
            elapsed=0
            for j in range(64):
                meta,row=next(it),next(it)
                cursor+=2
                check(meta['branch']==i and meta['step']==j and not row['console_qualified'] and
                      row['positions']==len(prompt)+j and row['expert_bytes_total']>=prev and
                      row['expert_bytes_total']==SLOT*(row['unique_total']-row['hits_total']))
                if j==0:
                    first=row
                prev=row['expert_bytes_total']
                check(re.fullmatch('[0-9a-f]{64}',meta['scores_sha256']))
                scores.update(meta['scores_sha256'].encode())
                winners.append(row['top5'][0])
                elapsed+=row['step_ms']
                if winners[-1] in e.STOP:
                    break
            stopped=winners[-1] in e.STOP
            text=tok.decode(winners[:-1] if stopped else winners,skip_special_tokens=False)
            offset=out[-1]['total_bytes'] if out else head['prefix_expert_bytes']
            size=(len(prompt)-shared+len(winners)-1)*v.STEP
            raw=ranks.read(size)
            check(len(raw)==size)
            out.append(dict(case=job.key,group=group(job),prompt=len(prompt),
                            prompt_sha256=e.digest(split_host.packed(prompt)),output=len(winners),
                            terminated=stopped,scores_sha256=scores.hexdigest(),rank_sha256=e.digest(raw),
                            total_bytes=prev,prompt_bytes=first['expert_bytes_total']-offset,
                            decode_bytes=prev-first['expert_bytes_total'],peak_kib=row['peak_kib'],
                            prompt_ms=first['step_ms'],decode_ms=round(elapsed-first['step_ms'],3),
                            **score(job,arm,text,stopped)))
        check(not ranks.read(1) and len(records)==cursor)
    return dict(**head,prefix_rank_sha256=e.digest(prefix),expert_bytes=prev,jobs=out,
                trial_sha256=sha(path),raw_ranks_sha256=sha(path.with_suffix('.ranks')))


def setup():
    check(platform.node()=='strix-coordinator' and e.sha(Path('../bank/receipt.json'))==e.BANK
          and e.sha(Path('../pages/receipt.json'))==e.PAGES)
    audit=panel.audit(Path('../source'))
    check(audit['plan_sha256']==PLAN and audit['ordered_inputs_sha256']==PROMPTS)
    return panel.encode(Path('../source'))


def run(arm,part,verify=False):
    encode,tok=setup()
    binary=Path('test-verify' if verify else '../all-rows/test-branches')
    digest=v.BINARY if verify else panel.plan()['binary']
    check(sha(binary)==digest)
    root=Path(f'panel-{arm}-{part}')
    dest=Path(str(root)+'-tags') if verify else root
    jobs=panel.CASES[BATCH*part:BATCH*(part+1)]
    check(len(jobs)==BATCH)
    ids=[encode(job,arm) for job in jobs]
    path=dest.with_suffix('.jsonl')
    env={'PUPS_RANKS':'1'}
    args=['../source','..','mock',str(PREFIX),'64']
    if verify:
        args+=['2048','1']
        base=json.loads(root.with_suffix('.json').read_bytes())
        check(base['plan']==PLAN and base['binary']==panel.plan()['binary'] and
              base['arm']==arm and base['part']==part)
        for prompt,ref in zip(ids,base['jobs'],strict=True):
            check(e.digest(split_host.packed(prompt))==ref['prompt_sha256'])
    else:
        env['PUPS_BRANCH_SCORE']='1'
    with tempfile.TemporaryDirectory(dir='.') as tmp:
        files=[]
        for i,prompt in enumerate(ids):
            split_host.admit(len(prompt),64)
            f=Path(tmp)/f'{i}.u32'
            f.write_bytes(split_host.packed(prompt))
            files.append(f)
        with path.open('xb') as out,path.with_suffix('.ranks').open('xb') as ranks:
            subprocess.run([binary.resolve(),*args,*files],env=env,stdout=out,stderr=ranks,check=True)
    if verify:
        result=v.read_run(path,base['jobs'],PREFIX,1)
        from .nested import prefix_digest
        result['chunk_order_sha256']=prefix_digest(path,PREFIX)
        check(result['chunk_order_sha256']==base['prefix_rank_sha256'])
    else:
        result=inspect(path,arm,jobs,ids,tok)
        result['scope']='Strix lab. One process, frozen prompts, synthetic admission. No actions.'
    result.update(plan=PLAN,arm=arm,part=part,binary=digest)
    with dest.with_suffix('.json').open('x') as out:
        print(json.dumps(result,indent=2,allow_nan=False),file=out)
    print(dest,len(result['jobs']),sum(q['output'] for q in result['jobs']),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('arm',choices=panel.ARMS)
    p.add_argument('part',type=int,choices=(0,1))
    p.add_argument('--verify',action='store_true')
    a=p.parse_args()
    run(a.arm,a.part,a.verify)
