# SPDX-License-Identifier: GPL-3.0-only
"""Cross-check sanitized batch receipts. The optional tokenizer check uses expert keys only."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re

from . import checker as c, choices, study, trial as t

ROOT = Path(__file__).resolve().parents[2]/'qualification/evidence/2026-12-21/loyal/patchcheck'
FIELDS = {'root','source','prompt','prompt_sha256','output','output_sha256','terminated','grade',
          'scores_sha256','rank_sha256','prompt_bytes','decode_bytes'}


def validate(batch, suite, form, targets):
    c.require(batch['console_qualified'] is False and batch['form']==form and batch['suite']==suite
                and batch['binary']==t.procedure_warm.BINARY and batch['model']==t.REVISION
                and batch['prefix']==t.PREFIX and batch['steps']==64 and batch['slots']==2618
                and batch['ordered_inputs_sha256']==t.ORDERED and batch['checker_sha256']==t.CHECKS
                and batch['driver_sha256']==t.procedure.sha(Path(t.__file__)))
    total = batch['prefix_expert_bytes']
    c.require(total>0 and total%t.SLOT==0)
    for x,j in zip(t.SUITES[suite],batch['jobs'],strict=True):
        target = targets[suite][x.tree.root][form]
        c.require(set(j)==FIELDS and j['root']==x.tree.root and j['source']==c.revision(x.tree)
                  and j['prompt']==target['input_ids']>t.PREFIX and 1<=j['output']<=64
                  and j['grade'] in ('pass','missing_lf','mismatch','capped')
                  and j['terminated'] is (j['grade']!='capped'))
        if j['grade']=='pass':
            c.require(target['minimum']<=j['output'])
        if not j['terminated']:
            c.require(j['output']==64)
        for k in ('prompt_sha256','output_sha256','scores_sha256','rank_sha256'):
            c.require(re.fullmatch('[a-f0-9]{64}',j[k]))
        for k in ('prompt_bytes','decode_bytes'):
            c.require(j[k]>=0 and not j[k]%t.SLOT)
            total+=j[k]
    c.require(total==batch['expert_bytes'])


def variants(x,form):
    """Finite post-hoc controls. No decoding of unknown output text."""
    truth = c.serialize(x.tree,x.key,form)
    if x.key:
        yield 'declined_change',b'NO_CHANGE\n'
        if form=='lines':
            yield 'omitted_root',truth.replace((x.tree.root+'/').encode(),b'')
            yield 'calls_only',''.join(e.replacement+'\n' for e in x.key).encode()
            yield 'zero_based',''.join(f'{x.tree.root}/{e.path}:{e.line-1} {e.replacement}\n'
                                       for e in x.key).encode()
    for edits in study.alternatives(x,study.expert(x)):
        if edits:
            yield 'wrong_permutation',c.serialize(x.tree,edits,form)


def verify_known(batch,source):
    """Match only known exact strings (or missing LF), never reconstruct unknown text."""
    suite,form = batch['suite'],batch['form']
    prompts,tok = t.inputs(source,form,suite)
    c.require(t.digest(t.split_host.packed(prompts[0][:t.PREFIX]))==batch['prefix_sha256'])
    diagnostic = Counter()
    for x,j,ids in zip(t.SUITES[suite],batch['jobs'],prompts,strict=True):
        c.require(t.digest(t.split_host.packed(ids))==j['prompt_sha256'])
        def exact(text):
            tokens = tok.encode(text.decode('ascii'),add_special_tokens=False).ids
            return j['output']==len(tokens)+1 and any(t.digest(t.split_host.packed(tokens+[end]))
                  ==j['output_sha256'] for end in t.STOP)
        if j['grade'] not in ('pass','missing_lf'):
            if j['grade']=='mismatch':
                hits = {name for name,text in variants(x,form) if exact(text) or exact(text[:-1])}
                diagnostic[','.join(sorted(hits)) or 'unresolved'] += 1
            continue
        target = c.serialize(x.tree,x.key,form)
        if j['grade']=='missing_lf':
            target = target[:-1]
        # This is an extra canonical-encoding check on the observed IDs.
        c.require(exact(target))
    return dict(diagnostic)


def summary(folder,source=None):
    c.require(t.procedure.sha(folder/'check.json')==t.CHECKS)
    targets = json.loads((folder/'targets.json').read_bytes())
    totals = {}
    prefixes = {}
    input_hashes = []
    for form in c.FORMS:
        for suite,exercises in t.SUITES.items():
            batch = json.loads((folder/(suite+'-'+form+'.json')).read_bytes())
            validate(batch,suite,form,targets)
            same = (batch['prefix_sha256'],batch['prefix_rank_sha256'],batch['prefix_expert_bytes'])
            c.require(prefixes.setdefault(form,same)==same)
            jobs = batch['jobs']
            input_hashes.extend(bytes.fromhex(j['prompt_sha256']) for j in jobs)
            count = Counter(j['grade'] for j in jobs)
            evaluated = sum(j['prompt'] for j in jobs)-(len(jobs)-1)*t.PREFIX
            totals[suite,form] = dict(grades=dict(count),jobs=len(jobs),evaluated_prompt=evaluated,
               output=sum(j['output'] for j in jobs),expert_bytes=batch['expert_bytes'],
               changed_pass=sum(bool(x.key) and j['grade']=='pass' for x,j in zip(exercises,jobs,strict=True)),
               fits=sum(targets[suite][j['root']][form]['fits'] for j in jobs),
               exact=[j['root'] for j in jobs if j['grade']=='pass'])
            if source is not None:
                totals[suite,form]['mismatch_diagnostic'] = verify_known(batch,source)
    c.require(t.digest(b''.join(input_hashes))==t.ORDERED)
    groups = {}
    for suite,items in t.SUITES.items():
        a,b = (totals[suite,form] for form in c.FORMS)
        both = set(a['exact'])&set(b['exact'])
        groups[suite] = dict(unified=a,lines=b,both=len(both),unified_only=len(a['exact'])-len(both),
                             lines_only=len(b['exact'])-len(both),neither=len(items)-len(set(a['exact']+b['exact'])))
    return groups


def choice_summary(folder,source=None):
    """Check all successful project decisions against the exact normalized ID digests."""
    header,*rows = map(json.loads,(folder/'choice.jsonl').read_bytes().splitlines())
    c.require(header['console_qualified'] is False and header['binary']==t.procedure_warm.BINARY
              and header['driver_sha256']==t.procedure.sha(Path(choices.__file__))
              and header['slots']==2618 and header['steps']==1 and header['model']==t.REVISION
              and len(rows)==header['groups']==21 and header['calls']==77)
    spec = [{k:r[k] for k in ('suite','root','omitted','count','prefix','prompts')} for r in rows]
    c.require(t.digest(json.dumps(spec,sort_keys=True).encode())==header['ordered_sha256']
              =='b1b601582780891e23652049b3f3f31f7b9236610dd33cf6483286f87403411d')
    if source is not None:
        plan = choices.schedule(*t.render(source))
        for expected,record in zip(plan,spec,strict=True):
            c.require(expected[0]==record)
    expected = [(suite,x,omit) for suite,xs in t.SUITES.items() for x in xs
                for omit in ((False,True) if x.tree.root==choices.OMIT else (False,))]
    reports = {}
    for (suite,x,omit),row in zip(expected,rows,strict=True):
        c.require(row['suite']==suite and row['root']==x.tree.root and row['omitted']==omit)
        _,pool = choices.menu(x,omit)
        n = len(pool)
        c.require(n==row['count']==len(row['prompts']) and 0<row['expert_bytes']
                  and not row['expert_bytes']%t.SLOT and 0<=row['correct_rotations']<=n
                  and row['host_verified']==(row['status']=='pass') and row['prefix']>0)
        right, = (i for i,(_,edits) in enumerate(pool) if edits==(None if omit else x.key))
        good = [32+(right-i)%n for i in range(n)]
        exact = t.digest(t.split_host.packed(good))==row['output_sha256']
        c.require(exact==(row['correct_rotations']==n)==(row['status'] in ('pass','correct_decline')))
        if exact:
            c.require(choices.classify(x,pool,good)['status']==row['status'])
        report = reports.setdefault('omitted' if omit else suite,Counter())
        report.update(jobs=1,calls=n,prompt=row['evaluated_prompt'],expert_bytes=row['expert_bytes'],
                      correct_positions=row['correct_rotations'],invalid_positions=row['invalid_rotations'],
                      changed_pass=int(bool(x.key) and row['host_verified']))
        report[row['status']]+=1
    return reports



if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,default=ROOT)
    parser.add_argument('--source',type=Path)
    opt = parser.parse_args()
    data = dict(patch=summary(opt.folder,opt.source),menus=choice_summary(opt.folder,opt.source))
    print(json.dumps(data,indent=2,sort_keys=True))
