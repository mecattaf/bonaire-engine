# SPDX-License-Identifier: GPL-3.0-only
"""Compare exact, completed first turns on the same fixtures, counting all work."""
from collections import Counter
import argparse
from dataclasses import asdict
import json
from pathlib import Path
import re

from engines.loyal.plan import CONTEXT, SLOT, TOP_K
from references.loyal_memory import effort as e, fit_data as data

GRADES = {'pass','missed','format','multiple','unwanted','tool','fields','number','value',
          'missing_end','capped_thinking','capped_answer'}


def check(condition):
    if not condition:
        raise ValueError('inconsistent effort transcript')


def read(path):
    head, *rows = map(json.loads,path.read_bytes().splitlines())
    suite = head.get('suite','base')
    variant = head['variant']
    check(suite in ('base','specialist','reverse') and variant in e.BINARY)
    cases = e.CASES if suite == 'base' else data.cases('test' if suite == 'specialist' else 'reverse')
    spec = dict(cases=[asdict(c) for c in cases],tools=e.TOOLS,rule=e.RULE)
    check(head['plan_sha256'] == e.digest(json.dumps(spec,sort_keys=True).encode()))
    check(not head['console_qualified'] and head['binary'] == e.BINARY[variant]
          and head['template'] == e.TEMPLATE and head['tokenizer'] == e.TOK)
    efforts = head['efforts']
    check(efforts and len(efforts)==len(set(efforts)) and set(efforts) <= set(e.EFFORT))
    check(0 < head['cases'] <= len(cases) and 1 <= head['steps'] <= 1024)
    if variant in ('first','all'):
        check(efforts == ['off'] and re.fullmatch('[a-f0-9]{64}',head['adapter_sha256']))
    plan = [(c,level) for c in cases[:head['cases']] for level in efforts]
    check(len(rows)==len(plan))
    for row, (case, level) in zip(rows,plan,strict=True):
        check((row['case'],row['effort']) == (case.key,level) and row['grade'] in GRADES)
        check(all(re.fullmatch('[a-f0-9]{64}',row[k]) for k in ('prompt_sha256','scores_sha256')))
        check(type(row['terminated']) is bool and 0 < row['prompt'] <= CONTEXT-head['steps'])
        cap = row['grade'].startswith('capped_')
        check(cap != row['terminated'] and (not cap or row['output']==head['steps']))
        check(0 < row['output'] <= head['steps'] and min(row['answer'],row['think_including_close']) >= 0)
        check(row['answer'] + row['think_including_close'] + int(row['terminated']) == row['output'])
        check(level != 'off' or not row['think_including_close'])
        check(0 < row['prompt_expert_bytes'] <= row['expert_bytes'] and
              row['expert_bytes']%SLOT == row['prompt_expert_bytes']%SLOT == 0)
        check(row['engram_bytes'] > 0 and row['engram_bytes']%4096 == 0)
        if variant in ('t1', 't2', 't3'):
            check(row['depth'] == {'t1':40, 't2':56, 't3':72}[variant])
            check(row['feedback_dispatches'] == (row['output']-1)*row['depth']*TOP_K)
        if suite != 'base' or variant in ('first','all'):
            check(level == 'off' and len(row['initial_logits']) == len(row['initial_top5']) == 5)
            check(re.fullmatch('[a-f0-9]{64}', row['initial_sha256']))
            check(re.fullmatch('[a-f0-9]{64}', row['feedback_sha256']))
            check(head['seed'] is not None or row['first_id'] == row['initial_top5'][0])
            check(row['equivalent_grade'] == row['grade'] or
                  (row['grade'] == 'fields' and row['equivalent_grade']=='pass' and case.tool=='read'))
        row['needs_call'] = bool(case.tool)
    return head,rows


def totals(rows):
    passed = [r for r in rows if r['grade']=='pass']
    answer64 = sum(r['output'] <= 64 for r in passed)
    output = sum(r['output'] for r in rows)
    traffic = sum(r['expert_bytes'] for r in rows)
    extra = {}
    if 'first_id' in rows[0]:
        extra.update(first_id_correct=sum(r['first_id']==(data.CALL if r['needs_call'] else data.DECLINE)
                                          for r in rows),
                     accepting_default_offset=sum(r['equivalent_grade']=='pass' for r in rows))
    return dict(**extra, n=len(rows), passed=len(passed), call_cases=sum(r['needs_call'] for r in rows),
                call_pass=sum(r['needs_call'] for r in passed),
                abstain_pass=sum(not r['needs_call'] for r in passed), passed_within_64=answer64,
                grades=dict(sorted(Counter(r['grade'] for r in rows).items())),
                output=output, prompt=sum(r['prompt'] for r in rows), expert_bytes=traffic,
                thinking_including_close=sum(r['think_including_close'] for r in rows),
                output_per_pass=output/len(passed) if passed else None,
                expert_bytes_per_pass=traffic/len(passed) if passed else None,
                peak_kib=max(r['peak_kib'] for r in rows))


def compare(control, candidate):
    first, a = read(control)
    second, b = read(candidate)
    check(all(first[k]==second[k] for k in ('cases','steps','efforts','seed','plan_sha256')))
    check(all(x['prompt_sha256']==y['prompt_sha256'] for x,y in zip(a,b,strict=True)))
    if {first['variant'], second['variant']} == {'stock','first'} and first.get('suite','base') != 'base':
        for x,y in zip(a,b,strict=True):
            if x['first_id'] == y['first_id']:
                check(all(x[k] == y[k] for k in ('feedback_sha256','output','grade','expert_bytes',
                                                'engram_bytes','equivalent_grade')))
    if {first['variant'], second['variant']} == {'first','all'}:
        check(first['adapter_sha256'] == second['adapter_sha256'])
        check(all((x['initial_sha256'],x['first_id'])==(y['initial_sha256'],y['first_id'])
                  for x,y in zip(a,b,strict=True)))
    result = {}
    for effort in first['efforts']:
        x,y = ([r for r in records if r['effort']==effort] for records in (a,b))
        both, wins, losses, neither = [],[],[],[]
        for left,right in zip(x,y,strict=True):
            left_ok = left['grade']=='pass'
            right_ok = right['grade']=='pass'
            if left_ok and right_ok:
                both.append((left['output'],right['output']))
            elif left_ok:
                losses.append(left['case'])
            elif right_ok:
                wins.append(left['case'])
            else:
                neither.append(left['case'])
        result[effort] = dict(control=totals(x), candidate=totals(y), wins=wins, losses=losses,
                              both=len(both), neither=neither,
                              joint_pass_output=[sum(pair[i] for pair in both) for i in (0,1)])
    return dict(scope='Paired first responses. All attempts counted. The 64-ID check censors longer runs.',
                console_qualified=False, control=first['variant'], candidate=second['variant'],
                control_sha256=e.sha(control), candidate_sha256=e.sha(candidate), rows=result)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('control','candidate','out'):
        parser.add_argument(key,type=Path)
    opt = parser.parse_args()
    result = compare(opt.control,opt.candidate)
    with opt.out.open('x') as out:
        print(json.dumps(result, indent=2, allow_nan=False),file=out)
