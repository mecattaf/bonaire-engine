# SPDX-License-Identifier: GPL-3.0-only
"""Five overlapping continuations around the first sparse attention transition."""
import argparse
import json
from pathlib import Path
import platform
import struct
import subprocess
import tempfile

from . import verify_lab as v, wave_lab as w
from .layer_lab import check, sha

N=2049
TAILS=(1,2,63,64,1)
CAP=8
SLOTS=1920


def fixtures(directory):
    source=Path('../stripe/4096.u32')
    check(sha(source)==json.loads((v.ARCHIVE/'layer/check-4096.json').read_bytes())['input_sha256'])
    rows=source.read_bytes()
    paths=[]
    for i,n in enumerate(TAILS):
        path=directory/f'{i}.u32'
        # Branch 4 repeats branch 0 after four different state lifetimes.
        path.write_bytes(rows[:4*(N+n-1)]+struct.pack('<I',100+i%4))
        paths.append(path)
    check(paths[-1].read_bytes()==paths[0].read_bytes())
    return paths


def run(execute):
    check(platform.node()=='strix-coordinator' and sha(Path('test-wave'))==w.PIN and
          sha(Path('test-verify'))==v.BINARY and sha(Path('test-nested'))==nested_pin())
    result={}
    with tempfile.TemporaryDirectory(dir='.') as tmp:
        files=fixtures(Path(tmp))
        for mode,role in ((0,'serial'),(3,'forced'),(3,'wave')):
            path=Path(f'seam-{role}.jsonl')
            binary='./test-wave' if role=='wave' else './test-verify'
            if execute:
                with path.open('xb') as out,path.with_suffix('.ranks').open('xb') as ranks:
                    subprocess.run([binary,'../source','..','mock',str(N),str(CAP),str(SLOTS),
                                    str(mode),*files],env={'PUPS_RANKS':'1'},stdout=out,stderr=ranks,check=True)
            if role=='wave':
                doc=w.inspect(path,result['forced'])
            else:
                if mode==0:
                    _,*rows=map(json.loads,path.read_bytes().splitlines())
                    refs=[dict(case=f'fixture-{i}',prompt=N+n,prompt_sha256=sha(f),grade='ungraded',
                               terminated=r['stop'],output=r['output'],scores_sha256=r['scores_sha256'])
                          for i,(r,n,f) in enumerate(zip(rows,TAILS,files,strict=True))]
                doc=v.read_run(path,refs,N,mode,SLOTS,cap=CAP)
                doc.update(panel='seam',binary=v.BINARY)
                if mode==0:
                    for ref,r in zip(refs,doc['jobs'],strict=True):
                        ref['rank_sha256']=r['ranks_sha256']
            if mode:
                check(doc['prefix_ranks_sha256']==result['serial']['prefix_ranks_sha256'])
                check(all(j['rejected_blocks']==1 and j['rewound']>=1 for j in doc['jobs']))
            for k in ('scores_sha256','ranks_sha256','stop','positions'):
                check(doc['jobs'][0][k]==doc['jobs'][-1][k])
            result[role]=doc
            print(role,[j['positions'] for j in doc['jobs']],flush=True)
    return dict(scope='Shared Strix. Mixed tails and a partial last group. Synthetic admissions.',
                console_qualified=False,**result)


def nested_pin():
    from references.loyal_calibration.nested import PIN
    return PIN


def refuse():
    check(platform.node()=='strix-coordinator' and sha(Path('test-wave'))==w.PIN and
          sha(Path('test-nested'))==nested_pin())
    tests=[]
    with tempfile.TemporaryDirectory(dir='.') as tmp:
        folder=Path(tmp)
        f=fixtures(folder)
        def probe(name,files,reason,code=3,binary='test-wave',n=N,slots=SLOTS,**env):
            result=subprocess.run(['./'+binary,'../source','..','mock',str(n),'8',str(slots),'0',*files],
                                  capture_output=True,env=env)
            check(result.returncode==code and reason.encode() in result.stderr and
                  b'scores_sha256' not in result.stdout and b'"job"' not in result.stdout)
            tests.append(dict(case=name,binary=binary,exit=code,no_prediction=True))
        long=folder/'long.u32'
        long.write_bytes(f[3].read_bytes()+bytes(4))
        probe('over_64',[f[0],long],'wave suffix length')
        probe('memory',f,'invalid run limit',slots=2048)
        probe('short_group',f,'complete groups required',binary='test-nested')
        probe('different_projects',f[:4],'project prefix length',binary='test-nested')
        for i in range(2):
            f[i].write_bytes(f[i].read_bytes()[:4*(33+i)])
        probe('withdraw',f[:2],'admission withdrawn',40,n=32,PUPS_WAVE_TRIP='1')
    return dict(scope='Strix lab. Synthetic refusals.',console_qualified=False,tests=tests,
                wave=w.PIN,nested=nested_pin())


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run',action='store_true')
    p.add_argument('--negative',action='store_true')
    a=p.parse_args()
    output=refuse() if a.negative else run(a.run)
    with Path('wave-negative.json' if a.negative else 'wave-seam.json').open('x') as out:
        print(json.dumps(output,indent=2,allow_nan=False),file=out)
