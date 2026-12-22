# SPDX-License-Identifier: GPL-3.0-only
"""Cross-check Engram packet digests across storage-only builds on Strix."""
from pathlib import Path
import json
import platform
import struct
import subprocess
from engines.loyal.pups.layer_lab import STOP, SLOT, check, sha

WIDTHS=(0,11,13,15,16)


def sources():
    for length in (443,2048,4096,16320):
        base=Path('../stripe')
        doc=json.loads((base/f'check-{length}.json').read_bytes())
        ref,=(r for r in doc['results'] if r['name']=='cold')
        yield 'log',base/f'cold-{length}.jsonl',base/f'{length}.u32',doc['input_sha256'],ref['trial_sha256'],ref['eng_bytes']
    base=Path('../code-tests')
    for case in json.loads((base/'code.json').read_bytes())['cases']:
        count=case['files']
        ref=case['results'][0]
        yield 'code',base/f'pups-{count}.jsonl',base/f'{count}.u32',case['prompt_sha256'],ref['trial_sha256'],ref['engram_bytes']


def evaluate(kind,trial,prompt,pin,digest,volume):
    check(sha(trial)==digest and sha(prompt)==pin)
    ids=prompt.read_bytes()
    n=len(ids)//4
    meta,*data=map(json.loads,trial.read_bytes().splitlines())
    check(meta['chunk']==64 and meta['scope']=='Strix lab, synthetic telemetry')
    rows=data[1::2]
    choices=[r['top5'][0] for r in rows]
    check(choices[-1] in STOP and not set(choices[:-1]).intersection(STOP))
    full=ids+b''.join(struct.pack('<I',v) for v in choices[:-1])
    check(len(full)//4==rows[-1]['positions'] and len(full)<16384*4)
    results=[]
    for bits in WIDTHS:
        raw=subprocess.check_output([f'./test-rows-{bits or 11}','../pages',str(n),'on' if bits else 'off'],input=full)
        r=json.loads(raw)
        check(r['sets']==(1<<bits if bits else 0) and r['bytes']==145*r['sets'])
        if bits==11:
            check(r['prompt_pages']*4096==rows[0]['engram_bytes_total'] and
                  (r['prompt_pages']+r['feedback_pages'])*4096==volume)
        extra=max(0,r['bytes']-296960)
        results.append(dict(**r,slot_charge=(extra+SLOT-1)//SLOT))
    check(len({r['packets_sha256'] for r in results})==1)
    return dict(kind=kind,prompt=n,feedback=len(choices)-1,input_sha256=pin,trial_sha256=digest,results=results)


if __name__=='__main__':
    check(platform.node()=='strix-coordinator')
    with Path('row-capacity.jsonl').open('x') as out:
        print(json.dumps(dict(scope='Strix authenticated storage only. No inference, synthetic trace replay.',
                              console_qualified=False,binaries={str(b):sha(Path(f'test-rows-{b}')) for b in WIDTHS[1:]})),
              file=out,flush=True)
        for args in sources():
            row=evaluate(*args)
            print(json.dumps(row),file=out,flush=True)
            print(row['prompt'],[(r['prompt_pages'],r['feedback_pages']) for r in row['results']],flush=True)
