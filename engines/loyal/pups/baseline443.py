# SPDX-License-Identifier: GPL-3.0-only
"""Replay ordinary policy 2 at every possible capacity for the seven-chunk input."""
import argparse
import hashlib
import json
from pathlib import Path
import platform

import numpy as np

from .layer_lab import BINARY, CHUNK, EXPERTS, LAYERS, SLOT, check, decode, sha
from .replay import measure


def replay(root):
    check(platform.node() == 'strix-coordinator')
    check(sha(root/'../layer-build/test-pups') == BINARY)
    receipt = root/'check-443.json'
    doc = json.loads(receipt.read_bytes())
    check(not doc['console_qualified'] and doc['stock'] == BINARY)
    check(doc['input_sha256'] == sha(root/'443.u32'))
    cold, = (r for r in doc['results'] if r['name'] == 'cold')
    n = cold['positions']
    check(n == 443 and cold['chunk_distinct'] == 25913 and cold['cold_floor'] == 7689)
    ranks = root/'cold-443.ranks'
    check(sha(ranks) == cold['raw_ranks_sha256'])
    raw = np.fromfile(ranks, dtype=np.uint8)
    norm = decode(raw, n, 1, cold['feedback'])
    check(hashlib.sha256(norm).hexdigest() == cold['ranks_sha256'])
    prefix = raw[:n*LAYERS*EXPERTS]
    # measure separates prefill from feedback. One real feedback step suffices.
    chunks = [norm[i:min(i+CHUNK,n)].transpose(1,0,2) for i in range(0,n,CHUNK)]
    chunks.append(norm[n:n+1].transpose(1,0,2))
    hits = [cold['chunk_distinct'] - measure(chunks, 1, slots, 'admit')['prompt_misses']
            for slots in range(256,4097)]
    check(all(0 <= h <= 18224 for h in hits))
    prefix_hash = hashlib.sha256(prefix).hexdigest()
    header, scores, first, *_ = map(json.loads,(root/'cold-443.jsonl').read_text().splitlines())
    check(header['slots'] == cold['slots'] == 2618 and
          first['expert_bytes_total'] == SLOT*cold['prefill_fills'])
    samples = []
    for slots in (256,2048,2618,2701):
        path = root/(f'baseline-{slots}.jsonl' if slots != 2618 else 'cold-443.jsonl')
        head, score, row, *tail = map(json.loads,path.read_text().splitlines())
        if slots != 2618:
            check(not tail and sha(path.with_suffix('.ranks')) == prefix_hash)
        check(head['scope']=='Strix lab, synthetic telemetry' and head['slots']==slots and
              head['context']==16384 and head['chunk']==64 and head['depth']==4 and
              head['policy']==2 and not any(head[k] for k in ('direct','aio_overlap','excluded')))
        check(score == scores and not row['console_qualified'])
        check(all(row[k]==first[k] for k in ('positions','top5','logits','input_reads',
                                             'unique_total','engram_bytes_total')))
        check(row['hits_total']==hits[slots-256] and
              row['expert_bytes_total']==SLOT*(25913-row['hits_total']))
        samples.append(dict(slots=slots,hits=row['hits_total'],trial_sha256=sha(path)))
    return dict(scope='Offline policy replay, 443 inputs, first prediction only. Four native lab checks.',
                console_qualified=False,stock=BINARY,check_sha256=sha(receipt),
                input_sha256=doc['input_sha256'],ranks_prefix_sha256=prefix_hash,
                first_scores_sha256=scores['scores_sha256'],samples=samples,
                minimum_slots=256,maximum_slots=4096,hits=hits)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory',type=Path)
    p.add_argument('output',type=Path)
    o = p.parse_args()
    saved = replay(o.directory)
    with o.output.open('x') as out:
        print(json.dumps(saved,separators=(',',':'),allow_nan=False),file=out)
    print(saved['samples'])
    print(min(saved['hits']),max(saved['hits']))
