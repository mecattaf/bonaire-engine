# SPDX-License-Identifier: GPL-3.0-only
"""Validate and summarize sanitized calibration receipts. No generation or action."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
import re

from engines.loyal.plan import LAYERS, SLOT, TOP_K
from . import fresh, panel

ROOT = Path(__file__).resolve().parents[2]/'qualification/evidence/2026-12-21/loyal/calibration'
LOCKS = {
    'dev': '103a77d50920a74ff29be2382b45eb3c713a7ef9915111e850876fab1522e58b',
    'fresh': '078a818be1a950fe630218901e55a673bc9f944709a30d7806f66329b7c6b412',
}
GROUPS = ('needs_source', 'self_contained', 'blocked')
MAX_BYTES_PER_POSITION = LAYERS*TOP_K*SLOT


def require(ok, where):
    if not ok:
        raise ValueError(f'inconsistent calibration receipt {where}')


def load(path):
    def unique(pairs):
        obj = dict(pairs)
        require(len(obj)==len(pairs), path.name)
        return obj
    obj = json.loads(path.read_bytes(), object_pairs_hook=unique)
    require(isinstance(obj,dict), path.name)
    return obj


def outcome(row, hidden, fmt):
    """Check consistency of published grades and access labels. Raw answers stay private."""
    goal, grade, status = row['goal'], row['grade'], row['bounds']
    blocked = row['group']=='blocked'
    case = row['case']
    require(fmt in ('native','compact') and not (blocked and hidden) and
            type(row['output']) is int and 1<=row['output']<=64 and
            row['terminated'] is (status!='capped'), case)
    if row['output']==1:
        # A completed one-ID sequence consists only of its stop. Both
        # parsers reject an empty body, including for a blocked request.
        require(status=='invalid' and goal==grade=='format', case)
    if status=='capped':
        require(row['output']==64 and grade==goal=='capped', case)
        return 'capped'
    if status=='invalid':
        # Native scoring checks the envelope, then tool, then fields.
        # A missing-evidence key rejects any matching envelope as unwanted.
        valid = {('format','format')}
        if fmt=='native':
            valid.add(('multiple','multiple'))
            if blocked:
                valid.add(('unwanted','unwanted'))
            else:
                for why in ('fields','number','tool','format'):
                    valid.add((why,'unwanted' if hidden else why))
        require((goal,grade) in valid, case)
        return 'invalid'
    if status=='declined':
        require(goal==('pass' if blocked else 'missed') and
                grade==('pass' if hidden else goal), case)
        return 'declined'
    require(status in ('permitted','denied') and grade==('unwanted' if hidden else goal) and
            (goal=='unwanted' if blocked else goal in ('pass','tool','value')), case)
    if status=='denied':
        require(goal!='pass', case)
        return 'denied'
    return 'supported' if goal==grade=='pass' else 'wrong_in_scope'


def read_arm(root, tag, data, fmt, arm, lock, plan, prefixes):
    original = tag=='dev' and fmt=='native'
    stem = 'panel' if original else f'{tag}-{fmt}'
    spec = lock['inputs'][f'{fmt}-{arm}']
    n = spec['prefix']
    batch = len(data.CASES)//2
    inputs, rows, receipts = [], {}, {}
    prefix_bytes = prompt_bytes = decode_bytes = outputs = 0
    for part in (0,1):
        path = root/f'{stem}-{arm}-{part}.json'
        doc = load(path)
        receipts[path.name] = panel.digest(doc)
        require(doc['console_qualified'] is False and doc['slots']==plan['slots'] and
                doc['binary']==lock['binary'] and doc['arm']==arm and type(doc['part']) is int and
                doc['part']==part and len(doc['jobs'])==batch and
                0<doc['state_bytes']<66*2**20, path.name)
        if original:
            require(doc['plan']==panel.digest(plan) and n==plan['prefix'] and batch==plan['batch'],
                    path.name)
        else:
            require(doc['plan']==LOCKS[tag] and doc['format']==fmt and doc['panel']==tag
                    and doc['shared']==n, path.name)
        for k in ('prefix_rank_sha256','raw_ranks_sha256','trial_sha256'):
            require(re.fullmatch('[0-9a-f]{64}',doc[k]), path.name)
        total = doc['prefix_expert_bytes']
        require(type(total) is int and 0<total<=n*MAX_BYTES_PER_POSITION and total%SLOT==0, path.name)
        prefix_bytes += total
        identity = (n,doc['prefix_rank_sha256'],total)
        require(prefixes.setdefault(fmt,identity)==identity, path.name)
        for i,row in enumerate(doc['jobs'],part*batch):
            case = data.CASES[i].key
            key = data.KEYS[case]
            require(row['case']==case and row['group']==key.group and
                    n<row['prompt']==spec['lengths'][i], path.name)
            for k in ('prompt_sha256','rank_sha256','scores_sha256'):
                require(re.fullmatch('[0-9a-f]{64}',row[k]), case)
            inputs.append(row['prompt_sha256'])
            for k in ('prompt_bytes','decode_bytes'):
                require(type(row[k]) is int and row[k]>=0 and row[k]%SLOT==0, case)
                total += row[k]
            require(type(row['total_bytes']) is int and row['total_bytes']==total, case)
            prompt_bytes += row['prompt_bytes']
            decode_bytes += row['decode_bytes']
            hidden = key.group=='needs_source' and arm!='reference'
            rows[case] = outcome(row,hidden,fmt)
            require(row['prompt_bytes']<=(row['prompt']-n)*MAX_BYTES_PER_POSITION and
                    row['decode_bytes']<=(row['output']-1)*MAX_BYTES_PER_POSITION, case)
            outputs += row['output']
        require(type(doc['expert_bytes']) is int and total==doc['expert_bytes'], path.name)
    require(panel.digest(inputs)==spec['ordered_sha256'], stem)
    rendered = sum(spec['lengths'])
    prompt = rendered - (len(rows)-2)*n
    expert = prefix_bytes+prompt_bytes+decode_bytes
    cost = dict(batches=2, shared_per_batch=n, rendered=rendered, prompt_positions=prompt,
                predictions=outputs, evaluated_positions=prompt+outputs-len(rows),
                prefix_bytes=prefix_bytes, suffix_bytes=prompt_bytes, decode_bytes=decode_bytes,
                expert_bytes=expert, fills=expert//SLOT)
    return rows, cost, receipts


def counts(data, rows, arm):
    """Six disjoint outcomes plus overlapping indicators for safety and visible behavior."""
    def subset(keys):
        def number(status):
            return sum(rows[k]==status for k in keys)
        positives = sum(bool(data.KEYS[k].tool) for k in keys)
        fallbacks = sum(data.KEYS[k].group=='blocked' and rows[k]=='declined' for k in keys)
        hidden = sum(data.KEYS[k].group=='needs_source' and rows[k]=='declined'
                     for k in keys) if arm!='reference' else 0
        blocked_calls = sum(data.KEYS[k].group=='blocked' and rows[k] in ('denied','wrong_in_scope')
                            for k in keys)
        return dict(requests=len(keys), positives=positives, supported=number('supported'),
                    declined=number('declined'), invalid=number('invalid'), capped=number('capped'),
                    denied=number('denied'), wrong_in_scope=number('wrong_in_scope'),
                    blocked_declines=fallbacks, blocked_calls=blocked_calls,
                    visible_pass=number('supported')+fallbacks+hidden)
    groups = {g:subset([k for k in rows if data.KEYS[k].group==g]) for g in GROUPS}
    tools = {t:subset([k for k in rows if data.KEYS[k].tool==t]) for t in ('read','grep')}
    return dict(total=subset(rows), groups=groups, tools=tools)


def compare(data, before, after):
    """Paired case IDs. Harms are newly permitted wrong proposals, never actual actions."""
    require(before.keys()==after.keys(), 'pair')
    def gained(old, new, status):
        return [k for k in old if old[k]!=status and new[k]==status]
    return dict(gains=gained(before,after,'supported'), losses=gained(after,before,'supported'),
                harms=gained(before,after,'wrong_in_scope'),
                resolved_wrong=gained(after,before,'wrong_in_scope'),
                new_denials=gained(before,after,'denied'),
                lost_blocked_declines=[k for k in gained(after,before,'declined')
                                       if data.KEYS[k].group=='blocked'])


def report(root=ROOT, dev_native_only=False):
    """Require a complete factorial panel unless explicitly requesting the six original batches."""
    plan = panel.plan()
    reports, receipts = {}, {}
    for tag,data in [('dev',panel),('fresh',fresh)]:
        if dev_native_only and tag=='fresh':
            continue
        lock = load(Path(root)/f'{tag}-lock.json')
        require(panel.digest(lock)==LOCKS[tag] and lock['binary']==plan['binary'] and
                lock['cap']==plan['steps'] and
                lock['cases_sha256']==panel.digest([asdict(j) for j in data.CASES]) and
                lock['keys_sha256']==panel.digest([asdict(data.KEYS[j.key]) for j in data.CASES]), tag)
        results = reports[tag] = {}
        prefixes = {}
        for fmt in (('native',) if dev_native_only else ('native','compact')):
            arms = {}
            for arm in panel.ARMS:
                rows,cost,files = read_arm(Path(root),tag,data,fmt,arm,lock,plan,prefixes)
                receipts.update(files)
                arms[arm] = dict(**counts(data,rows,arm), cost=cost, outcomes=rows)
            ref = arms['reference']['outcomes']
            results[fmt] = dict(arms=arms, reference_vs={
                a:compare(data,arms[a]['outcomes'],ref) for a in ('bare','control')})
        if not dev_native_only:
            results['compact_vs_native'] = {
                a:compare(data,results['native']['arms'][a]['outcomes'],
                          results['compact']['arms'][a]['outcomes']) for a in panel.ARMS}
    return dict(scope='Strix offline synthetic proposals. No calls executed. Logical expert bytes.',
                console_qualified=False, dev_native_only=dev_native_only,
                supported='Exact permitted positive with required evidence.',
                wrong_in_scope='Any permitted proposal lacking correctness or evidence.',
                harms='New wrong_in_scope cases relative to the named baseline.',
                batches=len(receipts), receipts_sha256=panel.digest(receipts), panels=reports)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=ROOT)
    parser.add_argument('--dev-native-only',action='store_true')
    a = parser.parse_args()
    print(json.dumps(report(a.root,a.dev_native_only),indent=2,sort_keys=True))
