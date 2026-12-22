# SPDX-License-Identifier: GPL-3.0-only
"""Test observed-memory cut points only. No cgroup limit or device proof."""
import json
import os
from pathlib import Path
import platform
import subprocess
from .layer_candidate import check, PINS, MOCK, sha, SLOT, MIB, PREDICTIONS

PRIVATE = '98d21e2e7ba3957b01668ca7bbf1776acbee755335258dd6a1eecb8272f06c37'


def threshold(n):
    check(1<=n<=16384)
    return (3440+4+2*((n+63)//64))*MIB+512*SLOT


def sample(key, path, n, delta):
    available = threshold(n)+delta
    check(path.stat().st_size==4*n)
    run = subprocess.run(['./test-layer-memory','../source','..',MOCK,path,'1'],
                         capture_output=True,env={**os.environ,'PUPS_TEST_AVAILABLE':str(available)})
    row = dict(key=key,n=n,available=available,delta=delta,exit=run.returncode)
    if delta<0:
        check(run.returncode==3 and not run.stdout and run.stderr==b'stopped: layer free memory\n')
        return row
    check(run.returncode==0 and not run.stderr)
    header,result = map(json.loads,run.stdout.splitlines())
    slots = header['slots']
    check(slots==min(4096,512+delta//SLOT) and not result['console_qualified'] and result['positions']==n)
    if key in PREDICTIONS:
        check((result['top5'],result['logits'])==PREDICTIONS[key][-2:])
    else:
        expected = json.loads(Path('../stripe/layer-443.jsonl').read_text().splitlines()[3])
        for k in ('positions','top5','logits','expert_bytes_total','engram_bytes_total','unique_total'):
            check(result[k]==expected[k])
    row.update(slots=slots,printed_top5_match=True,peak_kib=result['peak_kib'],
               margin_after_reserve=available-432*MIB-result['peak_kib']*1024)
    return row


if __name__ == '__main__':
    check(platform.node()=='strix-coordinator' and sha(Path('test-layer-memory'))==PRIVATE
          and sha(Path('layer.o'))==PINS['layer.o'])
    results=[]
    for key,n,delta in [('one',1,[-1,0,SLOT-1,SLOT,4096*SLOT]),('coding',54,[-1,0]),
                        ('443',443,[-1,0]),('16320',16320,[-1])]:
        path = Path(('' if key in PREDICTIONS else '../stripe/')+key+'.u32')
        for d in delta:
            results.append(sample(key,path,n,d))
            print(results[-1],flush=True)
    with Path('boundaries.json').open('x') as out:
        print(json.dumps(dict(scope='Strix synthetic available bytes. No physical memory limit.',
                              console_qualified=False,private_link=PRIVATE,layer_object=PINS['layer.o'],
                              comparisons=results),indent=2),file=out)
