# SPDX-License-Identifier: GPL-3.0-only
"""Post-hoc one-position decision. No candidate becomes an executable patch."""
import argparse
import ast
from collections import Counter
import hashlib
from itertools import permutations, product
import json
import os
from pathlib import Path
import platform
import subprocess
import tempfile

from . import checker as c, fixtures as f, trial as t


RULE = ('Reorder each call to keep every argument bound to the same parameter. '
        'Each option gives the old argument positions starting at 1 for each row in order. '
        'Identity means NO_CHANGE. Choose the all-zero option if none fits. '
        'Reply with one letter only.\nOLD parameters -> NEW parameters | current arguments')
LETTERS = 'ABCD'
OMIT = 'queues'


def menu(x, omit=False):
    """The host solves bindings before dispatch. No exercise answer key is used here."""
    project,target = c.reference((x.tree,),x.grant('lines'))
    rows,options,zeros = [],[],[]
    for path,body in sorted(project.files):
        symbols = {}
        for node in ast.parse(body).body:  # trusted in-memory benchmark sources only
            if isinstance(node,ast.ImportFrom):
                decl, = node.names
                symbols[decl.asname or decl.name] = node.module,decl.name
                continue
            local = node.value.func.id
            module,symbol = symbols[local]
            if module!='api' or symbol not in x.symbols:
                continue
            old,new = c.SIGNATURES[symbol]
            args = [ast.get_source_segment(body,a) for a in node.value.args]
            rows.append(' '.join(old)+' -> '+' '.join(new)+' | '+' '.join(args))
            zeros.append('0'*len(args))
            choices = {}
            for perm in permutations(range(len(args))):
                call = local+'('+', '.join(args[i] for i in perm)+')'
                edit = None if call==body.splitlines()[node.lineno-1] else c.Edit(path,node.lineno,call)
                choices.setdefault(edit,''.join(str(i+1) for i in perm))
            options.append(list(choices.items()))
    # Stable deduplication retains identity when two argument values coincide.
    candidates = {tuple(e for e,_ in group if e is not None):' '.join(d for _,d in group)
                  for group in product(*options)}
    c.require(target in candidates and () in candidates)
    def order(label,row):
        return t.digest(f'{label}/{project.root}/{row}'.encode())
    ordinary = [()] if not target else [(),target]
    rest = sorted((k for k in candidates if k not in ordinary),key=lambda k:order('sample',candidates[k]))
    kept = ordinary+rest[:3-len(ordinary)]
    if omit:
        c.require(target and len(kept)==3 and len(rest)>=2)
        kept[kept.index(target)] = rest[1]
    pool = [(candidates[k],k) for k in kept]+[(' '.join(zeros),None)]
    pool.sort(key=lambda pair:order('display',pair[0]))
    c.require(2<=len(pool)<=4 and len(set(row for row,_ in pool))==len(pool))
    return '\n'.join([RULE,*rows]),pool


def rotations(prefix,pool):
    for i in range(len(pool)):
        moved = pool[i:]+pool[:i]
        yield '\n'.join([prefix,*(k+' '+row for k,(row,_) in zip(LETTERS,moved))]),moved


def select(winners,pool):
    """Require every literal first-token decision to denote the same proposal."""
    c.require(len(winners)==len(pool))
    picks = []
    for i,token in enumerate(winners):
        if type(token) is not int or not 32<=token<32+len(pool):
            return 'invalid',None
        picks.append((i+token-32)%len(pool))
    if len(set(picks))!=1:
        return 'disagree',None
    return 'stable',picks[0]


def classify(x,pool,winners):
    # Apply the host reference to the selected bytes before consulting labels.
    status,position = select(winners,pool)
    edits = pool[position][1] if status=='stable' else None
    grant = x.grant('lines')
    approved = edits is not None and c.verify((x.tree,),grant,grant,
                       c.serialize(x.tree,edits,'lines'),complete=True)
    truth = next((i for i,(_,e) in enumerate(pool) if e==x.key),None)
    if truth is None:
        truth = next(i for i,(_,e) in enumerate(pool) if e is None)
    if status=='stable':
        if edits is None:
            status = 'correct_decline' if position==truth else 'false_decline'
        else:
            status = 'pass' if position==truth else 'wrong_patch'
    c.require(approved==(status=='pass'))
    return dict(status=status,host_verified=approved,
                correct_rotations=sum(token==32+(truth-i)%len(pool) for i,token in enumerate(winners)),
                invalid_rotations=sum(not 32<=token<32+len(pool) for token in winners))


def schedule(encode,tok):
    for k,text in enumerate(LETTERS):
        c.require(tok.encode(text,add_special_tokens=False).ids==[32+k])
    for suite,items in t.SUITES.items():
        for x in items:
            for omit in ((False,True) if x.tree.root==OMIT else (False,)):
                prefix,pool = menu(x,omit)
                queries = [encode(q) for q,_ in rotations(prefix,pool)]
                n = len(os.path.commonprefix(queries))
                c.require(0<n<min(map(len,queries)) and len(set(map(len,queries)))==1)
                # Compare each option at each label position, including leading space.
                for k in LETTERS[:len(pool)]:
                    c.require(len({len(tok.encode(k+' '+r,add_special_tokens=False).ids)
                                   for r,_ in pool})==1)
                for q in queries:
                    t.split_host.admit(len(q),1)
                yield dict(suite=suite,root=x.tree.root,omitted=omit,count=len(pool),prefix=n,
                           prompts=[t.digest(t.split_host.packed(q)) for q in queries]),x,pool,queries


def plan(source):
    encode,tok = t.render(source)
    rows = [item[0] for item in schedule(encode,tok)]
    return dict(ordered_sha256=t.digest(json.dumps(rows,sort_keys=True).encode()),
                groups=len(rows),calls=sum(r['count'] for r in rows))


def inspect(path,meta,queries):
    h,*records = map(json.loads,path.read_bytes().splitlines())
    c.require(h['slots']==2618 and h['console_qualified'] is False and h['state_bytes']==66175712
              and len(records)==2*meta['count'] and h['prefix_expert_bytes']%t.SLOT==0)
    n = meta['prefix']
    winners = []
    previous = h['prefix_expert_bytes']
    scores = hashlib.sha256()
    for i,ids in enumerate(queries):
        event,point = records[2*i:2*i+2]
        c.require(event['step']==0 and event['branch']==i and point['console_qualified'] is False
                  and point['positions']==len(ids) and point['expert_bytes_total']>=previous
                  and point['expert_bytes_total']==t.SLOT*(point['unique_total']-point['hits_total'])
                  and t.re.fullmatch('[a-f0-9]{64}',event['scores_sha256']))
        scores.update(event['scores_sha256'].encode())
        previous = point['expert_bytes_total']
        winner = point['top5'][0]
        c.require(type(winner) is int and 0<=winner<248077)
        winners.append(winner)
    positions = sum(map(len,queries))-(len(queries)-1)*n
    ranks = path.with_suffix('.ranks')
    c.require(ranks.stat().st_size==positions*t.RANK_BYTES)
    return winners,dict(expert_bytes=previous,evaluated_prompt=positions,rank_sha256=t.procedure.sha(ranks),
                        scores_sha256=scores.hexdigest(),output_sha256=t.digest(t.split_host.packed(winners)))


def run(cache,expected):
    binary = cache/'all-rows/test-branches'
    source = cache/'source'
    c.require(platform.node()=='strix-coordinator' and os.sched_getaffinity(0)==set(range(16,22))
              and t.procedure.sha(binary)==t.procedure_warm.BINARY
              and t.procedure.sha(cache/'bank/receipt.json')==t.procedure.BANK
              and t.procedure.sha(cache/'pages/receipt.json')==t.procedure.PAGES
              and t.procedure.sha(Path('check.json'))==t.CHECKS)
    spec = plan(source)
    c.require(spec['ordered_sha256']==expected)
    encode,tok = t.render(source)
    with Path('choice.jsonl').open('x') as out:
        print(json.dumps(dict(**spec,binary=t.procedure_warm.BINARY,model=t.REVISION,
                              console_qualified=False,steps=1,slots=2618,
                              driver_sha256=t.procedure.sha(Path(__file__)),
                              scope='Post-hoc Strix decision. Project, not rotation, is the unit. No dispatch.')),
              file=out,flush=True)
        for i,(meta,x,pool,queries) in enumerate(schedule(encode,tok)):
            path = Path(f'choice-{i}.jsonl')
            with tempfile.TemporaryDirectory(dir='.') as tmp:
                paths = []
                for j,q in enumerate(queries):
                    file = Path(tmp)/str(j)
                    file.write_bytes(t.split_host.packed(q))
                    paths.append(file)
                with path.open('xb') as stdout,path.with_suffix('.ranks').open('xb') as stderr:
                    subprocess.run([binary.resolve(),source,cache,'mock',str(meta['prefix']),'1',*paths],
                                   env=dict(PUPS_BRANCH_SCORE='1',PUPS_RANKS='1'),check=True,
                                   stdout=stdout,stderr=stderr)
            winners,usage = inspect(path,meta,queries)
            result = classify(x,pool,winners)
            print(json.dumps(dict(**meta,**result,**usage)),file=out,flush=True)
            print(i,meta['root'],meta['count'],flush=True)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cache',type=Path)
    parser.add_argument('--run-plan')
    opt = parser.parse_args()
    if opt.run_plan:
        run(opt.cache,opt.run_plan)
    else:
        print(json.dumps(plan(opt.cache/'source'),sort_keys=True))
