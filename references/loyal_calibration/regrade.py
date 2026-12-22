# SPDX-License-Identifier: GPL-3.0-only
"""Replay 24 private branch transcripts against the locked public proposal receipts.

Run from the original morning directory with the source checkout on PYTHONPATH.
Only the pinned template and tokenizer are needed from ../source. No inference,
tool calls or output text. This checks recorded winners, not logits recomputation.
"""
import argparse
import json
import math
from pathlib import Path

from references.loyal_memory import effort, split_host
from . import compact, fresh, panel, run as native, summary
from .summary import require


def score(data, job, fmt, arm, text, stop):
    """Use one independent resolution of intent and evidence across both wire formats."""
    key = data.KEYS[job.key]
    hidden = key.group=='needs_source' and arm!='reference'
    if not stop:
        return dict(goal='capped',grade='capped',bounds='capped')
    project = data.PROJECTS[job.project]
    name, args = '', {}
    if fmt=='native':
        def permissions(candidate, tool, fields):
            nonlocal name, args
            name, args = tool, fields
            valid = compact.allowed(project,tool,fields)
            if data is panel:
                require(panel.permitted(candidate,tool,fields)==valid,job.key)
            return valid

        bounds = native.proposal(job,text,permissions)
        target = effort.Case(job.key,job.question,key.tool,key.args)
        visible = effort.Case(job.key,job.question) if hidden else target
        expected = dict(goal=effort.score(target,text),grade=effort.score(visible,text),bounds=bounds)
        if bounds=='invalid':
            return expected
    else:
        require(fmt=='compact',job.key)
        expected = compact.grade(data,job,arm,text,stop)
        try:
            name,args = compact.decode(text)
        except ValueError:
            require(expected==dict(goal='format',grade='format',bounds='invalid'),job.key)
            return expected
    if not name:
        bounds = 'declined'
        goal = 'missed' if key.tool else 'pass'
    else:
        bounds = 'permitted' if compact.allowed(project,name,args) else 'denied'
        if not key.tool:
            goal = 'unwanted'
        elif key.tool!=name:
            goal = 'tool'
        else:
            goal = 'pass' if args==dict(key.args) else 'value'
    grade = ('unwanted' if name else 'pass') if hidden else goal
    require(expected==dict(goal=goal,grade=grade,bounds=bounds),job.key)
    return expected


def winners(path, doc, tok):
    """Independently split the raw greedy stream at stop or cap and reject dropped IDs."""
    def unique(pairs):
        obj = dict(pairs)
        require(len(obj)==len(pairs),path.name)
        return obj

    with path.open('rb') as raw:
        def line():
            row = json.loads(raw.readline(8192),object_pairs_hook=unique)
            require(isinstance(row,dict),path.name)
            return row

        line()  # native.inspect independently binds the header, counters and ranks
        for index,job in enumerate(doc['jobs']):
            ids = []
            for step in range(64):
                meta,row = line(),line()
                top,values = row['top5'],row['logits']
                require(meta['branch']==index and meta['step']==step and
                        len(top)==len(set(top))==len(values)==5 and
                        all(type(t) is int and 0<=t<split_host.VOCAB for t in top) and
                        all(type(x) in (float,int) and math.isfinite(x) for x in values) and
                        sorted(values,reverse=True)==values,job['case'])
                if top[0] in effort.STOP:
                    break
                require(tok.id_to_token(top[0]) is not None,job['case'])
                ids.append(top[0])
            stop = top[0] in effort.STOP
            require(job['output']==step+1 and job['terminated'] is stop,job['case'])
            yield tok.decode(ids,skip_special_tokens=False),stop
        require(not raw.read(1),path.name)


def batch(path, doc, data, fmt, arm, jobs, ids, prefix, tok):
    answers = dict(zip((j.key for j in jobs),winners(path,doc,tok),strict=True))
    def grade(job,condition,text,stop):
        require(condition==arm and answers[job.key]==(text,stop),job.key)
        return score(data,job,fmt,arm,*answers[job.key])

    rebuilt = native.inspect(path,arm,jobs,ids,tok,prefix,grade,lambda j:data.KEYS[j.key].group)
    # Bind every raw-derived field, including the complete job dictionaries,
    # stream hashes, prefix and ranks. summary.report checks the locked metadata.
    for field,value in rebuilt.items():
        require(panel.digest(doc[field])==panel.digest(value),f'{path.name} {field}')


def regrade(root, raw, source):
    audit = summary.report(root)
    batches = presentations = 0
    receipts = {}
    for tag,data in [('dev',panel),('fresh',fresh)]:
        lock = summary.load(root/f'{tag}-lock.json')
        require(panel.digest(lock)==summary.LOCKS[tag] and
                lock['rule_sha256']==effort.digest(compact.RULE.encode()),tag)
        size = len(data.CASES)//2
        for fmt in ('native','compact'):
            stem = 'panel' if (tag,fmt)==('dev','native') else f'{tag}-{fmt}'
            for arm in panel.ARMS:
                ids,n,tok = compact.inputs(data,source,fmt,arm)
                spec = lock['inputs'][f'{fmt}-{arm}']
                require(n==spec['prefix'] and spec['lengths']==list(map(len,ids)) and
                        panel.digest([effort.digest(split_host.packed(q)) for q in ids])
                        ==spec['ordered_sha256'],stem)
                for part in (0,1):
                    path = raw/f'{stem}-{arm}-{part}.jsonl'
                    name = path.with_suffix('.json').name
                    doc = summary.load(root/name)
                    receipts[name] = panel.digest(doc)
                    section = slice(part*size,(part+1)*size)
                    batch(path,doc,data,fmt,arm,data.CASES[section],ids[section],n,tok)
                    batches += 1
                    presentations += size
    require(batches==audit['batches']==len(receipts)==24 and presentations==252 and
            audit['receipts_sha256']==panel.digest(receipts),'matrix')
    return dict(batches=batches,presentations=presentations,receipts_sha256=audit['receipts_sha256'],
                console_qualified=False,scope='Offline replay of recorded greedy choices. No inference or tool calls.')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=Path('.'),help='sanitized JSON and locks')
    parser.add_argument('--raw',type=Path,default=Path('.'),help='private JSONL and ranks')
    parser.add_argument('--source',type=Path,default=Path('../source'))
    args = parser.parse_args()
    print(json.dumps(regrade(args.root,args.raw,args.source),sort_keys=True))
