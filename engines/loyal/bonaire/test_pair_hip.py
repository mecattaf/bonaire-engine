# SPDX-License-Identifier: GPL-3.0-only
"""Compare the paired width-2048 shader against two actual serial Strix HIP calls."""
import argparse
import hashlib
import json
from pathlib import Path
import statistics

import numpy as np

from engines.loyal.plan import REVISION
from engines.loyal.prepare import verify
from references.loyal_gpu.device import Device, digest
from references.loyal_gpu.grouped import BATCH, measure
from references.loyal_trace import BASE, Dense

L = BASE + 'layers.'
CASES = {
    512: (L+'3.self_attn.k_proj',),
    640: (L+'3.self_attn.indexer.index_qk_proj',),
    1024: (L+'1.mlp.shared_expert.gate_proj', L+'1.mlp.shared_expert.up_proj'),
    2048: (L+'1.ple.value_proj',),
    4096: (L+'1.linear_attn.in_proj_z',),
    8192: (L+'1.linear_attn.in_proj_qkv',),
    10240: (L+'1.ple.key_proj', L+'1.ple.value_proj'),
    248320: ('lm_head',),
}


def run(d):
    d.load('loyal-graph', 'projection.cl')
    d.load('loyal-pair', 'pair.cl')
    rng = np.random.default_rng(20261222)
    cases = []
    for rows, names in CASES.items():
        def planes(suffix, width):
            arrays = [d.dense.tensors[k+'.weight.'+suffix].reshape(-1) for k in names]
            data = arrays[0] if len(arrays) == 1 else np.concatenate(arrays)
            if data.nbytes != rows*width:
                raise ValueError(f'bad plane lengths at {rows}')
            return d.buffer((suffix, rows), data.nbytes, data)

        q, s = planes('q', 2048), planes('s', 32)
        # Asymmetric inputs and reversed order catch pointer/second-output errors.
        # The zero vector checks cancellation with all lanes participating.
        x = rng.standard_normal((2,2048),dtype=np.float32)
        x[1] *= np.linspace(-1, 0.25, 2048, dtype=np.float32)
        digest_output = hashlib.sha256()
        for v in (np.stack([x[1],x[0]]), np.stack([x[1],np.zeros_like(x[1])]), x):
            src = [d.write(('src',i), a) for i,a in enumerate(v)]
            outputs = [d.write((rows,i), np.full(rows+16, np.nan, np.float32)) for i in range(4)]
            serial = [('loyal_u8_mv',rows,q,s,src[i],outputs[i],2048) for i in range(2)]
            pair = ('loyal_u8_pair',rows,q,s,*src,*outputs[2:])
            for args in [*serial,pair]:
                d.launch(*args)
            got = np.stack([d.read((rows,i)) for i in range(4)])
            if not np.isfinite(got[:,:rows]).all() or not np.isnan(got[:,rows:]).all():
                raise ValueError(f'nonfinite result or overwritten guard at {rows}')
            if got[:2,:rows].tobytes() != got[2:,:rows].tobytes():
                raise ValueError(f'pair mismatch at {rows}: {np.abs(got[:2,:rows]-got[2:,:rows]).max()}')
            digest_output.update(got[2:,:rows].tobytes())
        timings = {'serial0':[], 'serial1':[], 'pair':[]}
        kernels = dict(zip(timings, [*serial, pair], strict=True))
        for _ in range(5):
            for name in rng.permutation(list(kernels)):
                timings[name].append(measure(d, *kernels[name]))
        med = {name:statistics.median(values) for name,values in timings.items()}
        cases.append(dict(rows=rows, weights=names, output_sha256=digest_output.hexdigest(),
                          median_us=med, samples_us=timings,
                          speedup=(med['serial0']+med['serial1'])/med['pair']))
    return dict(revision=REVISION, device=d.hip.name, modules=d.hashes,
                test_sha256=digest(Path(__file__)), batch=BATCH, rounds=5,
                scope='Strix HIP events on repeated single kernels. Original learned planes, synthetic inputs.',
                timing='Sum of two independent serial medians divided by paired median.',
                output_sets_per_case=3, rows_compared=sum(CASES)*6,
                exact_outputs=True, console_qualified=False, cases=cases)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('lab', type=Path)
    args = parser.parse_args()
    verify(args.source)
    gpu = Device(args.lab,Dense(args.source))
    try:
        print(json.dumps(run(gpu),indent=2))
    finally:
        gpu.close()
