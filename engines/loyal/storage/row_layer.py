# SPDX-License-Identifier: GPL-3.0-only
"""Compare model evaluations after exchanging two expert slots for more Engram rows."""
from pathlib import Path
import hashlib
import json
import platform

from engines.loyal.pups.layer_lab import SLOT, check, sha

BINARY='234e9e2232e26ed687cd378f72fd4bc19220441db078e4776788fae137a42f80'


def compare(n,cache):
    check(cache['prompt']==n)
    if n==3306:
        base=Path('../code-tests/layer-1.jsonl')
        prompt=base.parent/'1.u32'
        slots=2048
        ref=json.loads((base.parent/'code.json').read_bytes())['cases'][0]['results'][1]
    else:
        base=Path(f'../stripe/layer-{n}.jsonl')
        prompt=base.parent/f'{n}.u32'
        doc=json.loads((base.parent/f'check-{n}.json').read_bytes())
        ref,=(r for r in doc['results'] if r['name']=='layer')
        slots=ref['slots']
    check(sha(base)==ref['trial_sha256'] and sha(prompt)==cache['input_sha256'])
    old,wide=cache['results'][1:3]
    check(old['sets']==2048 and wide['sets']==8192 and wide['slot_charge']==2)
    path=Path(f'wider-{n}.jsonl')
    width,head,*events=map(json.loads,path.read_bytes().splitlines())
    first,h0,*previous=map(json.loads,base.read_bytes().splitlines())
    check(width==first and width['layer_chunks']==(n+63)//64)
    check(h0['slots']==slots and head['slots']==slots-2 and head['chunk']==64 and
          head['scope']=='Strix lab, synthetic telemetry' and head['policy']==2 and
          head['depth']==4 and not any(head[k] for k in ('direct','aio_overlap','excluded')))
    ranks=sha(path.with_suffix('.ranks'))
    check(ranks==sha(base.with_suffix('.ranks'))==ref.get('raw_rank_sha256',ref.get('raw_ranks_sha256')))
    check(len(events)==len(previous)==2*(cache['feedback']+1))
    scores=hashlib.sha256(''.join(r['scores_sha256'] for r in events[::2]).encode()).hexdigest()
    check(scores==ref['scores_sha256'])
    for a,b in zip(events[1::2],previous[1::2],strict=True):
        check(all(a[k]==b[k] for k in ('positions','top5','logits','input_reads','unique_total')))
        check(not a['console_qualified'] and a['expert_bytes_total']==SLOT*(a['unique_total']-a['hits_total']))
    for group,run in [(old,previous),(wide,events)]:
        check(run[1]['expert_bytes_total']==ref['cold_floor']*SLOT and
              run[1]['engram_bytes_total']==group['prompt_pages']*4096 and
              run[-1]['engram_bytes_total']==(group['prompt_pages']+group['feedback_pages'])*4096)
    def total(row):
        return row['expert_bytes_total']+row['engram_bytes_total']
    return dict(prompt=n,slots_before=slots,slots_after=head['slots'],raw_ranks_sha256=ranks,
                scores_sha256=scores,trial_sha256=sha(path),old_expert_bytes=ref['expert_bytes'],
                expert_bytes=events[-1]['expert_bytes_total'],engram_bytes=events[-1]['engram_bytes_total'],
                saved=total(previous[-1])-total(events[-1]))


if __name__=='__main__':
    check(platform.node()=='strix-coordinator' and sha(Path('test-row-layer'))==BINARY)
    path=Path('row-capacity.jsonl')
    head,*cases=map(json.loads,path.read_text().splitlines())
    table={r['prompt']:r for r in cases}
    rows=[compare(n,table[n]) for n in (443,3306,4096)]
    doc=dict(scope='Strix lab, synthetic admission. Paired layer schedule and larger Engram cache.',
             console_qualified=False,binary=BINARY,capacity_sha256=sha(path),results=rows)
    with Path('row-layer.json').open('x') as out:
        print(json.dumps(doc,indent=2),file=out)
    print([(r['prompt'],r['saved']) for r in rows])
