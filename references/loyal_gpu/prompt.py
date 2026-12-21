"""Measure U8 projection reuse across independent prompt positions on Strix."""
import argparse
import json
from pathlib import Path
import statistics

import numpy as np

from engines.loyal.plan import REVISION
from engines.loyal.prepare import verify
from references.loyal_gpu.device import Device, ROOT, digest
from references.loyal_gpu.grouped import BATCH, ROUNDS, measure
from references.loyal_trace import BASE, Dense


def bench(d):
    # The lab module includes the original single-position kernel for comparison.
    d.load('loyal-graph/lab', 'prompt.cl')
    rng = np.random.default_rng(42)
    shapes = {}
    for key, shape in d.dense.meta['shapes'].items():
        if key.startswith(BASE + 'layers.') and key + '.q' in d.dense.tensors:
            shapes.setdefault(tuple(shape), []).append(key)
    cases = []
    for (rows, width), names in sorted(shapes.items()):
        key = sorted(names)[0]
        codes = d.weight(key + '.q')
        scales = d.weight(key + '.s')
        x = rng.standard_normal((8, width), dtype=np.float32)
        reference = []
        for vec in x:
            d.write(f'src{width}', vec)
            d.mv(key, f'src{width}', f'dst{rows}')
            reference.append(d.read(f'dst{rows}'))
        ref = np.stack(reference)
        if not np.isfinite(ref).all():
            raise ValueError(f'nonfinite baseline {key}')
        group = d.write(f'x{width}', x)
        variants = {1: 'loyal_u8_mv', 2: 'prompt_2', 4: 'prompt_4', 8: 'prompt_8'}
        arguments = {}
        timings = {t: [] for t in variants}
        for t, name in variants.items():
            dest = f'y{rows}.{t}'
            out = d.write(dest, np.full(rows*t, np.nan, dtype=np.float32))
            arguments[t] = name, rows, codes, scales, group, out, width
            if t > 1:
                arguments[t] += (rows,)
            d.launch(*arguments[t])
            y = d.read(dest).reshape(t, rows)
            if ref[:t].tobytes() != y.tobytes():
                raise ValueError(f'prompt mismatch at {key}/{t} max {np.abs(ref[:t]-y).max()}')
        for round_id in range(ROUNDS + 1):
            for t in rng.permutation(list(variants)):
                us = measure(d, *arguments[t])
                if round_id:
                    timings[t].append(us)
        cases.append(dict(key=key, rows=rows, width=width, matrices=len(names),
                          median_us={t: statistics.median(times) for t, times in timings.items()},
                          samples_us=timings))
    return dict(device=d.hip.name, revision=REVISION, modules=d.hashes, cases=cases, batch=BATCH,
                rounds=ROUNDS, exact_outputs=True, check_sha256=digest(Path(__file__)),
                timing_sha256=digest(Path(__file__).with_name('grouped.py')),
                projection_sha256=digest(ROOT / 'kernels/loyal-graph/projection.cl'),
                console_qualified=False,
                scope='Strix HIP events. One real weight matrix per shape, synthetic warm inputs.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('lab', type=Path)
    args = parser.parse_args()
    verify(args.source)
    gpu = Device(args.lab, Dense(args.source))
    try:
        print(json.dumps(bench(gpu), indent=2))
    finally:
        gpu.close()
