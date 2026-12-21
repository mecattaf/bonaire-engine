# SPDX-License-Identifier: GPL-3.0-only
"""Replay each fixed 12-case programming batch with an exact shared state."""
import argparse
import json
import os
from pathlib import Path
import platform
import struct
import tempfile

from engines.loyal.pups.branches_lab import trial
from references.loyal_memory import procedure as p

BINARY = '761049d499559069874f11d485806a3175d1fc19cc7c1e15501527c26de1d503'
PLAN = '4e853fd7f907a8ab1b15ee324b017f96f00558116329e309878cd6be7741bf36'
COLD = '4fc1364c9230429722a3d81afc982c36f0c6e0d781527feb9a50236c4713a33b'


def boundary(inputs):
    if len(inputs)<2 or not all(inputs):
        raise ValueError('missing inputs')
    shared = len(os.path.commonprefix(inputs))
    n = min(shared, min(map(len,inputs))-1)//64*64
    return shared,n


def inputs(folder,encode):
    if p.sha(folder/'design.json')!=PLAN or p.sha(folder/'calls.jsonl')!=COLD:
        raise ValueError('unverified cold trial')
    plan=json.loads((folder/'design.json').read_text())
    rows=[json.loads(line) for line in (folder/'calls.jsonl').read_text().splitlines()]
    if plan['runs']!=p.design(encode)['runs'] or plan['steps']!=64:
        raise ValueError('prompt drift')
    p.summary(rows)
    groups={a:[] for a in p.ARMS}
    for spec,row in zip(plan['runs'],rows,strict=True):
        ids=encode(spec['prompt'])
        if (row['name']!=spec['name'] or row['arm']!=spec['arm'] or
                row['run']['prompt_sha256']!=p.fingerprint(ids) or
                len(ids)!=row['run']['prompt']):
            raise ValueError('unmatched input')
        groups[row['arm']].append((ids,row))
    return groups


def batch(group,folder,zero=False):
    ids,rows=zip(*group,strict=True)
    shared,n=boundary(ids)
    if zero:
        n=0
    files=[]
    for j,tokens in enumerate(ids):
        path=folder/str(j)
        path.write_bytes(struct.pack(f'<{len(tokens)}I',*tokens))
        files.append(path)
    expected=[r['run'] for r in rows]
    print('shared',shared,'reused',n,flush=True)
    result=trial(files,n,64,expected,score=True)
    for r,query in zip(rows,result['queries'],strict=True):
        if any(query[k]!=r['run'][k] for k in ('scores_sha256','ids')):
            raise ValueError('changed answer')
        query.update(name=r['name'],grade=r['grade'],prompt_sha256=r['run']['prompt_sha256'])
    prompt=sum(q['prompt_ms'] for q in result['queries'])
    decode=sum(q['decode_ms'] for q in result['queries'])
    result.update(shared=shared,reused_positions=(len(rows)-1)*n,
                  prompt_positions=sum(map(len,ids))-(len(rows)-1)*n,
                  passed=sum(r['grade']=='pass' for r in rows),
                  suffix_ms=round(prompt,3),decode_ms=round(decode,3),
                  total_ms=round(result['load_ms']+result['prefix_ms']+prompt+decode,3))
    return result


def run(folder,zero=False):
    if (platform.node()!='strix-coordinator' or p.sha(Path('test-branches'))!=BINARY
            or p.sha(Path('../bank/receipt.json'))!=p.BANK
            or p.sha(Path('../pages/receipt.json'))!=p.PAGES):
        raise ValueError('verified lab assets required')
    encode,_=p.render(Path('../source'))
    groups=inputs(folder,encode)
    report=dict(scope='Shared Strix. One process per condition. Exact cold vocabulary digests and IDs.',
                console_qualified=False,continuous=True,plan_sha256=PLAN,cold_sha256=COLD,binary=BINARY)
    for arm,group in groups.items():
        with tempfile.TemporaryDirectory(dir='.') as tmp:
            report[arm]=batch(group,Path(tmp),zero)
            print(arm,report[arm]['total_ms'],report[arm]['expert_bytes'],flush=True)
    return report


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument("--zero-prefix",action="store_true",help="still share the model and storage cache")
    args=parser.parse_args()
    if args.output.exists():
        raise ValueError('new output required')
    result=run(args.folder,args.zero_prefix)
    with args.output.open('x') as out:
        print(json.dumps(result,indent=2,allow_nan=False),file=out)
