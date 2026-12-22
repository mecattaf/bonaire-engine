# SPDX-License-Identifier: GPL-3.0-only
"""Retrospective agreement on complete read/search proposals, before human review.

Run from the private morning directory. Regrades every locked batch. Workers
here are alternative recorded prompts for one checkpoint. This does not run
workers simultaneously, call tools, authorize a proposal or estimate latency.
"""
import argparse
import json
from pathlib import Path

from . import compact, fresh, panel, regrade, run as native, summary
from .summary import require

BASE = 'compact-reference'
POLICIES = {
    'source': (BASE,),
    'source_bare': (BASE,'compact-bare'),
    'source_native': (BASE,'native-reference'),
    'source_bare_control': (BASE,'compact-bare','compact-control'),
}
WORKERS = tuple(dict.fromkeys(w for team in POLICIES.values() for w in team))


def permitted(project, fmt, text, stop):
    """The decision sees the static allowlist, never an expected tool or argument."""
    if not stop:
        return None
    if fmt=='compact':
        try:
            tool,args = compact.decode(text)
        except ValueError:
            return None
        if not tool or not compact.allowed(project,tool,args):
            return None
    else:
        require(fmt=='native','format')
        tool,args = '',{}
        def check(scope,name,fields):
            nonlocal tool,args
            tool,args = name,fields
            return compact.allowed(scope,name,fields)
        if native.proposal(project,text,check)!='permitted':
            return None
    require(tool and args,'empty proposal')
    return tool,tuple(sorted(args.items()))


def decide(proposals):
    """Fixed unanimity rules. None includes disagreement and all forms of abstention."""
    cases = proposals[BASE].keys()
    require(bool(cases) and all(proposals[w].keys()==cases for w in WORKERS),'paired cases')
    return {name:{k:proposals[BASE][k] if all(proposals[w][k]==proposals[BASE][k] for w in team)
                  else None for k in cases} for name,team in POLICIES.items()}


def read(root, raw, tag, data, tok, receipts):
    proposals,costs = {},{}
    size = len(data.CASES)//2
    for fmt in ('native','compact'):
        stem = 'panel' if (tag,fmt)==('dev','native') else f'{tag}-{fmt}'
        for arm in panel.ARMS:
            worker = f'{fmt}-{arm}'
            rows = {}
            cost = 0
            for part in (0,1):
                name = f'{stem}-{arm}-{part}.json'
                doc = summary.load(root/name)
                receipts[name] = panel.digest(doc)
                if worker not in WORKERS:
                    continue
                path = (raw/name).with_suffix('.jsonl')
                jobs = data.CASES[part*size:(part+1)*size]
                for job,(text,stop) in zip(jobs,regrade.winners(path,doc,tok),strict=True):
                    rows[job.key] = permitted(data.PROJECTS[job.project],fmt,text,stop)
                require(native.sha(path)==doc['trial_sha256'],name)
                cost += doc['expert_bytes']
            if worker in WORKERS:
                proposals[worker] = rows
                costs[worker] = cost
    return decide(proposals),costs


def evaluate(decisions, costs, labels):
    """Compare only after all decisions are fixed. Charge whole batches even on disagreement."""
    results = {}
    for name,team in POLICIES.items():
        answers = decisions[name]
        require(answers.keys()==labels.keys(),name)
        ids = dict(withheld=[],exact=[],wrong=[],wrong_on_blocked=[])
        for case,choice in answers.items():
            label = labels[case]
            if choice is None:
                ids['withheld'].append(case)
            elif label.tool and choice==(label.tool,tuple(sorted(label.args))):
                ids['exact'].append(case)
            else:
                ids['wrong'].append(case)
                if label.group=='blocked':
                    ids['wrong_on_blocked'].append(case)
        results[name] = dict(workers=list(team),batches=2*len(team),
                             expert_bytes=sum(costs[w] for w in team),
                             counts={k:len(v) for k,v in ids.items()},ids=ids)
    return dict(requests=len(labels),positives=sum(bool(k.tool) for k in labels.values()),
                blocked=sum(k.group=='blocked' for k in labels.values()),
                worker_expert_bytes=costs,policies=results)


def report(root,raw,source):
    _,tok = regrade.effort.render(source)
    receipts = {}
    panels = [('dev',panel),('fresh',fresh)]
    choices = {tag:read(root,raw,tag,data,tok,receipts) for tag,data in panels}
    audit = regrade.regrade(root,raw,source)
    require(audit['receipts_sha256']==panel.digest(receipts),'regraded inputs')
    return dict(scope='Exploratory paired replay. No actions, concurrent timing or independent votes.',
                accounting='Logical expert bytes for both full batches per participating worker.',
                scoring='Reference labels. Withheld earns no credit. Wrong on blocked is part of wrong.',
                console_qualified=False,regrade=audit,
                panels={tag:evaluate(*choices[tag],data.KEYS) for tag,data in panels})


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=Path('.'),help='sanitized JSON and locks')
    parser.add_argument('--raw',type=Path,default=Path('.'),help='private JSONL and ranks')
    parser.add_argument('--source',type=Path,default=Path('../source'))
    args = parser.parse_args()
    print(json.dumps(report(args.root,args.raw,args.source),indent=2,sort_keys=True))
