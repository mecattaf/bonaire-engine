"""Small host-only binding for offline comparison of the Jaguar selector."""
import ctypes as c
import os
from pathlib import Path
import subprocess
import tempfile

import numpy as np

from references.loyal_index import CONTEXT, GROUP, HEADS, MAX_IDS, WIDTH

HEADER = Path(__file__).resolve().parents[1] / 'engines/loyal/index.h'


class State(c.Structure):
    _fields_ = [('count', c.c_uint32), ('tail', c.c_float * ((GROUP-1)*WIDTH)),
                ('keys', c.c_float * (CONTEXT//GROUP*WIDTH))]


def build(arch='btver2'):
    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp) / 'index.so'
        subprocess.run([os.environ.get('BONAIRE_LOYAL_CLANG', 'clang'), '-std=c11', '-O3',
                        '-march=' + arch, '-ffp-contract=off', '-fno-math-errno', '-Wall', '-Wextra', '-Wpedantic',
                        '-Werror', '-fPIC', '-shared', str(HEADER.with_suffix('.c')),
                        '-o', str(path), '-lm'], check=True)
        lib = c.CDLL(str(path))
    lib.loyal_index_select.argtypes = [c.c_size_t] + [c.c_void_p] * 4
    lib.loyal_index_append.argtypes = [c.POINTER(State), c.c_size_t] + [c.c_void_p] * 4
    return lib


def select(lib, count, q, k):
    query = np.ascontiguousarray(q, dtype=np.float32)
    keys = np.ascontiguousarray(k, dtype=np.float32)
    if (not 1 <= count <= CONTEXT or query.shape != (HEADS, WIDTH)
            or keys.ndim != 2 or keys.shape[1] != WIDTH or len(keys) < count // GROUP):
        raise ValueError('bad index query')
    ids = np.empty(MAX_IDS, dtype=np.uint16)
    scores = np.empty(count // GROUP, dtype=np.float32)
    n = lib.loyal_index_select(count, query.ctypes.data, keys.ctypes.data, ids.ctypes.data, scores.ctypes.data)
    if not 1 <= n <= MAX_IDS:
        raise ValueError('native index rejection')
    return ids[:n], scores


def append(lib, state, raw, q_weight, k_weight, counts):
    rows = np.ascontiguousarray(raw, dtype=np.float32)
    qn, kn = (np.ascontiguousarray(w, dtype=np.float32) for w in (q_weight, k_weight))
    if (rows.ndim != 2 or rows.shape[1] != WIDTH*(HEADS+1)
            or qn.shape != (WIDTH,) or kn.shape != (WIDTH,)):
        raise ValueError('bad index projection')
    ids = np.empty(MAX_IDS, dtype=np.uint16)
    keep = {}
    for i, row in enumerate(rows, state.count):
        n = lib.loyal_index_append(c.byref(state), i, row.ctypes.data, qn.ctypes.data,
                                   kn.ctypes.data, ids.ctypes.data)
        if not 1 <= n <= MAX_IDS:
            raise ValueError(f'native index rejection at {i}')
        if i+1 in counts:
            keep[i+1] = ids[:n].copy()
    return keep
