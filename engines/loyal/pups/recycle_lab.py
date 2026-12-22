# SPDX-License-Identifier: GPL-3.0-only
"""After the readout, test reusing dead chunk storage for feedback misses."""
import argparse
import hashlib
import json
from pathlib import Path
import platform

from .layer_lab import SLOT, check, sha

BINARY = 'f89ca168b19f8a8c07bc449b45d15d982a78cc201a271e984752bb55faea1522'


def capacity(n,slots):
    check(1<=n<=16384 and 512<=slots<=4096)
    return min(4096,slots+sum(min(64,n-i)*8192*4//SLOT for i in range(0,n,64)))


def compare(directory, n):
    check(platform.node()=='strix-coordinator' and sha(directory/'../recycle-build/test-recycle')==BINARY)
    receipt = directory/f'check-{n}.json'
    base = json.loads(receipt.read_text())
    check(not base['console_qualified'] and base['input_sha256']==sha(directory/f'{n}.u32'))
    ref, = (r for r in base['results'] if r['name']=='layer')
    slots = ref['slots']
    data = directory/f'recycle-{n}-{slots}.jsonl'
    width, header, extra, *events = map(json.loads,data.read_text().splitlines())
    check(width['layer_chunks']==(n+63)//64 and width['extra_bytes']==ref['extra_bytes'])
    check(header['scope']=='Strix lab, synthetic telemetry' and header['policy']==2 and
          header['chunk']==64 and header['depth']==4 and header['slots']==slots and
          header['context']==16384 and not any(header[k] for k in ('direct','aio_overlap','excluded')))
    check(extra==dict(retired_chunks=width['layer_chunks'],decode_slots=capacity(n,slots)))
    check(len(events)==2*(ref['feedback']+1))
    scores = ''.join(r['scores_sha256'] for r in events[::2])
    check(hashlib.sha256(scores.encode()).hexdigest()==ref['scores_sha256'])
    check(sha(data.with_suffix('.ranks'))==ref['raw_ranks_sha256'])
    rows = events[1::2]
    for i,r in enumerate(rows):
        check(r['positions']==n+i and not r['console_qualified'] and
              r['unique_total']==ref['chunk_distinct']+320*i and
              r['expert_bytes_total']==SLOT*(r['unique_total']-r['hits_total']))
    first,last = rows[0],rows[-1]
    check(first['expert_bytes_total']==ref['cold_floor']*SLOT and last['engram_bytes_total']==ref['eng_bytes'])
    return dict(prompt=n,feedback=ref['feedback'],scores_sha256=ref['scores_sha256'],
                raw_ranks_sha256=ref['raw_ranks_sha256'],check_sha256=sha(receipt),
                trial_sha256=sha(data),slots=slots,**extra,old_peak_kib=ref['peak_kib'],
                peak_kib=last['peak_kib'],old_expert_bytes=ref['expert_bytes'],
                expert_bytes=last['expert_bytes_total'],prefill_fills=ref['cold_floor'],
                old_decode_fills=ref['decode_fills'],
                decode_fills=last['expert_bytes_total']//SLOT-ref['cold_floor'])


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('prompts',nargs='+',type=int)
    o = p.parse_args()
    saved = dict(scope='Strix lab, synthetic availability, same prefill slot count. No device.',
                 console_qualified=False,binary=BINARY,results=[compare(o.directory,n) for n in o.prompts])
    with o.output.open('x') as out:
        print(json.dumps(saved,indent=2,allow_nan=False),file=out)
    print([(r['prompt'],r['old_decode_fills'],r['decode_fills']) for r in saved['results']])
