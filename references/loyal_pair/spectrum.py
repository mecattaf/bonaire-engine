# SPDX-License-Identifier: GPL-3.0-only
"""Read-only rank diagnostic for Qwen4 BF16 vs reconstructed Pups v2 attention outputs."""
import argparse
import json
from pathlib import Path

import numpy as np

from engines.loyal.prepare import verify, REVISION
from references.loyal_pair.compare import INDEX, QWEN, SHARDS, TensorFile, digest, require
from references.loyal_trace import BASE, Dense

RANKS = (1, 2, 4, 8, 16, 32, 64)
PAIR = Path(__file__).resolve().parents[2] / 'qualification/evidence/2026-12-21/loyal/pair/all.json'


def energies(delta, sse, ranks=RANKS):
    """Cumulative squared singular values. Never create or save singular vectors."""
    d = np.asarray(delta, dtype=np.float64)
    require(d.ndim == 2 and np.isfinite(d).all() and sse > 0 and
            all(0 < k <= min(d.shape) for k in ranks), 'invalid difference or rank')
    gram = d @ d.T if d.shape[0] <= d.shape[1] else d.T @ d
    roots = np.linalg.eigvalsh(gram)[::-1]
    require(roots[-1] >= -1e-12*sse and np.isclose(roots.sum(), sse, rtol=1e-10, atol=0),
            'spectrum does not match the paired comparison')
    total = np.cumsum(roots.clip(min=0))
    return {str(k): min(float(total[k-1]), float(sse)) for k in ranks}


def groups(rows):
    by_sign = sorted(rows, key=lambda a: a['flips'])
    require(len(by_sign) >= 2 and by_sign[-2]['flips'] > 0, 'missing sign gap')
    _, cut = max((b['flips']/a['flips'], i)
                 for i, (a, b) in enumerate(zip(by_sign, by_sign[1:]), 1) if a['flips'])
    result = {}
    for label, subset in [('lower', by_sign[:cut]), ('higher', by_sign[cut:])]:
        total = sum(row['sse'] for row in subset)
        pooled = {k: sum(row['energy'][k] for row in subset)/total for k in subset[0]['energy']}
        result[label] = dict(layers=sorted(row['layer'] for row in subset), pooled=pooled)
    return result


def compare(original, source):
    pair = json.loads(PAIR.read_bytes())
    index = original / 'model.safetensors.index.json'
    require(pair['qwen'] == QWEN and pair['loyal'] == REVISION and digest(index) == INDEX,
            'unexpected checkpoint pair')
    index = json.loads(index.read_bytes())['weight_map']
    verify(source)
    model = Dense(source)
    files = {}
    rows = []
    for layer in range(40):
        proj = 'self_attn.o_proj' if layer % 4 == 3 else 'linear_attn.out_proj'
        key = f'{BASE}layers.{layer}.{proj}.weight'
        file = index[key]
        if file not in files:
            require(digest(original / file) == SHARDS[file], 'wrong Qwen shard')
            files[file] = TensorFile(original / file)
        bits = files[file].get(key, 'BF16', (2048, 4096))
        x = (bits.astype(np.uint32) << 16).view(np.float32)
        y = model.get(key)
        ref = pair['detail'][key]
        flips = int(np.count_nonzero(((x < 0) & (y > 0)) | ((x > 0) & (y < 0))))
        require(y.shape == x.shape and flips == ref['sign_flips'], 'wrong reconstruction')
        sse = ref['sse']
        energy = energies(y.astype(np.float64) - x, sse)
        rows.append(dict(layer=layer, flips=flips, sse=sse, energy=energy))
        print(layer, round(energy['1']/sse, 6), round(energy['8']/sse, 6), flush=True)
    return dict(qwen=QWEN, loyal=REVISION, pair_sha256=digest(PAIR),
                scope='Per-matrix rank limits on squared weight differences. No training or inference.',
                console_qualified=False, groups=groups(rows), rows=rows)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('original', 'source', 'output'):
        parser.add_argument(name, type=Path)
    opt = parser.parse_args()
    result = compare(opt.original, opt.source)
    with opt.output.open('x') as out:
        print(json.dumps(result, indent=2, allow_nan=False), file=out)
