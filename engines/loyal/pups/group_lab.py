# SPDX-License-Identifier: GPL-3.0-only
"""Compare grouped SIMD execution to a checked layer-major run, including feedback."""
import argparse
import hashlib
import json
from pathlib import Path
import platform

from .layer_lab import AVAILABLE, MIB, SLOT, check, sha
from .group_counts import replay

BINARY = 'd3484041b73e14c7b82d489d39d1e1533a013f2bf3ca4e3de4351b12d53d6d3a'


def compare(directory, n, groups):
    check(platform.node()=='strix-coordinator' and sha(directory/'../group-build/test-group')==BINARY)
    proof = replay(directory,n)
    check(sha(directory/f'{n}.u32')==proof['input_sha256'])
    baseline = json.loads((directory/f'check-{n}.json').read_text())
    reference, = (r for r in baseline['results'] if r['name']=='layer')
    feedback = reference['feedback']
    results = []
    check(groups and len(set(groups))==len(groups))
    for group in groups:
        data = directory/f'group-{n}-{group}.jsonl'
        plan, width, header, *events = map(json.loads,data.read_text().splitlines())
        check(plan==dict(group=group,group_bytes=(12*group+8)*MIB))
        check(width['layer_chunks']==(n+63)//64 and width['extra_bytes']==reference['extra_bytes'])
        check(header['scope']=='Strix lab, synthetic telemetry' and header['policy']==2 and
              header['chunk']==64 and header['depth']==4 and header['slots']==(1920 if n==16320 else 2048) and
              header['context']==16384 and not any(header[k] for k in ('direct','aio_overlap','excluded')))
        check(3440*MIB+width['extra_bytes']+plan['group_bytes']+header['slots']*SLOT<=AVAILABLE)
        check(len(events)==2*(feedback+1)+1)
        stats = events.pop(2)
        expected = proof['groups'][str(group)]
        check(stats['batches']==expected['decode_passes'])
        scores = ''.join(r['scores_sha256'] for r in events[::2])
        check(hashlib.sha256(scores.encode()).hexdigest()==reference['scores_sha256'])
        check(sha(data.with_suffix('.ranks'))==proof['raw_ranks_sha256'])
        rows = events[1::2]
        for i,r in enumerate(rows):
            check(r['positions']==n+i and not r['console_qualified'] and
                  r['unique_total']==expected['distinct_in_groups']+320*i and
                  r['expert_bytes_total']==SLOT*(r['unique_total']-r['hits_total']))
        first,last = rows[0],rows[-1]
        check(first['expert_bytes_total']==reference['cold_floor']*SLOT)
        check(last['engram_bytes_total']==reference['eng_bytes'])
        if reference['slots']==header['slots']:
            check(last['expert_bytes_total']==reference['expert_bytes'])
        results.append(dict(**plan,**stats,slots=header['slots'],trial_sha256=sha(data),
                            prefill_ms=first['step_ms'],mlp_ms=first['mlp_ms_total'],
                            exposed_ms=first['blocked_ms_total'],peak_kib=last['peak_kib'],
                            expert_bytes=last['expert_bytes_total'],prefill_fills=reference['cold_floor'],
                            decode_fills=last['expert_bytes_total']//SLOT-reference['cold_floor']))
    check(len({r['decode_fills'] for r in results})==1)
    return dict(scope='Strix lab, synthetic availability. One trial per width, shared CPU.',
                console_qualified=False,binary=BINARY,prompt=n,feedback=feedback,
                scores_sha256=reference['scores_sha256'],raw_ranks_sha256=proof['raw_ranks_sha256'],
                check_sha256=proof['check_sha256'],results=results)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('n',type=int)
    p.add_argument('groups',nargs='+',type=int,choices=(1,2,4,8))
    o = p.parse_args()
    saved = compare(o.directory,o.n,o.groups)
    with o.output.open('x') as out:
        print(json.dumps(saved,indent=2,allow_nan=False),file=out)
    print([(r['group'],r['batches'],r['mlp_ms']) for r in saved['results']])
