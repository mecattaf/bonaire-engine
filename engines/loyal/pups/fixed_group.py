# SPDX-License-Identifier: GPL-3.0-only
"""Validate the fixed grouped object with private sensor links. Reject live work on compute."""
import argparse
import json
from pathlib import Path
import platform
import subprocess
import tempfile

from .layer_candidate import PINS as BASE, MOCK, PREDICTIONS, refusal
from .verify_lab import ARCHIVE, MIB, SLOT, AVAILABLE, check, sha

PINS={
    'grouped.o':'985567fb528b2456588ef99ad55ca5a6aefab8a4966e2e8fc38b7487dda8038e',
    'pups-group-trial':'4a07859344186226c98dd319b0329d687013ac2ea71732166976cfcfc23991ec',
    'test-group-layer':'6e17c425ca408d829b6d87c7c3d67f61877518bf0ee8870036200b3336615275',
    'test-group-memory':'2d22cc1bbae9442527c1c6a7591011f8e43f64fae383c95005f0de8f1f4e588f',
}
GUARD='pups-group-trial'
TEST='test-group-layer'
MEMORY='test-group-memory'
TRIP='3eda70435a713496bb146a07a5204f945e3dba879d7a6b43924e46483d42c703'


def trip():
    check(sha(Path('test-group-trip'))==TRIP)
    prompt,_,digest=fixture('443')
    p=subprocess.run(['./test-group-trip','../source','..',MOCK,prompt,'1'],
                     capture_output=True,env={})
    check(p.returncode==40 and p.stderr==b'third verified expert batch held through withdrawal\n'
          b'stopped: admission withdrawn\n')
    header,=p.stdout.splitlines()
    check(json.loads(header)['slots']==2566 and b'top5' not in header)
    return dict(test_binary=TRIP,input_sha256=digest,after_verified_batches=3,
                diagnostics=p.stderr.decode().splitlines(),exit=p.returncode,no_prediction=True)


def reserve(n):
    check(1<=n<=16383)
    chunks=(n+63)//64
    return (3440+2*chunks+4+12*min(chunks,8)+8)*MIB


def fixture(key):
    short=key in PREDICTIONS
    n=PREDICTIONS[key][0] if short else int(key)
    path=Path(key+'.u32') if short else Path(f'../stripe/{key}.u32')
    ref=BASE[path.name] if short else json.loads((ARCHIVE/f'layer/check-{key}.json').read_bytes())['input_sha256']
    check(path.stat().st_size==4*n and sha(path)==ref)
    return path,n,ref


def limits():
    path,n,_=fixture('one')
    argv=[MOCK,str(path),'1']
    rows=[refusal(GUARD,'relative',['mock',*argv[1:]],40,''),
          refusal(GUARD,'no_lease',argv,40,'refused'),
          refusal(GUARD,'option',[*argv,'avoid-softirq'],2,'usage'),
          refusal(TEST,'hot',argv,40,'refused',TEST_HOT='1'),
          refusal(TEST,'cap',[*argv[:2],'65'],3,'run limit')]
    with tempfile.TemporaryDirectory(dir='.') as tmp:
        f=Path(tmp)/'extra.u32'
        f.write_bytes(bytes(16321*4))
        rows.append(refusal(TEST,'reply',[MOCK,str(f),'64'],3,'reply budget'))
    for key in ('one','coding','443','4096','16320'):
        f,n,_=fixture(key)
        rows.append(refusal(MEMORY,'short-'+key,[MOCK,str(f),'1'],3,'layer free memory',
                            PUPS_TEST_AVAILABLE=str(reserve(n)+512*SLOT-1)))
    positive=[]
    for key,delta in [('one',0),('one',SLOT-1),('one',SLOT),('one',4096*SLOT),('coding',0),('443',0)]:
        path,n,_=fixture(key)
        available=reserve(n)+512*SLOT+delta
        proc=subprocess.run(['./'+MEMORY,'../source','..',MOCK,path,'1'],capture_output=True,
                            env=dict(PUPS_TEST_AVAILABLE=str(available)),check=True)
        header,r=map(json.loads,proc.stdout.splitlines())
        check(not proc.stderr and header['slots']==min(4096,512+delta//SLOT) and
              not r['console_qualified'] and r['positions']==n and r['peak_kib']*1024+432*MIB<=available)
        if key in PREDICTIONS:
            check((r['top5'],r['logits'])==PREDICTIONS[key][-2:])
        else:
            first=json.loads(Path('../stripe/layer-443.jsonl').read_bytes().splitlines()[3])
            check(all(r[k]==first[k] for k in ('top5','logits','expert_bytes_total','engram_bytes_total')))
        positive.append(dict(case=key,delta=delta,available=available,slots=header['slots'],
                             peak_kib=r['peak_kib'],printed_top5_match=True))
    return dict(refusals=rows,positive=positive)


def evaluate(key,run):
    prompt,n,digest=fixture(key)
    small=key in PREDICTIONS
    output=Path('guard-'+key+'.jsonl')
    if run:
        # Lab controls must not affect the candidate.
        with output.open('xb') as out:
            subprocess.run(['./'+TEST,'../source','..',MOCK,prompt,'1' if small else '64'],
                           stdout=out,check=True,env=dict(PUPS_SCORES='1',PUPS_SLOTS='1',
                           PUPS_GROUP='99',PUPS_LAYER_CHUNKS='0',PUPS_DIRECT='1',PUPS_LAYER_TRIP='1'))
    h,*rows=map(json.loads,output.read_bytes().splitlines())
    slots=min(4096,(AVAILABLE-reserve(n))//SLOT)
    check(h['scope']=='attended grouped prefill, unqualified' and h['slots']==slots and
          h['chunk']==64 and h['depth']==4 and h['context']==16384 and h['policy']==2 and
          not any(h[k] for k in ('excluded','direct','aio_overlap')))
    first,last=rows[0],rows[-1]
    check(last['peak_kib']*1024+432*MIB<=AVAILABLE)
    for i,r in enumerate(rows):
        check(not r['console_qualified'] and r['positions']==n+i and
              r['expert_bytes_total']==SLOT*(r['unique_total']-r['hits_total']))
    if small:
        check(len(rows)==1 and first['hits_total']==0 and
              tuple(first[k] for k in ('positions','unique_total','engram_bytes_total','input_reads',
                                       'top5','logits'))==PREDICTIONS[key])
    else:
        doc=json.loads((ARCHIVE/f'layer/check-{key}.json').read_bytes())
        ref,=(r for r in doc['results'] if r['name']=='layer')
        lab=Path(f'../stripe/layer-{key}.jsonl')
        check(sha(lab)==ref['trial_sha256'] and len(rows)==1+ref['feedback'] and
              first['expert_bytes_total']==ref['cold_floor']*SLOT)
        for a,b in zip(rows,list(map(json.loads,lab.read_bytes().splitlines()))[3::2],strict=True):
            check(all(a[k]==b[k] for k in ('top5','logits','positions','engram_bytes_total','input_reads')))
    return dict(case=key,prompt=n,predictions=len(rows),input_sha256=digest,trial_sha256=sha(output),
                reserve=reserve(n),slots=slots,peak_kib=last['peak_kib'],printed_top5_match=True,
                prefill_fills=first['expert_bytes_total']//SLOT,
                decode_fills=(last['expert_bytes_total']-first['expert_bytes_total'])//SLOT,
                expert_bytes=last['expert_bytes_total'],engram_bytes=last['engram_bytes_total'],
                prefill_ms=first['step_ms'],decode_ms=round(sum(r['step_ms'] for r in rows[1:]),3))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('key',choices=['trip','limits','one','coding','443','4096','16320'])
    p.add_argument('--run',action='store_true')
    a=p.parse_args()
    check(platform.node()=='strix-coordinator' and all(sha(Path(k))==v for k,v in PINS.items()))
    doc=trip() if a.key=='trip' else limits() if a.key=='limits' else evaluate(a.key,a.run)
    doc.update(scope='Strix. Private telemetry links of guarded object. Synthetic availability.',
               console_qualified=False,binaries=PINS)
    with Path('fixed-group-'+a.key+'.json').open('x') as out:
        print(json.dumps(doc,indent=2,allow_nan=False),file=out)
    print(a.key,doc.get('slots'),doc.get('decode_fills'),doc.get('peak_kib'))
