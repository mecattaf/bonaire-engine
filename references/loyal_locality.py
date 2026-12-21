# SPDX-License-Identifier: GPL-3.0-only
"""Logical file offsets and bandwidth crossovers. No device or model reads."""
from collections import OrderedDict
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import struct
import sys

import numpy as np

from engines.loyal.plan import EXPERTS, LAYERS, SLOT
from references.loyal_dialect import EV, ROLES, PAGE, ngram_ids, page_requests

# Decimal bytes/s, deliberately an outside reference and ideal link shares.
EXTERNAL_SEQUENTIAL = 67_900_000
WIRE = 125_000_000
COLD_FILES = (1806824480, 58710536, 516505600)


def budget(payload, starts, peers):
    """Mean extra positioning cost (ms per run) that exactly ties uncached link time."""
    if not starts:
        return None
    return round(1000*payload*(peers/WIRE - 1/EXTERNAL_SEQUENTIAL)/starts, 6)


def locality(groups, width):
    # The file cursor is at the END of the previous record. A read of the
    # very next record has distance zero. Count one initial positioning per stream.
    keys = [key for group in groups for key in group]
    gaps = [abs(b-a-1)*width for a,b in zip(keys, keys[1:]) if b != a+1]
    starts = int(bool(keys))+len(gaps)
    count = len(keys)
    size = count*width
    return dict(records=count, payload_bytes=size, distinct_records=len(set(keys)),
                adjacent=count-starts, runs=starts, backward=sum(b<a for a,b in zip(keys,keys[1:])),
                median_nonzero_gap_bytes=median(gaps) if gaps else None,
                total_gap_bytes=sum(gaps), break_even_ms_per_run_1=budget(size,starts,1),
                break_even_ms_per_run_4=budget(size,starts,4))


def stream_summary(groups, width):
    rows = [locality([group],width) for group in groups]
    active = [r for r in rows if r['records']]
    return dict(**locality(groups,width), windows=len(groups), windows_with_misses=len(active),
                median_records_per_window=median(r['records'] for r in rows) if rows else None,
                median_nonempty_window_ms_per_run_1=median(r['break_even_ms_per_run_1'] for r in active) if active else None,
                median_nonempty_window_ms_per_run_4=median(r['break_even_ms_per_run_4'] for r in active) if active else None,
                ids_sha256=sha256(b''.join(struct.pack(f'<{len(g)+1}I', len(g), *g)
                                            for g in groups)).hexdigest())


def misses(batches, prompt_chunks, slots):
    """Mirror CPU prefill admission, then touch all hits before inserting LRU misses."""
    resident = set()
    score = [0.]* (EXPERTS*LAYERS)
    decay = .5**(1/min(32.,max(4.,1.5*slots/320.)))
    recent = None
    requests = []
    for i, batch in enumerate(batches):
        missing = []
        if i == prompt_chunks:
            recent = OrderedDict.fromkeys(sorted(resident,key=lambda k:(score[k],k)))
        for layer,ranks in enumerate(batch):
            first = EXPERTS*layer
            ids = sorted({first+int(h) for row in ranks for h in row[:8]})
            if i < prompt_chunks:
                missing.extend(k for k in ids if k not in resident)
                n = len(ranks)
                old = resident.intersection(range(first,first+EXPERTS))
                for k in range(first,first+EXPERTS):
                    score[k] *= decay**n
                for pos,row in enumerate(ranks):
                    w = decay**(n-1-pos)
                    for h in row[:8]:
                        score[first+int(h)] += w
                keep = slots//LAYERS + int(layer < slots%LAYERS)
                resident.difference_update(old)
                resident.update(sorted(old.union(ids), key=lambda k:(-score[k],k))[:keep])
            else:
                new = []
                for key in ids:
                    if key in recent:
                        recent.move_to_end(key)
                    else:
                        new.append(key)
                for key in new:
                    if len(recent) == slots:
                        recent.popitem(last=False)
                    recent[key] = None
                missing.extend(new)
        requests.append(missing)
    return requests


def role_trace(folder,role,params,receipt):
    # Native reports, unlike the independent oracle traces, preserve the
    # exact chunking and 2,701-slot placement used in this experiment.
    raw = (folder/f'{role}.ranks').read_bytes()
    if sha256(raw).hexdigest() != receipt['ranks_sha256']:
        raise ValueError(f'wrong native ranks for {role}')
    header,*positions = [json.loads(x) for x in (folder/f'{role}.results').read_text().splitlines()]
    names = ('chunk','slots','policy')
    if ([header[k] for k in names] != [64,2701,2] or len(positions) != 49 or
            sha256(json.dumps([r['top5'] for r in positions],separators=(',',':')).encode()).hexdigest()
            != receipt['top5_sha256']):
        raise ValueError('wrong policy, geometry or generated tokens')
    data = json.loads((EV/f'roles/{role}.json').read_text())
    prompt = data['prefix_ids']+data['suffix_ids']
    feedback = [row['top5'][0] for row in positions[:-1]]
    if feedback != data['generated_ids'] or len(prompt) != receipt['prompt']:
        raise ValueError('mismatched token sequence')
    sizes = [len(prompt[i:i+64]) for i in range(0,len(prompt),64)]
    nchunks = len(sizes)
    records = np.frombuffer(raw,dtype='u1').reshape(-1,EXPERTS)
    if len(records) != (len(prompt)+48)*LAYERS:
        raise ValueError('wrong rank count')
    batches = []
    at = 0
    for n in sizes + [1]*48:
        batches.append(records[at:at+LAYERS*n].reshape(LAYERS,n,EXPERTS))
        at += LAYERS*n
    bank = misses(batches,nchunks,header['slots'])
    pages = page_requests(ngram_ids(prompt+feedback,*params),len(prompt))
    for k,row in enumerate(positions,nchunks):
        if (row['positions'] != len(prompt)+k-nchunks or
                SLOT*sum(map(len,bank[:k])) != row['expert_bytes_total'] or
                PAGE*sum(map(len,pages[:k])) != row['engram_bytes_total']):
            raise ValueError(f'counter mismatch for {role} at step {k-nchunks}')
    if (sum(map(len,bank[:nchunks])) != receipt['prompt_experts'] or
            sum(map(len,bank[nchunks:])) != receipt['decode_experts'] or
            PAGE*sum(map(len,pages)) != receipt['engram_bytes']):
        raise ValueError(f'native receipt mismatch for {role}')
    return nchunks, bank, pages


def study(folder):
    meta = json.loads((EV/'dialect/study.json').read_text())['metadata']
    params = [np.asarray(meta[k],dtype=np.int64) for k in ('multipliers','head_sizes','offsets')]
    source = json.loads((EV/'native/final.json').read_text())
    roles = {}
    totals = {}
    for role in ROLES:
        receipt = source['roles'][role]
        n,bank,pages = role_trace(folder,role,params,receipt)
        prompt_pages = sorted(set().union(*pages[:n]))
        result = dict(ranks_sha256=receipt['ranks_sha256'],
                      prompt_pages_one_sweep=locality([prompt_pages],PAGE),
                      pages_available_one_chunk_ahead=sum(map(len,pages[1:n])),
                      largest_prompt_page_batch=max(map(len,pages[:n])))
        for name,groups,width in [('bank_prompt',bank[:n],SLOT), ('bank_decode',bank[n:],SLOT),
                                  ('engram_prompt',pages[:n],PAGE), ('engram_decode',pages[n:],PAGE)]:
            summary = stream_summary(groups,width)
            result[name] = summary
            item = totals.setdefault(name,dict(records=0,payload_bytes=0,runs=0,adjacent=0,
                                                total_gap_bytes=0,window_1=[],window_4=[]))
            for key in ('records','payload_bytes','runs','adjacent','total_gap_bytes'):
                item[key] += summary[key]
            for group in groups:
                if group:
                    stat = locality([group],width)
                    for peers in (1,4):
                        item[f'window_{peers}'].append(stat[f'break_even_ms_per_run_{peers}'])
        roles[role] = result
    for item in totals.values():
        for peers in (1,4):
            budgets = item.pop(f'window_{peers}')
            item[f'median_window_ms_per_run_{peers}'] = median(budgets)
            item[f'pooled_ms_per_run_{peers}'] = budget(item['payload_bytes'],item['runs'],peers)
    return dict(scope='Replayed logical offsets in four native role traces. No hardware seek measurements.',
                external_reference_Bps=EXTERNAL_SEQUENTIAL, ideal_shared_wire_Bps=WIRE,
                cold_bytes=list(COLD_FILES), roles=roles, totals=totals)


if __name__ == '__main__':
    print(json.dumps(study(Path(sys.argv[1])),indent=2,allow_nan=False))
