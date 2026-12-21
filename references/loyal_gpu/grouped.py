"""Measure grouped-query key reuse in isolation on a Strix wave64 stream."""
import argparse
import ctypes as c
import json
from pathlib import Path
import statistics

import numpy as np

from references.loyal_gpu.device import Device, digest

BATCH = 48
ROUNDS = 9


def measure(d, name, groups, *values):
    """HIP events around repeated launches with one prepared argument block."""
    fn, local, _ = d.functions[name]
    h = d.hip
    args = [c.c_uint(a) if type(a) is int else a for a in values]
    params = (c.c_void_p * len(args))(*(c.cast(c.byref(a), c.c_void_p) for a in args))
    start, end = c.c_void_p(), c.c_void_p()
    try:
        for ev in (start, end):
            h.call('hipEventCreate', c.byref(ev))
        h.call('hipEventRecord', start, h.stream)
        for _ in range(BATCH):
            h.call('hipModuleLaunchKernel', fn, groups, 1, 1, local, 1, 1, 0, h.stream, params, None)
        h.call('hipEventRecord', end, h.stream)
        h.call('hipEventSynchronize', end)
        ms = c.c_float()
        h.call('hipEventElapsedTime', c.byref(ms), start, end)
        return ms.value * 1000 / BATCH
    finally:
        for ev in (start, end):
            if ev.value:
                h.call('hipEventDestroy', ev)


def bench(d):
    rng = np.random.default_rng(42)
    d.load('loyal-graph-index', 'index.cl')
    d.load('loyal-graph-index/lab', 'grouped.cl')
    q = d.write('query', rng.standard_normal((16, 256), dtype=np.float32))
    k = d.write('keys', rng.standard_normal((16384, 2, 256), dtype=np.float32).astype(np.float16))
    variants = {1: 'loyal_index_score', **{i: f'grouped_score_{i}' for i in (2, 4, 8)}}
    cases = []
    for count in (1, 64, 512, 2048, 2051, 16383, 16384):
        tail = count % 4
        blocks = rng.choice(count//4, min(count//4, 512), replace=False)
        rows = np.sort((blocks[:, None]*4 + np.arange(4)).ravel())
        selected = np.append(rows, np.arange(count-tail, count)).astype(np.uint16)
        n = len(selected)
        ids = d.write(f'ids{n}', selected)
        arguments = {}
        timings = {i: [] for i in variants}
        for width, name in variants.items():
            dest = f'scores{count}.{width}'
            buf = d.write(dest, np.full(n * 16, np.nan, dtype=np.float32))
            arguments[width] = name, 16*n//width, q, k, ids, buf, n
            d.launch(*arguments[width])
            out = d.read(dest)
            if width == 1:
                if not np.isfinite(out).all():
                    raise ValueError('bad baseline')
                reference = out.tobytes()
            if reference != out.tobytes():
                raise ValueError(f'grouped score mismatch at {count}/{width}')
        for round_id in range(ROUNDS + 1):
            for width in rng.permutation(list(variants)):
                us = measure(d, *arguments[width])
                if round_id:
                    timings[width].append(us)
        cases.append(dict(count=count, selected=n, median_us={i: statistics.median(times)
                          for i, times in timings.items()}, samples_us=timings))
    return dict(device=d.hip.name, modules=d.hashes, cases=cases, batch=BATCH, rounds=ROUNDS,
                exact_scores=True, check_sha256=digest(Path(__file__)), console_qualified=False,
                scope='Strix HIP events, synthetic warm score only. Includes queue gaps.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('lab', type=Path)
    args = parser.parse_args()
    gpu = Device(args.lab, None)
    try:
        print(json.dumps(bench(gpu), indent=2))
    finally:
        gpu.close()
