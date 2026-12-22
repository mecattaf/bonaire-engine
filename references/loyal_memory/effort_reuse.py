# SPDX-License-Identifier: GPL-3.0-only
"""Controlled replay of the unmodified model at the preview output limit."""
import argparse
import json
from pathlib import Path
import platform
import tempfile

from references.loyal_memory import effort as e, effort_compare as ec, procedure_warm as w, split_host
from engines.loyal.pups.branches_lab import trial


LAYER_BRANCH = '74ca3ff98021b4c4e607bd7218f7f841e5deece1d25fbdf45f9284536f0f6b05'


def replay(cold, effort, mode):
    width = {'one':1, 'six':6}.get(mode)
    binary = LAYER_BRANCH if width else w.BINARY
    name = 'test-layer-branches' if width else 'test-branches'
    if (platform.node() != 'strix-coordinator' or e.sha(Path(name)) != binary or
            e.sha(Path('../bank/receipt.json')) != e.BANK or e.sha(Path('../pages/receipt.json')) != e.PAGES):
        raise ValueError('verified Strix assets only')
    head, records = ec.read(cold)
    if (head['variant'] != 'stock' or head['seed'] is not None or head['cases'] != len(e.CASES)
            or head.get('suite','base') != 'base' or head['steps'] != 512):
        raise ValueError('unexpected cold control')
    encode,tok = e.render(Path('../source'))
    expected = [r for r in records if r['effort']==effort]
    ids = [encode(c,effort) for c in e.CASES]
    shared, aligned = w.boundary(ids)
    n = {'zero':0, 'aligned':aligned, 'full':shared, 'one':shared, 'six':shared}[mode]
    with tempfile.TemporaryDirectory(dir='.') as tmp:
        files = []
        for i,(prompt,r) in enumerate(zip(ids,expected,strict=True)):
            split_host.admit(len(prompt),64)
            if (r['prompt_sha256'] != e.digest(split_host.packed(prompt))
                    or not r['terminated'] or r['output']>64):
                raise ValueError('different prompt or output budget')
            path = Path(tmp)/str(i)
            path.write_bytes(split_host.packed(prompt))
            files.append(path)
        # trial() checks each full vocabulary digest, all step counts and the route stream size.
        result = trial(files,n,64,expected,score=True,layer_width=width)
    if result['slots'] != (2598 if width else 2618):
        raise ValueError('unexpected cache capacity')
    end, = tok.encode('</think>',add_special_tokens=False).ids
    for case,r,q in zip(e.CASES,expected,result['queries'],strict=True):
        choices = q.pop('ids')
        if (len(choices)!=r['output'] or e.split(choices,effort,end,tok,case) !=
                (r['grade'],r['think_including_close'],r['answer'])):
            raise ValueError('grade mismatch')
        q.update(case=case.key, grade=r['grade'], output=len(choices),
                 prompt_sha256=r['prompt_sha256'])
    result.update(scope='Strix lab. One trusted serial batch. No tool dispatch or deployment.',
                  cold_sha256=e.sha(cold), binary=binary, steps=64, mode=mode, effort=effort,
                  shared=shared, reused_positions=(len(ids)-1)*n,
                  prompt_positions=sum(map(len,ids))-(len(ids)-1)*n)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cold',type=Path)
    parser.add_argument('effort',choices=('off','low'))
    parser.add_argument('mode',choices=('zero','aligned','full','one','six'))
    parser.add_argument('out',type=Path)
    opt = parser.parse_args()
    report = replay(opt.cold,opt.effort,opt.mode)
    with opt.out.open('x') as out:
        print(json.dumps(report,indent=2,allow_nan=False),file=out)
    print(opt.effort,opt.mode,report['expert_bytes'],flush=True)
