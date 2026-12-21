"""Strix HIP lab for tiled indexed scoring. No model data or production bundle."""
import argparse
import json
from pathlib import Path
import statistics
import tempfile

import numpy as np

from references.loyal_gpu.device import Device, digest
from references.loyal_gpu.grouped import BATCH, ROUNDS, measure
from references.loyal_gpu.pressure import CLANG, FLAGS, ROOT, probe

LAB = 'loyal-graph-index/lab/query_reuse'
VARIANTS = {(1, 1): 'loyal_index_score',
            **{(h, 'group'): f'group4_{h}' for h in (1, 4, 8)},
            **{(h, 1): f'grouped_score_{h}' for h in (2, 4, 8)},
            **{(h, t): f'reuse_{h}x{t}'
               for h, t in ((1, 4), (1, 8), (2, 4), (4, 2), (4, 4), (8, 2), (8, 4))}}


def bench(d):
    rng = np.random.default_rng(42)
    d.load('loyal-graph-index', 'index.cl')
    d.load('loyal-graph-index/lab', 'grouped.cl')
    d.load(LAB, 'reuse.cl')
    q = d.write('query', rng.standard_normal((16, 256), dtype=np.float32))
    k = d.write('keys', rng.standard_normal((16384, 2, 256), dtype=np.float32).astype(np.float16))
    cases = []
    for count in (1, 2, 3, 5, 7, 9, 63, 64, 65, 512, 2048, 2051, 16381, 16382, 16383, 16384):
        tail = count % 4
        blocks = rng.choice(count//4, min(count//4, 512), replace=False)
        rows = np.sort((blocks[:, None]*4 + np.arange(4)).ravel())
        selected = np.append(rows, np.arange(count-tail, count)).astype(np.uint16)
        n = len(selected)
        ids = d.write(f'ids{n}', selected)
        arguments = {}
        for (h, t), name in VARIANTS.items():
            if t == 'group':
                t = 4
                if not np.all(selected == np.repeat(selected[::4], 4)[:n] + np.arange(n) % 4):
                    raise ValueError('invalid four-position groups')
            dest = f'scores{count}.{name}'
            # A sentinel tile catches a missing or misdirected tail store.
            buf = d.write(dest, np.full(n * 16 + 128, np.nan, dtype=np.float32))
            arguments[name] = name, (16//h)*((n+t-1)//t), q, k, ids, buf, n
            d.launch(*arguments[name])
            out = d.read(dest)
            if not np.isfinite(out[:-128]).all() or not np.isnan(out[-128:]).all():
                raise ValueError(f'bad score extent at {count}/{name}')
            if (h, t) == (1, 1):
                reference = out.tobytes()
            if reference != out.tobytes():
                raise ValueError(f'score mismatch at {count}/{name}')
        case = dict(count=count, selected=n, exact_scores=True)
        if count in (1, 64, 512, 2048, 2051, 16383, 16384):
            timings = {name: [] for name in arguments}
            for round_id in range(ROUNDS + 1):
                for name in rng.permutation(list(arguments)):
                    us = measure(d, *arguments[name])
                    if round_id:
                        timings[name].append(us)
            case.update(median_us={i: statistics.median(times) for i, times in timings.items()},
                        samples_us=timings)
        cases.append(case)
    return dict(device=d.hip.name, modules=d.hashes, cases=cases, batch=BATCH, rounds=ROUNDS,
                numpy=np.__version__, check_sha256=digest(Path(__file__)), console_qualified=False,
                scope='Strix HIP events on synthetic warm indexed scores. Includes queue gaps.')


def offline():
    with tempfile.TemporaryDirectory() as tmp:
        evidence = probe(ROOT / 'kernels' / LAB / 'reuse.cl', Path(tmp) / 'reuse')
    if evidence['forbidden'] or any(k['scratch'] for k in evidence['kernels'].values()):
        raise ValueError('unsafe offline compilation')
    return dict(flags=FLAGS, compiler_sha256=digest(Path(CLANG)), evidence=evidence,
                check_sha256=digest(Path(__file__)), console_qualified=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('lab', type=Path)
    parser.add_argument('--offline', action='store_true')
    args = parser.parse_args()
    if args.offline:
        print(json.dumps(offline(), indent=2))
    else:
        gpu = Device(args.lab, None)
        try:
            print(json.dumps(bench(gpu), indent=2))
        finally:
            gpu.close()
