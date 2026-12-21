"""Pack of Pups QSA. Jaguar selector and a tiled GPU gather on the same IDs."""
import argparse
import ctypes as c
import json
from pathlib import Path

import numpy as np

from references.loyal import error_metrics
from references.loyal_index import BUDGET, CONTEXT, GROUP, MAX_IDS, select_ids
from references.loyal_index_native import State, build, select
from references.loyal_gpu.device import Device, digest


def checked_ids(ids, count):
    """The unfinished group is always visible outside the complete-group budget."""
    n = min(count // GROUP * GROUP, BUDGET) + count % GROUP
    if (not 1 <= count <= CONTEXT or ids.shape != (n,) or ids.dtype != np.uint16
            or int(ids[-1]) >= count or np.any(ids[1:] <= ids[:-1])):
        raise ValueError('invalid QSA positions')
    tail = count % GROUP
    if tail and not np.array_equal(ids[-tail:], np.arange(count-tail, count)):
        raise ValueError('missing QSA tail')
    return n


class Index:
    def __init__(self, dev):
        self.dev = dev
        self.lib = build()
        self.by_layer = {}
        self.ids = np.zeros(MAX_IDS, dtype=np.uint16)
        self.sparse_calls = 0

    def append(self, prefix, position):
        if prefix not in self.by_layer:
            norm = [self.dev.dense.get(prefix + k + '_layernorm.weight') for k in ('q', 'k')]
            self.by_layer[prefix] = State(), *norm
        state, q, k = self.by_layer[prefix]
        self.dev.mv(prefix + 'index_qk_proj.weight', 'blend', 'index qk')
        raw = self.dev.read('index qk')
        if raw.shape != (640,) or q.shape != (128,) or k.shape != (128,):
            raise ValueError('invalid QSA projection')
        n = self.lib.loyal_index_append(c.byref(state), position, raw.ctypes.data,
                                       q.ctypes.data, k.ctypes.data, self.ids.ctypes.data)
        if not 1 <= n <= MAX_IDS:
            raise ValueError('native index rejection')
        if n < position + 1:
            self.sparse_calls += 1
        return self.ids[:n]


def tiled(d, query, keys, values, qg, y, ids, count):
    n = checked_ids(ids, count)
    selected = d.buffer('positions', MAX_IDS * 2)
    d.hip.call('hipMemcpy', selected, ids.ctypes.data, n * 2, 1)
    scores = d.buffer('scores', 16 * MAX_IDS * 4)
    partial = d.buffer('partial', 16 * ((MAX_IDS+63)//64) * 260 * 4)
    d.launch('loyal_index_score', 16*n, query, keys, selected, scores, n)
    d.launch('loyal_attn_part', 16*((n+63)//64), scores, values, selected, partial, n)
    d.launch('loyal_attn_merge', 16, partial, qg, y, n)


def check(d):
    rng = np.random.default_rng(42)
    lib = build()
    d.load('loyal-graph-index', 'index.cl')
    index_query = rng.standard_normal((4, 128), dtype=np.float32)
    index_keys = rng.standard_normal((CONTEXT//4, 128), dtype=np.float32)
    q = rng.standard_normal((16, 256), dtype=np.float32)
    qg = rng.standard_normal((16, 512), dtype=np.float32)
    k, v = rng.standard_normal((2, CONTEXT, 2, 256), dtype=np.float32).astype(np.float16)
    buffers = [d.write(name, x) for name, x in zip(('q', 'k', 'v', 'qg'), (q, k, v, qg))]
    y = d.buffer('y', 16 * 256 * 4)
    cases = []
    for count in (1, 4, 63, 64, 65, 512, 2048, 2049, 2050, 2051, 2052, 2055, 8195, 16383, 16384):
        ids, _ = select(lib, count, index_query, index_keys)
        if not np.array_equal(ids, select_ids(index_query, index_keys, count)):
            raise ValueError(f'index mismatch at {count}')
        tiled(d, *buffers, y, ids, count)
        out = d.read('y')
        keys = k[ids].astype(np.float64)
        scores = np.einsum('hwd,thd->hwt', q.astype(np.float64).reshape(2, 8, 256), keys) / 16
        p = np.exp(scores - scores.max(-1, keepdims=True))
        ref = np.einsum('hwt,thd->hwd', p / p.sum(-1, keepdims=True), v[ids].astype(np.float64))
        ref = ref.reshape(16, 256) / (1.0 + np.exp(-qg[:, 256:].astype(np.float64)))
        error = error_metrics(out, ref.ravel())
        if error['nmse'] > 1e-10:
            raise ValueError(f'wrong sparse mix at {count}: {error}')
        cases.append(dict(count=count, selected=len(ids), nmse=error['nmse'], max_abs=error['max_abs']))
    return dict(device=d.hip.name, cases=cases, modules=d.hashes, exact_positions=True,
                reference='Jaguar C vs NumPy IDs. Strix sparse GPU gather vs FP64 on synthetic FP16 KV.',
                console_qualified=False, recall_16k_verified=False, check_sha256=digest(Path(__file__)))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('lab', type=Path)
    args = parser.parse_args()
    gpu = Device(args.lab, None)
    try:
        print(json.dumps(check(gpu), indent=2))
    finally:
        gpu.close()
