# SPDX-License-Identifier: GPL-3.0-only
"""Replay prompt expert projection batches from verified native rank traces.

python3 -B -m engines.loyal.pups.group_counts /path/to/stripe 443 2048 4096
An optional --checks directory can hold the check-N.json files separately.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re

import numpy as np

from engines.loyal.plan import CONTEXT, EXPERTS, LAYERS, MIB, SLOT, TOP_K
from .layer_lab import AVAILABLE, BINARY, CHUNK, LAYER, decode

D = 2048
# Contiguous scratch sketch. Reuse the blend in place for rotated input.
# One shared result, one output per route, four mix injections per position,
# then 32-bit expert IDs, routing probabilities and scatter indices.
PER_TOKEN = 4 * (D * (2 + TOP_K) + 4 + 3 * TOP_K)


def require(ok):
    if not ok:
        raise ValueError('inconsistent projection replay')


def memory(n, width):
    """Increment over one 64-position MLP workspace within the layer candidate."""
    residual_reserve = (2 * ((n + CHUNK - 1) // CHUNK) + 4) * MIB
    positions = min(n, width * CHUNK)
    extra = max(0, positions - CHUNK) * PER_TOKEN
    remaining = AVAILABLE - (432 + 3008) * MIB - residual_reserve - extra
    return dict(pending_positions=positions, routed_out_bytes=positions * TOP_K * D * 4,
                group_payload_bytes=positions * PER_TOKEN, additional_payload_bytes=extra,
                full_layer_reserve_bytes=residual_reserve,
                hypothetical_slots=min(4096, max(0, remaining // SLOT)))


def histogram(a):
    return {str(i): int(a[i]) for i in np.flatnonzero(a)}


def project_counts(ids, width):
    """IDs are the eight selected experts per position and layer, prompt only."""
    n = len(ids)
    require(1 <= n <= CONTEXT and 1 <= width <= CONTEXT // CHUNK and
            ids.shape == (n, LAYERS, TOP_K) and ids.dtype == np.uint8)
    span = width * CHUNK
    # The same expert number at two different layers denotes two different slots.
    offsets = np.arange(LAYERS, dtype=np.int32)[:, None] * EXPERTS
    uses = np.zeros(min(n, span) + 1, dtype=np.int64)
    for start in range(0, n, span):
        rows = ids[start:start + span]
        keys = (rows + offsets).ravel()
        freq = np.bincount(keys)
        require(freq.max() <= len(rows))
        counts = np.bincount(freq)
        uses[1:len(counts)] += counts[1:]
    # For each (layer, expert, group), k uses cost floor(k/64) full
    # projections plus at most one partial. Neither feedback nor future
    # layers can share a projection with the current group.
    k = np.arange(len(uses))
    batches = np.zeros(CHUNK + 1, dtype=np.int64)
    np.add.at(batches, k % CHUNK, uses)
    batches[0] = 0
    batches[CHUNK] = (k // CHUNK) @ uses
    passes = int(batches.sum())
    require(passes == int(((k + CHUNK - 1) // CHUNK) @ uses))
    require(int(np.arange(CHUNK + 1) @ batches) == n * LAYERS * TOP_K)
    return dict(chunks=width, distinct_in_groups=int(uses.sum()), decode_passes=passes,
                projection_rows=passes * (1024 + D), max_uses=int(np.flatnonzero(uses)[-1]),
                uses_histogram=histogram(uses), batch_size_histogram=histogram(batches),
                memory=memory(n, width))


def replay(directory, n, checks=None):
    require(type(n) is int and 1 <= n <= CONTEXT)
    receipt = (checks or directory).joinpath(f'check-{n}.json').read_bytes()
    data = json.loads(receipt)
    require(data['console_qualified'] is False and data['stock'] == BINARY and
            data['layer'] == LAYER and re.fullmatch('[a-f0-9]{64}', data['input_sha256']))
    layer, = (r for r in data['results'] if r['name'] == 'layer')
    cold, = (r for r in data['results'] if r['name'] == 'cold')
    feedback = layer['feedback']
    full = (n + CHUNK - 1) // CHUNK
    require(type(feedback) is int and 0 <= feedback <= 63 and n + feedback <= CONTEXT and
            data['traced_rank_rows'] == (n + feedback) * LAYERS and
            layer['chunks'] == full and layer['positions'] == n)
    for key in ('positions', 'feedback', 'ranks_sha256', 'scores_sha256', 'chunk_distinct', 'cold_floor'):
        require(layer[key] == cold[key])
    path = directory / f'layer-{n}.ranks'
    require(path.stat().st_size == (n + feedback) * LAYERS * EXPERTS)
    raw = np.fromfile(path, dtype=np.uint8)
    require(hashlib.sha256(raw).hexdigest() == layer['raw_ranks_sha256'])
    ordered = decode(raw, n, full, feedback)
    require(hashlib.sha256(ordered).hexdigest() == layer['ranks_sha256'])
    ids = ordered[:n, :, :TOP_K].copy()
    del ordered, raw
    groups = {}
    for label, width in [('1', 1), ('2', 2), ('4', 4), ('8', 8), ('full', full)]:
        row = project_counts(ids, width)
        row['saved_passes'] = layer['chunk_distinct'] - row['decode_passes']
        require(row['saved_passes'] >= 0)
        groups[label] = row
    require(groups['1']['saved_passes'] == 0 and
            groups['full']['distinct_in_groups'] == layer['cold_floor'] == layer['prefill_fills'])
    for row in data['results']:
        if str(row['chunks']) in groups:
            require(groups[str(row['chunks'])]['distinct_in_groups'] == row['group_distinct'])
    return dict(prompt=n, feedback_excluded=feedback, routed_uses=n * TOP_K * LAYERS,
                check_sha256=hashlib.sha256(receipt).hexdigest(), input_sha256=data['input_sha256'],
                raw_ranks_sha256=layer['raw_ranks_sha256'], ranks_sha256=layer['ranks_sha256'],
                groups=groups)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('lengths', nargs='+', type=int)
    parser.add_argument('--checks', type=Path)
    args = parser.parse_args()
    require(len(set(args.lengths)) == len(args.lengths))
    out = dict(scope='Offline prefill replay only. No timing, I/O or admission claim.',
               console_qualified=False, layer=LAYER, stock=BINARY, max_batch=CHUNK,
               unit='One pass decodes gate+up and down rows of one expert for up to 64 uses.',
               memory_assumptions=dict(synthetic_available=AVAILABLE, fixed_mib=3008, system_mib=432,
                                       per_token=PER_TOKEN, slot_bytes=SLOT, minimum_slots=512,
                                       note='Illustrative contiguous payload. One chunk already reserved. '
                                            'Excludes padding, allocator, metadata and additional scratch.'),
               traces=[replay(args.directory, n, args.checks) for n in args.lengths])
    print(json.dumps(out, indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
