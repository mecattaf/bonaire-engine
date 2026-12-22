# SPDX-License-Identifier: GPL-3.0-only
"""Cold grouped prompt followed by single-position LRU with a one-time increase in capacity."""
import argparse
from collections import OrderedDict
from hashlib import sha256
import json
from pathlib import Path
import struct

import numpy as np

from engines.loyal.plan import EXPERTS, LAYERS, MIB, SLOT, TOP_K
from engines.loyal.pups.fixed_group import reserve
from engines.loyal.pups.layer_lab import AVAILABLE, CHUNK, LAYER, decode
from engines.loyal.pups.recycle_lab import capacity
from engines.loyal.pups.verify_lab import ARCHIVE
from .replay import quota

RECYCLED = 'b13479bd19d3d7986d218d26f4c299e7363a605df4a1097e5d53acc2485d19e2'
LENGTHS = (443, 4096, 16320)
BASE = 3440*MIB


def require(cond):
    if not cond:
        raise ValueError('inconsistent growth replay')


def limits(n, available=AVAILABLE):
    require(type(n) is int and 1 <= n < 16384 and type(available) is int)
    start = min(4096, (available-reserve(n))//SLOT)
    target = min(4096, (available-BASE)//SLOT)
    require(512 <= start <= target)
    return start, target


def pack(keys):
    return struct.pack(f'<{len(keys)}I', *keys)


def prefill(ids, slots, width):
    """All groups but the last pin the complete active layer. Score in 64-ID chunks."""
    require(512 <= slots <= 4096 and 1 <= width <= 8 and len(ids) > 0
            and ids.shape == (len(ids), LAYERS, TOP_K) and ids.dtype == np.uint8)
    half = min(32., max(4., 1.5*slots/(LAYERS*TOP_K)))
    decay = .5**(1./half)
    powers = [decay**t for t in range(CHUNK+1)]
    misses = []
    unique = 0
    queue = []
    for layer in range(LAYERS):
        offset = layer*EXPERTS
        scores = [0.] * EXPERTS
        seen = set()
        for start in range(0, len(ids), width*CHUNK):
            group = ids[start:start+width*CHUNK, layer, :]
            keys = set(group.tobytes())
            unique += len(keys)
            misses.extend(offset+k for k in sorted(keys-seen))
            seen.update(keys)
            for i in range(0, len(group), CHUNK):
                chunk = group[i:i+CHUNK]
                scores = [score*powers[len(chunk)] for score in scores]
                for t, row in enumerate(chunk):
                    weight = powers[len(chunk)-1-t]
                    for key in row.tobytes():
                        scores[key] += weight
        # The 256-slot reserve ends only at the subsequent transfer to LRU.
        count = quota(slots-EXPERTS, layer)
        keep = sorted(seen, key=lambda x: (-scores[x], x))[:count]
        queue.extend((scores[x], offset+x) for x in keep)
    order = [key for _,key in sorted(queue)]
    require(len(order) <= slots-EXPERTS)
    return order, dict(prefill_fills=len(misses), unique_total=unique,
                       hits_total=unique-len(misses), resident=len(order),
                       prefill_misses_sha256=sha256(pack(misses)).hexdigest(),
                       initial_lru_sha256=sha256(pack(order)).hexdigest())


def feedback(order, ids, slots):
    """Look up all eight keys before admitting that layer's misses. No speculative fills."""
    require(len(order) == len(set(order)) <= slots <= 4096 and slots >= 512
            and ids.shape == (len(ids), LAYERS, TOP_K) and ids.dtype == np.uint8)
    lru = OrderedDict.fromkeys(order)
    misses = []
    by_step = []
    first_full = None
    for step, token in enumerate(ids, 1):
        before = len(misses)
        for layer, row in enumerate(token):
            absent = []
            for expert in sorted(row.tobytes()):
                key = layer*EXPERTS + expert
                if key in lru:
                    lru.move_to_end(key)
                else:
                    absent.append(key)
            for key in absent:
                if len(lru) == slots:
                    lru.popitem(last=False)
                lru[key] = None
            misses.extend(absent)
        if first_full is None and len(lru) == slots:
            first_full = step
        by_step.append(len(misses)-before)
    return dict(decode_slots=slots, decode_fills=len(misses), by_step=by_step,
                first_full_step=first_full, final_resident=len(lru),
                decode_misses_sha256=sha256(pack(misses)).hexdigest())


def read_trace(folder, old):
    n = old['prompt']
    receipt = (ARCHIVE/f'layer/check-{n}.json').read_bytes()
    require(sha256(receipt).hexdigest() == old['check_sha256'])
    doc = json.loads(receipt)
    ref, = (r for r in doc['results'] if r['name']=='layer')
    steps = ref['feedback']
    chunks = (n+CHUNK-1)//CHUNK
    require(doc['layer']==LAYER and doc['console_qualified'] is False
            and chunks==ref['chunks'] and 0 < steps==old['feedback'] <= 63
            and n==ref['positions'] and old['scores_sha256']==ref['scores_sha256'])
    ranks = folder/f'layer-{n}.ranks'
    require(ranks.stat().st_size == (n+steps)*LAYERS*EXPERTS)
    raw = np.fromfile(ranks, dtype=np.uint8)
    require(sha256(raw).hexdigest()==ref['raw_ranks_sha256']==old['raw_ranks_sha256'])
    ordered = decode(raw, n, chunks, steps)
    require(sha256(ordered).hexdigest() == ref['ranks_sha256'])
    return ordered[:,:,:TOP_K].copy(), ref, doc['input_sha256']


def replay(folder, old):
    n = old['prompt']
    ids, ref, digest = read_trace(folder, old)
    prompt, tail = ids[:n], ids[n:]
    # Calibrate against both ungrouped arms at their actual initial limits.
    initial = old['slots']
    order, head = prefill(prompt, initial, 1)
    original = feedback(order, tail, initial)
    recycle = feedback(order, tail, capacity(n,initial))
    require(initial == ref['slots'] and recycle['decode_slots'] == old['decode_slots']
            and head['prefill_fills'] == old['prefill_fills'] == ref['cold_floor']
            and head['unique_total'] == ref['chunk_distinct']
            and original['decode_fills'] == old['old_decode_fills'] == ref['decode_fills']
            and recycle['decode_fills'] == old['decode_fills'])
    start, target = limits(n)
    order, head = prefill(prompt, start, 8)
    require(head['prefill_fills'] == ref['cold_floor'])
    # These policies differ only after the prompt finishes. No extra reads at transition.
    arms = dict(fixed=start, chunk_reuse=capacity(n,start),
                retain_64_mib=max(start,(AVAILABLE-BASE-64*MIB)//SLOT), full=target)
    results = {}
    for name, slots in arms.items():
        require(start <= slots <= target)
        value = feedback(order, tail, slots)
        fills = value['decode_fills']
        value.update(extra_payload=(slots-start)*SLOT, unused_budget=AVAILABLE-BASE-slots*SLOT,
                     expert_bytes=(head['prefill_fills']+fills)*SLOT)
        if name != 'fixed':
            fixed = results['fixed']
            value.update(saved_fills=fixed['decode_fills']-fills,
                         first_difference=next((i for i,(a,b) in enumerate(
                             zip(fixed['by_step'],value['by_step'],strict=True),1) if a!=b),None))
        results[name] = value
    return dict(prompt=n, feedback=len(tail), input_sha256=digest, prefill_slots=start,
                reserve=reserve(n), check_sha256=old['check_sha256'],
                raw_ranks_sha256=ref['raw_ranks_sha256'], ranks_sha256=ref['ranks_sha256'],
                scores_sha256=ref['scores_sha256'], **head, results=results,
                checked_layer=dict(initial=initial, fixed_fills=original['decode_fills'],
                                   reuse_slots=recycle['decode_slots'], reuse_fills=recycle['decode_fills']))


def study(folder):
    data = (ARCHIVE/'layer/recycled.json').read_bytes()
    require(sha256(data).hexdigest()==RECYCLED)
    old = json.loads(data)
    require(old['console_qualified'] is False)
    runs = {r['prompt']:r for r in old['results']}
    return dict(scope='Offline prediction of logical expert fills. Synthetic available bytes.',
                console_qualified=False, available=AVAILABLE, base=BASE, slot_bytes=SLOT,
                recycled_sha256=RECYCLED, traces=[replay(folder,runs[n]) for n in LENGTHS])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stripe',type=Path)
    args = parser.parse_args()
    print(json.dumps(study(args.stripe), indent=2, allow_nan=False))
