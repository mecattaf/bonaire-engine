# SPDX-License-Identifier: GPL-3.0-only
"""Collect sampled RSS from a same-namespace Strix child. Never run on a console."""
import json
import os
from pathlib import Path
import platform
import subprocess
from qualification.pups_probe import memory
from .layer_memory import check, PRIVATE, MOCK, PINS, sha, threshold, SLOT


def compare(slots):
    n = 443
    prompt = Path('../stripe/443.u32')
    ref = json.loads(Path('../stripe/check-443.json').read_text())
    evidence, = [r for r in ref['results'] if r['name']=='layer']
    trial = Path('../stripe/layer-443.jsonl')
    check(sha(prompt)==ref['input_sha256'] and sha(trial)==evidence['trial_sha256'])
    expected = list(map(json.loads,trial.read_text().splitlines()))[3::2]
    available = threshold(n)+(slots-512)*SLOT
    readings = []
    cmd = ['./test-layer-memory','../source','..',MOCK,prompt,'64']
    with subprocess.Popen(cmd,env={**os.environ,'PUPS_TEST_AVAILABLE':str(available)},
                          stdout=subprocess.PIPE,stderr=subprocess.PIPE) as proc:
        target = proc.pid, memory.stat(memory.proc(f'{proc.pid}/stat'),proc.pid)[0], memory.namespace(proc.pid)
        # One uninterrupted child, no retries. communicate drains both pipes.
        while True:
            try:
                output,err=proc.communicate(timeout=1)
            except subprocess.TimeoutExpired:
                readings.append(memory.snapshot(target))
            else:
                break
        check(proc.returncode==0 and not err)
    header,*body = map(json.loads,output.splitlines())
    check(header['slots']==slots and len(readings)>1)
    for row,r in zip(body,expected,strict=True):
        check(not row['console_qualified'] and all(row[k]==r[k] for k in
              ('positions','top5','logits','input_reads','engram_bytes_total','unique_total')))
    first,last = body[0],body[-1]
    check(first['expert_bytes_total']==evidence['cold_floor']*SLOT)
    for i, current in enumerate(readings):
        memory.report(i,readings[i-1] if i else None,current)
    def max_kib(k):
        nums=[v['process']['rollup_kib'][k] for v in readings]
        return None if None in nums else max(nums)
    events = memory.difference(readings[0]['events'],readings[-1]['events'])
    return dict(slots=slots,available=available,samples=len(readings),
                collect_ns=sum(v['collection_ns'] for v in readings),
                sampled_rss_kib=max_kib('Rss'),sampled_anonymous_kib=max_kib('Anonymous'),
                sampled_anon_huge_kib=max_kib('AnonHugePages'),sampled_swap_kib=max_kib('Swap'),
                peak_kib=last['peak_kib'],major_faults=last['major_faults'],minor_faults=last['minor_faults'],
                prefill_fills=evidence['cold_floor'],feedback_fills=last['expert_bytes_total']//SLOT-evidence['cold_floor'],
                expert_bytes=last['expert_bytes_total'],printed_top5_match=True,
                global_deltas={k:events.get(k) for k in ['pgmajfault','oom_kill','pswpout','pgscan_direct',
                                                          'pgscan_kswapd','workingset_refault_file','thp_fault_fallback']})


if __name__ == '__main__':
    check(platform.node()=='strix-coordinator' and sha(Path('test-layer-memory'))==PRIVATE
          and sha(Path('layer.o'))==PINS['layer.o'])
    with Path('residency.jsonl').open('x') as out:
        print(json.dumps(dict(scope='Strix lab. Synthetic available bytes. Global counters include other tasks.',
                              console_qualified=False,private_link=PRIVATE,layer_object=PINS['layer.o'],
                              prompt=443,predictions=51,sampling='one second, partial process window')),
              file=out,flush=True)
        for slots in (2048,512,2679):
            result=compare(slots)
            print(json.dumps(result),file=out,flush=True)
            print(slots,result['feedback_fills'],result['peak_kib'],flush=True)
