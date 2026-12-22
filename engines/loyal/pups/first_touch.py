# SPDX-License-Identifier: GPL-3.0-only
"""Compare cold buffer allocation, refusal, integrity and one greedy prediction."""
import json
import os
from pathlib import Path
import platform
import resource
import subprocess
import tempfile

from .layer_candidate import PINS, PREDICTIONS
from .layer_lab import check, sha, decode
import numpy as np


def trial(arm, fault, key):
    # wait4 gives one child's peak, including interrupted loads with no stdout.
    binary = Path('test-'+arm)
    path = Path('../layer-build/'+key+'.u32' if key=='one' else '../stripe/443.u32')
    ref = json.loads(Path('../stripe/check-443.json').read_text())
    check(sha(path)==(PINS['one.u32'] if key=='one' else ref['input_sha256']))
    n = path.stat().st_size//4
    env = dict(PUPS_FAULT=fault,PUPS_LAYER_CHUNKS=str((n+63)//64),
               PUPS_SLOTS='2618',PUPS_SCORES='1',PUPS_RANKS='1')
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        with subprocess.Popen(['./'+str(binary),'../source','..','mock',path,'1'],
                              stdout=out,stderr=err,env=env) as proc:
            _,status,usage = os.wait4(proc.pid,0)
            proc.returncode = os.waitstatus_to_exitcode(status)
        out.seek(0)
        err.seek(0)
        raw, detail = out.read(),err.read()
    entry = dict(arm=arm,prompt=n,fault=fault,peak_kib=usage.ru_maxrss,
                 minor_faults=usage.ru_minflt,exit=proc.returncode)
    if fault:
        check(proc.returncode==(40 if fault=='pressure' else 3) and b'top5' not in raw)
        check(detail==b'stopped: cold input verification failed\n')
        return dict(**entry,prediction=False)
    check(not proc.returncode)
    width, header, scores, row = map(json.loads,raw.splitlines())
    check(width['layer_chunks']==(n+63)//64 and header['scope']=='Strix lab, synthetic telemetry'
          and header['slots']==2618 and row['positions']==n and row['console_qualified'] is False)
    decode(np.frombuffer(detail,np.uint8),n,width['layer_chunks'],0)
    if n==1:
        check((row['top5'],row['logits'])==PREDICTIONS[key][-2:])
    else:
        _,_,score,first,*_ = map(json.loads,Path('../stripe/layer-443.jsonl').read_text().splitlines())
        check(scores==score and all(row[k]==first[k] for k in ('top5','logits','expert_bytes_total',
                                                            'unique_total','engram_bytes_total')))
    import hashlib
    return dict(**entry,prediction=True,load_ms=header['load_ms'],scores_sha256=scores['scores_sha256'],
                ranks_sha256=hashlib.sha256(detail).hexdigest())


def main():
    check(platform.node()=='strix-coordinator')
    check(sha(Path('layer.o'))==PINS['layer.o'])
    binaries = {name:sha(Path('test-'+name)) for name in ('zero','deferred')}
    with Path('first-touch.jsonl').open('x') as out:
        print(json.dumps(dict(scope='Strix lab. Instrumented cold reads and synthetic pressure.',
                              console_qualified=False,binaries=binaries,
                              source_sha256=sha(Path(__file__)))),file=out,flush=True)
        reference={}
        for i,(fault,key) in enumerate([('pressure','one'),('short','one'),('corrupt','one'),
                                        ('','one'),('','one'),('','443')]):
            for arm in (list(binaries) if i%2==0 else list(reversed(binaries))):
                row=trial(arm,fault,key)
                if not fault:
                    pair=(row['scores_sha256'],row['ranks_sha256'])
                    check(reference.setdefault(key,pair)==pair)
                print(json.dumps(row,allow_nan=False),file=out,flush=True)
                print(arm,fault,key,row['exit'],row['peak_kib'],row.get('load_ms'),flush=True)


if __name__=='__main__':
    main()
