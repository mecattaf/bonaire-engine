# SPDX-License-Identifier: GPL-3.0-only
"""Isolated mock-telemetry, exact byte grading. No tool or repository callbacks."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import tempfile

from engines.loyal.plan import REVISION, SLOT
from references.loyal_calculator import STOP
from references.loyal_facts import render
from references.loyal_memory import procedure, procedure_warm, split_host
from . import checker as c, fixtures as f

PREFIX = 124
RANK_BYTES = 40*256
SUITES = {'development':f.DEVELOPMENT,'challenge':f.CHALLENGE}
ORDERED = '8b50ca656d0ccbef71f25594dd0e7da22a5371bb818ffbfb411ceb3c2cc863c8'
CHECKS = '169308fd6a950b842014dc7db0694c64231833b5efac2a5d0ef90e9c1ee8402e'


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def grade(x,form,raw,complete):
    grant = x.grant(form)
    expected = c.serialize(x.tree,x.key,form)
    ok = c.verify((x.tree,),grant,grant,raw,complete=complete)
    c.require(ok==(complete and raw==expected))
    # Diagnostic only. Do not repair, parse or accept any other wire format.
    if not complete:
        return 'capped'
    if ok:
        return 'pass'
    return 'missing_lf' if raw+b'\n'==expected else 'mismatch'


def inputs(source,form,suite):
    encode,tok = render(source)
    rows = {(mode,k):[encode(f.public(x,mode)) for x in group]
            for mode in c.FORMS for k,group in SUITES.items()}
    stamps = [hashlib.sha256(split_host.packed(r)).digest() for batch in rows.values() for r in batch]
    c.require(len(set(stamps))==40 and digest(b''.join(stamps))==ORDERED)
    common = [ids[:PREFIX] for name in SUITES for ids in rows[form,name]]
    c.require(all(p==common[0] and len(p)==PREFIX for p in common))
    return rows[form,suite],tok


def inspect(path,prompts,tok,suite,form):
    header,*body = map(json.loads,path.read_bytes().splitlines())
    c.require(header['console_qualified'] is False and header['slots']==2618
              and header['state_bytes']==66175712 and 0<header['prefix_expert_bytes']
              and not header['prefix_expert_bytes']%SLOT)
    records = iter(body)
    prev = header['prefix_expert_bytes']
    responses = []
    with path.with_suffix('.ranks').open('rb') as ranks:
        prefix = ranks.read(PREFIX*RANK_BYTES)
        c.require(len(prefix)==PREFIX*RANK_BYTES)
        for i,prompt in enumerate(prompts):
            scores = hashlib.sha256()
            ids = []
            offset = prev
            for j in range(64):
                meta = next(records)
                row = next(records)
                c.require(meta['branch']==i and meta['step']==j and row['console_qualified'] is False
                          and row['positions']==len(prompt)+j and len(row['top5'])==5
                          and re.fullmatch('[a-f0-9]{64}',meta['scores_sha256'])
                          and row['expert_bytes_total']>=prev and
                          row['expert_bytes_total']==SLOT*(row['unique_total']-row['hits_total']))
                scores.update(meta['scores_sha256'].encode())
                prev = row['expert_bytes_total']
                if not j:
                    first = prev
                winner = row['top5'][0]
                c.require(type(winner) is int and 0<=winner<248077)
                ids.append(winner)
                if winner in STOP:
                    break
            size = (len(prompt)-PREFIX+len(ids)-1)*RANK_BYTES
            chunk = ranks.read(size)
            c.require(len(chunk)==size)
            responses.append((ids,dict(prompt=len(prompt),prompt_sha256=digest(split_host.packed(prompt)),
                                       output=len(ids),prompt_bytes=first-offset,decode_bytes=prev-first,
                                       scores_sha256=scores.hexdigest(),rank_sha256=digest(chunk))))
        c.require(next(records,None) is None and not ranks.read(1))
    # Do not interpret any response until the entire batch has passed structural checks.
    jobs = []
    for x,(ids,row) in zip(SUITES[suite],responses,strict=True):
        complete = ids[-1] in STOP
        raw = tok.decode(ids[:-1] if complete else ids,skip_special_tokens=False).encode()
        jobs.append(dict(**row,root=x.tree.root,source=c.revision(x.tree),terminated=complete,
                         output_sha256=digest(split_host.packed(ids)),grade=grade(x,form,raw,complete)))
    return dict(jobs=jobs,prefix=PREFIX,prefix_sha256=digest(split_host.packed(prompts[0][:PREFIX])),
                prefix_rank_sha256=digest(prefix),slots=header['slots'],expert_bytes=prev,
                prefix_expert_bytes=header['prefix_expert_bytes'])


def run(cache,suite,form):
    binary = cache/'all-rows/test-branches'
    c.require(platform.node()=='strix-coordinator' and os.sched_getaffinity(0)==set(range(16,22))
              and procedure.sha(binary)==procedure_warm.BINARY
              and procedure.sha(cache/'bank/receipt.json')==procedure.BANK
              and procedure.sha(cache/'pages/receipt.json')==procedure.PAGES
              and procedure.sha(Path('check.json'))==CHECKS)
    source = cache/'source'
    ids,tok = inputs(source,form,suite)
    path = Path(suite+'-'+form+'.jsonl')
    env = dict(PUPS_BRANCH_SCORE='1',PUPS_RANKS='1')
    with tempfile.TemporaryDirectory(dir='.') as tmp:
        files = []
        for i,prompt in enumerate(ids):
            split_host.admit(len(prompt),64)
            fpath = Path(tmp)/str(i)
            fpath.write_bytes(split_host.packed(prompt))
            files.append(fpath)
        with path.open('xb') as stdout,path.with_suffix('.ranks').open('xb') as stderr:
            subprocess.run([binary.resolve(),source,cache,'mock',str(PREFIX),'64',*files],
                           env=env,stdout=stdout,stderr=stderr,check=True)
    stats = inspect(path,ids,tok,suite,form)
    stats.update(scope='Frozen Strix stock, synthetic admission. No actions.',console_qualified=False,
                 form=form,suite=suite,steps=64,binary=procedure_warm.BINARY,model=REVISION,
                 ordered_inputs_sha256=ORDERED,checker_sha256=CHECKS,driver_sha256=procedure.sha(Path(__file__)))
    with path.with_suffix('.json').open('x') as out:
        print(json.dumps(stats,indent=2,sort_keys=True),file=out)
    print(suite,form,len(stats['jobs']),flush=True)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cache',type=Path)
    parser.add_argument('suite',choices=SUITES)
    parser.add_argument('form',choices=c.FORMS)
    opt = parser.parse_args()
    run(opt.cache,opt.suite,opt.form)
