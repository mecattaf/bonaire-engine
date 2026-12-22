"""CPU-only batched routed MLP for Pack of Pups trace generation.

Inputs and outputs are pre/post routed branch only. Supply the actual top-8
IDs and routing coefficients. The caller owns shared experts and residuals.
"""
from concurrent.futures import ThreadPoolExecutor
import ctypes as c
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

import numpy as np

from engines.loyal.plan import EXPERTS, LAYERS, REVISION, SLOT, TOP_K
from engines.loyal.prepare import ASSETS, PLANES, slices, step_lut
from references.loyal import LEVELS


def _compile():
    with tempfile.TemporaryDirectory() as folder:
        lib = Path(folder) / 'routed.so'
        # This reference uses Clang vector types and needs no host ISA probe.
        # A virtual CPU can expose inconsistent AVX10 feature combinations.
        subprocess.run([os.environ.get('BONAIRE_LOYAL_CLANG', 'clang'), '-std=c11', '-O3',
                        '-ffp-contract=off', '-fno-strict-aliasing',
                        '-Wall', '-Wextra', '-Werror', '-fPIC', '-shared',
                        str(Path(__file__).with_suffix('.c')), '-o', str(lib)], check=True)
        fn = c.CDLL(str(lib)).project
        fn.argtypes = [c.c_void_p] * 3 + [c.c_uint] * 3 + [c.c_void_p] * 4 + [c.c_uint]
        fn.restype = None
        return fn


def _rotate(x, signs):
    y = np.array(x, order='C', dtype=np.float32, copy=True)
    for i in range(9):
        pair = y.reshape(-1, 2, 1 << i)
        a = pair[:, 0].copy()
        pair[:, 0] += pair[:, 1]
        pair[:, 1] = a - pair[:, 1]
    y *= np.float32(1 / np.sqrt(512))
    y *= signs
    return y


class Routed:
    def __init__(self, cache: Path):
        receipt = json.loads((cache / 'receipt.json').read_text())
        if (receipt['revision'] != REVISION or receipt['source_roundtrip'] is not True
                or receipt['sha256'] != ASSETS):
            raise ValueError('verified Pack of Pups cache required')

        def asset(name):
            data = (cache / name).read_bytes()
            if hashlib.sha256(data).hexdigest() != receipt['sha256'][name]:
                raise ValueError(f'changed cache asset {name}')
            return data

        self.hashes = asset('slots.sha256')
        if len(self.hashes) != 32 * LAYERS * EXPERTS:
            raise ValueError('invalid slot count')
        self.bank = np.memmap(cache / 'experts.bin', dtype='u1', mode='r',
                              shape=(LAYERS * EXPERTS, SLOT))
        self.verified = set()
        self.signs = {n: np.frombuffer(asset(f'signs-{n}.f32'), dtype='<f4') for n in (512, 2048)}
        if any(s.size != n or not np.isin(s, (-1, 1)).all() for n, s in self.signs.items()):
            raise ValueError('invalid signs')
        self.lut = step_lut(LEVELS)
        if self.lut.tobytes() != asset('steps.f32'):
            raise ValueError('unexpected quartet lookup table')
        # A quartet can span two 5-trit bytes. The two base-3 contributions
        # occupy disjoint digits, so their sum gives an index in [0,80].
        # Zero the unused entries so the C index stays bounded even if a
        # backing file changes under a previously verified mapping.
        byte = np.arange(256)
        byte[243:] = 0
        self.parts = np.array([[byte // 3**p % 81, byte * 3**(5-p) % 81]
                               for p in range(5)], dtype=np.uint8)
        self.project = _compile()
        self.workers = int(os.environ.get('BONAIRE_LOYAL_THREADS', 12))

    def _multiply(self, key, name, x):
        rows, cols, t, s, r = PLANES[name]
        phase = (key % 64) * rows * cols % 5
        y = np.empty((len(x), rows), dtype=np.float32)
        base = self.bank.ctypes.data + key * SLOT
        self.project(base + t, base + s, base + r, phase, rows, cols,
                     self.parts.ctypes.data, self.lut.ctypes.data, x.ctypes.data,
                     y.ctypes.data, len(x))
        return y

    def __call__(self, layer, inputs, ids, weights):
        x = np.asarray(inputs, dtype=np.float32)
        ids = np.asarray(ids)
        weights = np.asarray(weights, dtype=np.float32)
        if (not isinstance(layer, (int, np.integer)) or not 0 <= layer < LAYERS or x.ndim != 2
                or x.shape[1] != 2048 or not len(x) or ids.shape != (len(x), TOP_K)
                or weights.shape != ids.shape or ids.dtype.kind not in 'ui'
                or np.any(ids < 0) or np.any(ids >= EXPERTS)
                or np.any(np.diff(np.sort(ids, axis=1), axis=1) == 0)
                or not np.isfinite(weights).all() or not np.isfinite(x).all()):
            raise ValueError('invalid routed inputs')
        rotated = _rotate(x, self.signs[2048])
        out = np.empty((ids.size, 2048), dtype=np.float32)
        order = np.argsort(ids, axis=None, kind='stable')
        experts, counts = np.unique(ids, return_counts=True)
        groups = np.split(order, np.cumsum(counts)[:-1])

        def run(item):
            expert, indices = item
            key = int(layer) * EXPERTS + int(expert)
            if key not in self.verified:
                if hashlib.sha256(self.bank[key]).digest() != self.hashes[32*key:32*key+32]:
                    raise ValueError(f'corrupt slot {key}')
                for name in PLANES:
                    t, _, size = slices(name, int(expert))[0]
                    if self.bank[key, t:t+size].max() >= 243:
                        raise ValueError(f'invalid trit code in slot {key}')
                self.verified.add(key)
            gu = self._multiply(key, 'gate_up_proj', rotated[indices // TOP_K])
            gate, up = np.split(gu, 2, axis=1)
            # An FP32 exp above 88.72 overflows to infinity in sigmoid.
            with np.errstate(over='ignore'):
                h = (gate / (1 + np.exp(-gate))) * up
            out[indices] = self._multiply(key, 'down_proj', _rotate(h, self.signs[512]))

        with ThreadPoolExecutor(max_workers=self.workers) as pool:
            list(pool.map(run, zip(experts, groups, strict=True)))
        out *= weights.reshape(-1, 1)
        result = out.reshape(len(x), TOP_K, 2048).sum(axis=1)
        if not np.isfinite(result).all():
            raise ValueError('nonfinite routed output')
        return result
