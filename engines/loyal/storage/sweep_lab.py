# SPDX-License-Identifier: GPL-3.0-only
"""Batch only known prompt IDs. Authenticate pages and compare packet digests at seven lengths."""
import json
from pathlib import Path
import platform
import struct
import subprocess

from engines.loyal.pups.layer_lab import STOP, SLOT, check, sha
from engines.loyal.pups.verify_lab import ARCHIVE
from .row_capacity import sources

REFERENCE=ARCHIVE/'layer/row-capacity.jsonl'
PIN="e5ce962ba29a1de4385da231255b20131a9af1036d1781fca4acaaf1edeccb15"


def evaluate(ref,kind,trial,prompt,pin,digest,volume):
    check(sha(trial)==ref['trial_sha256']==digest and sha(prompt)==ref['input_sha256']==pin)
    ids=prompt.read_bytes()
    n=len(ids)//4
    meta,*data=map(json.loads,trial.read_bytes().splitlines())
    check(meta['chunk']==64 and meta['scope']=='Strix lab, synthetic telemetry')
    choices=[r['top5'][0] for r in data[1::2]]
    check(choices[-1] in STOP and not set(choices[:-1]).intersection(STOP))
    full=ids+b''.join(struct.pack('<I',v) for v in choices[:-1])
    check(n==ref['prompt'] and len(choices)==ref['feedback']+1 and len(full)<16384*4)
    baseline,=(r for r in ref['results'] if r['sets']==2048)
    def run(width):
        return json.loads(subprocess.check_output(['./test-sweep','../pages',str(n),str(width)],input=full))
    results=[]
    for block in sorted(set(min(n,w) for w in (64,512,2048,8192,n))):
        r=run(block)
        check(r['width']==block and r['packets_sha256']==baseline['packets_sha256'])
        if block==64:
            check(all(baseline[k]==r[k] for k in ('prompt_pages','feedback_pages')))
            check(volume==4096*(r['prompt_pages']+r['feedback_pages']))
            history=r['history']
        check(r.pop('history')==history)
        extra=0 if block==64 else (512+192+4)*block
        results.append(dict(**r,transient_payload=extra,slot_equivalent=(extra+SLOT-1)//SLOT))
    return dict(kind=kind,prompt=n,feedback=len(choices)-1,input_sha256=pin,trial_sha256=digest,results=results)


def boundaries():
    checks=[]
    for n,width in [(1,128),(65,128),(129,128),(16384,16384)]:
        ids=[17+i%37 for i in range(n)]
        ids[-min(2,n)]=248044
        if n<16384:
            ids.append(248319)
        data=struct.pack(f'<{len(ids)}I',*ids)
        def run(w):
            return json.loads(subprocess.check_output(['./test-sweep','../pages',str(n),str(w)],input=data))
        base,candidate=run(64),run(width)
        check(base['history']==candidate['history'] and base['packets_sha256']==candidate['packets_sha256'])
        checks.append(dict(n=n,width=width,feedback=len(ids)-n,packets_sha256=base['packets_sha256']))
    return checks


if __name__=='__main__':
    check(platform.node()=='strix-coordinator' and sha(Path('test-sweep'))==PIN)
    header,*refs=map(json.loads,REFERENCE.read_bytes().splitlines())
    check(not header['console_qualified'] and len(refs)==7)
    bad=json.loads(subprocess.check_output(['./test-sweep','../pages','443','0'],
                                          input=Path('../stripe/443.u32').read_bytes()))
    check(bad['unchanged_history'] and bad['zeroed'] and bad['poisoned'] and bad['reads']>=8)
    runs=[]
    for ref,params in zip(refs,sources(),strict=True):
        doc=evaluate(ref,*params)
        print(doc['prompt'],[(r['width'],r['prompt_pages'],r['feedback_pages']) for r in doc['results']],flush=True)
        runs.append(doc)
    with Path('sweep.json').open('x') as out:
        print(json.dumps(dict(scope='Authenticated Strix storage replay. Cold handles, uncontrolled file cache.',
                              console_qualified=False,reference_sha256=sha(REFERENCE),binary=PIN,
                              refusals=bad,boundaries=boundaries(),traces=runs),indent=2),file=out)
