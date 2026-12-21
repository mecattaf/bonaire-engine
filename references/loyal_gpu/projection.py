"""Isolate packed U8 and BF16 kernels on real weights with external inputs."""
import argparse
import json
from pathlib import Path

import numpy as np

from engines.loyal.prepare import verify
from references.loyal import error_metrics
from references.loyal_trace import BASE, Dense
from references.loyal_gpu.device import Device, digest


def check(gpu):
    d = gpu.dense
    emb = [0, 727, 248319]
    for token in emb:
        gpu.embed(token)
        expected = np.tile(d.get(BASE + 'embed_tokens.weight', [token]), (4, 1))
        if not np.array_equal(expected.ravel(), gpu.read('x')):
            raise ValueError('input embedding mismatch')
    rng = np.random.default_rng(42)
    cases = []
    layers = (BASE + 'layers.0.', BASE + 'layers.1.ple.', BASE + 'layers.3.self_attn.')
    keys = sorted(k for k in d.meta['shapes'] if (k.startswith(layers) or k == 'lm_head.weight')
                  and k + '.q' in d.tensors)
    keys += sorted(k for k, v in d.tensors.items() if k.startswith(layers) and v.ndim == 2 and v.dtype == np.uint16)
    for name in keys:
        native = name in d.tensors
        rows, width = d.tensors[name].shape if native else d.meta['shapes'][name]
        x = rng.standard_normal(width, dtype=np.float32)
        src, dst = f'x{width}', f'y{rows}'
        gpu.write(src, x)
        gpu.mv(name, src, dst)
        y = gpu.read(dst)
        if native:
            ref = d.get(name).astype(np.float64) @ x
        else:
            ref = np.concatenate([d.get(name, slice(r, r + 4096)).astype(np.float64) @ x
                                  for r in range(0, rows, 4096)])
        error = error_metrics(y, ref)
        if error['nmse'] > 1e-10:
            raise ValueError(f'{name} projection NMSE {error}')
        cases.append(dict(name=name, rows=rows, width=width, encoding='BF16' if native else 'U8',
                          nmse=error['nmse'], max_abs=error['max_abs']))
    return dict(cases=cases, exact_input_rows=emb, device=gpu.hip.name, launches=gpu.launches,
                modules=gpu.hashes, console_qualified=False, check_sha256=digest(Path(__file__)),
                driver_sha256=digest(Path(__file__).with_name('device.py')),
                reference='FP64 matvec after BF16 donor expansion')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('lab', type=Path)
    args = parser.parse_args()
    verify(args.source)
    gpu = Device(args.lab, Dense(args.source))
    try:
        gpu.load('loyal-graph', 'projection.cl')
        print(json.dumps(check(gpu), indent=2))
    finally:
        gpu.close()
