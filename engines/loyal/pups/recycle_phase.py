# SPDX-License-Identifier: GPL-3.0-only
"""Read process rollups during feedback, and match the original full-trace digests."""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import subprocess

from qualification.pups_probe import memory
from .layer_lab import LAYER, SLOT, check, sha
from .recycle_lab import capacity


def sample(arm, n):
    recycle = arm=='recycle'
    folder=Path('../stripe')
    receipt=folder/f'check-{n}.json'
    doc=json.loads(receipt.read_bytes())
    ref,=(r for r in doc['results'] if r['name']=='layer')
    slots=ref['slots']
    binary=Path('test-'+arm)
    prompt=folder/f'{n}.u32'
    check(sha(prompt)==doc['input_sha256'] and doc['layer']==LAYER)
    check(arm in ('recycle','layer') and (recycle or sha(binary)==LAYER))
    env=dict(PUPS_SLOTS=str(slots),PUPS_LAYER_CHUNKS=str((n+63)//64),PUPS_RANKS='1',PUPS_SCORES='1')
    cmd=['./'+str(binary),'../source','..','mock',str(prompt),'64']
    if recycle:
        bad=subprocess.run(cmd,capture_output=True,env={**env,'PUPS_LAYER_CHUNKS':'1'})
        check(bad.returncode==3 and not bad.stdout and bad.stderr==b'stopped: recycle requires full-width prefill\n')
    dst=Path(f'{arm}-{n}.ranks')
    readings=[]
    saved=[]
    with dst.open('xb') as err, subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=err,env=env) as proc:
        target=proc.pid,memory.stat(memory.proc(f'{proc.pid}/stat'),proc.pid)[0],memory.namespace(proc.pid)
        for data in proc.stdout:
            r=json.loads(data)
            saved.append(r)
            if 'positions' in r and r['positions']-n in (0,10,25,40):
                snap=memory.snapshot(target)
                readings.append(dict(after_output=r['positions']-n+1,
                                     collection_ns=snap['collection_ns'],
                                     available_kib=snap['meminfo_kib']['MemAvailable'],
                                     **{k:snap['process']['rollup_kib'][k] for k in ('Rss','Anonymous','Swap')}))
        check(proc.wait()==0)
    width,head,*events=saved
    check(width['layer_chunks']==(n+63)//64 and head['slots']==slots and
          head['scope']=='Strix lab, synthetic telemetry' and head['policy']==2)
    if recycle:
        check(events.pop(0)==dict(retired_chunks=width['layer_chunks'],decode_slots=capacity(n,slots)))
    check(len(readings)==4 and all(r['Rss'] for r in readings))
    check(len(events)==102 and sha(dst)==ref['raw_ranks_sha256'])
    scores=hashlib.sha256(''.join(r['scores_sha256'] for r in events[::2]).encode()).hexdigest()
    check(scores==ref['scores_sha256'])
    rows=events[1::2]
    check(all(r['positions']==n+i and not r['console_qualified'] and
              r['expert_bytes_total']==SLOT*(r['unique_total']-r['hits_total']) for i,r in enumerate(rows)))
    check(rows[0]['expert_bytes_total']==ref['cold_floor']*SLOT)
    return dict(arm=arm,prompt=n,slots=slots,scope='Strix lab. Synthetic admission. Asynchronous samples.',
                console_qualified=False,binary_sha256=sha(binary),check_sha256=sha(receipt),
                scores_sha256=scores,raw_ranks_sha256=sha(dst),peak_kib=rows[-1]['peak_kib'],
                shape_refused_before_load=recycle,expert_bytes=rows[-1]['expert_bytes_total'],readings=readings)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('arm',choices=['layer','recycle'])
    p.add_argument('n',type=int,choices=[443,2048,4096,16320])
    opt=p.parse_args()
    check(platform.node()=='strix-coordinator')
    row=sample(opt.arm,opt.n)
    with Path(f'{opt.arm}-{opt.n}.json').open('x') as out:
        print(json.dumps(row,indent=2,allow_nan=False),file=out)
    print(row['arm'],row['prompt'],row['expert_bytes'],[r['Rss'] for r in row['readings']])
