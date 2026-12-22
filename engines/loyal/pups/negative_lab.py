# SPDX-License-Identifier: GPL-3.0-only
"""Fail-closed probes for private greedy, cache and CPU experiments. Mock telemetry only."""
import json
from pathlib import Path
import platform
import subprocess
import tempfile

from .crossover import NAMES, PINS
from .verify_lab import BINARY, RELEASE, check, sha


def run():
    check(platform.node()=='strix-coordinator')
    pins={'test-verify':BINARY,'test-release':RELEASE,**{NAMES[a]:PINS[a] for a in 'SXTZ'}}
    for name,pin in pins.items():
        check(sha(Path(name))==pin)
    rows=[]

    def refuse(binary,case,args,code,msg,**env):
        proc=subprocess.run([Path(binary).resolve(),'../source','..',*args],env=env,capture_output=True)
        if proc.returncode!=code or msg.encode() not in proc.stderr:
            raise ValueError((binary,case,proc.returncode,proc.stderr[:200]))
        check(all(key not in proc.stdout for key in (b'top5',b'scores_sha256',b'"stop"',b'"positions"')))
        rows.append(dict(binary=binary,case=case,exit=code,no_prediction=True))

    trial='../stripe/443.u32'
    verify='test-verify'
    args=['mock','0','64','2048','1',trial]
    with tempfile.TemporaryDirectory(dir='.') as tmp:
        def save(key,b):
            out=Path(tmp)/key
            out.write_bytes(b)
            return out
        a=save('a',bytes(8))
        b=save('b',b'\1'+bytes(7))
        refuse(verify,'usage',['bad',*args[1:]],2,'usage')
        refuse(verify,'hot',args,40,'',TEST_HOT='1')
        refuse(verify,'short',[*args[:-1],save('odd',bytes(7))],3,'prompt budget')
        refuse(verify,'oversized',[*args[:-1],save('long',bytes(16321*4))],3,'prompt budget')
        refuse(verify,'too_few_slots',[*args[:3],'511','1',trial],3,'invalid run limit')
        refuse(verify,'slot_budget',[*args[:3],'2048','1','../stripe/16320.u32'],3,'invalid run limit')
        refuse(verify,'out_of_vocab',[*args[:-1],save('id',bytes([255])*4)],3,'input id')
        refuse(verify,'cap',['mock','0','65','2048','1',a],3,'invalid run limit')
        refuse(verify,'missing_prefix',[*args,a],3,'prefix for related jobs only')
        refuse(verify,'prefix',['mock','1','64','2048','1',a,b],3,'prefix mismatch')
        refuse(verify,'withdrawn_after_block',args,40,'admission withdrawn',PUPS_VERIFY_TRIP='1')
        refuse('test-release','withdrawn_after_block',['mock','374','64','2048','1',trial,trial],
               40,'admission withdrawn',PUPS_VERIFY_TRIP='1')
    for arm in 'SXTZ':
        refuse(NAMES[arm],'withdrawn',['mock',trial,'1'],40,'admission withdrawn',
               PUPS_LAYER_TRIP='1',PUPS_LAYER_CHUNKS='7',PUPS_SLOTS='512',
               **({'PUPS_GROUP':'1'} if arm in 'TZ' else {}))
    return dict(scope='Strix mock revocation and malformed input',console_qualified=False,
                binaries=pins,cases=rows)


if __name__=='__main__':
    report=run()
    with Path('refusals.json').open('x') as out:
        print(json.dumps(report,indent=2),file=out)
    print(len(report['cases']))
