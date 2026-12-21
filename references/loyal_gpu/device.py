"""Small single-stream Strix HIP lab for Pack of Pups. Never loads a console PKRN."""
from collections import Counter
import ctypes as c
import hashlib
import json
from pathlib import Path

import numpy as np

from references.loyal_trace import BASE
from tools.compile.lab_hip import Hip

ROOT = Path(__file__).resolve().parents[2]


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


class Device:
    """One serialized sequence. Reuse disjoint named buffers of fixed size."""
    def __init__(self, path, dense):
        self.path = path
        self.dense = dense
        self.hip = Hip()
        self.modules = []
        self.functions = {}
        self.hashes = {}
        self.buffers = {}
        self.launches = Counter()

    def load(self, name, filename):
        folder = self.path / name
        source = ROOT / 'kernels' / name / filename
        meta = json.loads((folder / 'manifest.json').read_text())
        obj = folder / 'kernels.hsaco'
        if (meta['target'] != 'gfx1151' or meta['wavefront_size'] != 64 or meta['feature_defines']
                or meta['source_sha256'] != digest(source) or meta['module_sha256'] != digest(obj)):
            raise ValueError(f'wrong Strix wave64 source or module for {name}')
        self.hashes[name] = dict(source=meta['source_sha256'], module=meta['module_sha256'])
        module = c.c_void_p()
        self.hip.call('hipModuleLoad', c.byref(module), bytes(obj))
        self.modules.append(module)
        for symbol, record in meta['kernels'].items():
            if symbol in self.functions:
                raise ValueError(f'duplicate entry {symbol}')
            fn = c.c_void_p()
            self.hip.call('hipModuleGetFunction', c.byref(fn), module, symbol.encode())
            self.functions[symbol] = fn, record['local_dims'][0], record['kernarg_schema']

    def launch(self, name, groups, *args):
        fn, local, schema = self.functions[name]
        values = []
        for arg, spec in zip(args, schema, strict=True):
            if spec['value_kind'] == 'by_value' and spec['type_name'] == 'uint':
                if type(arg) is not int or not 0 <= arg < 2**32:
                    raise ValueError(f'bad uint for {name}')
                arg = c.c_uint(arg)
            elif not isinstance(arg, c.c_void_p) or not arg.value:
                raise ValueError(f'expected device pointer for {name}')
            values.append(arg)
        params = (c.c_void_p * len(values))(*[c.cast(c.byref(a), c.c_void_p) for a in values])
        self.hip.call('hipModuleLaunchKernel', fn, groups, 1, 1, local, 1, 1, 0,
                      self.hip.stream, params, None)
        self.launches[name] += 1

    def sync(self):
        self.hip.call('hipStreamSynchronize', self.hip.stream)

    def buffer(self, key, size, data=None):
        if key not in self.buffers:
            init = np.zeros(size, dtype='u1') if data is None else data
            if init.nbytes != size or not init.flags.c_contiguous:
                raise ValueError(f'bad initial data for {key}')
            self.buffers[key] = self.hip.buffer(init), size
        p, actual = self.buffers[key]
        if actual != size:
            raise ValueError(f'changed size for {key}')
        return p

    def write(self, key, values):
        data = np.ascontiguousarray(values)
        dst = self.buffer(key, data.nbytes)
        self.hip.call('hipMemcpy', dst, data.ctypes.data, data.nbytes, 1)
        return dst

    def read(self, key, dtype='<f4'):
        self.sync()
        src, size = self.buffers[key]
        data = np.empty(size // np.dtype(dtype).itemsize, dtype=dtype)
        self.hip.read(src, data)
        return data

    def weight(self, key):
        data = self.dense.tensors[key]
        return self.buffer(key, data.nbytes, data)

    def mv(self, key, x, dst):
        if key in self.dense.tensors:
            table = self.dense.tensors[key]
            if table.dtype != np.uint16:
                raise ValueError(f'expected BF16 for {key}')
            rows, width = table.shape
            kernel, weights = 'loyal_bf16_mv', [self.weight(key)]
        else:
            rows, width = self.dense.meta['shapes'][key]
            q, s = key + '.q', key + '.s'
            if (self.dense.tensors[q].nbytes != rows * width or
                    self.dense.tensors[s].nbytes != rows * width // 64):
                raise ValueError(f'bad U8 planes for {key}')
            kernel, weights = 'loyal_u8_mv', [self.weight(q), self.weight(s)]
        if width % 256 or self.buffers[x][1] != width * 4 or dst == x:
            raise ValueError(f'wrong input width or alias for {key}')
        self.launch(kernel, rows, *weights, self.buffers[x][0], self.buffer(dst, rows * 4), width)
        return self.buffers[dst][0]

    def embed(self, token):
        if not 0 <= token < 248320:
            raise ValueError('invalid token ID')
        table = BASE + 'embed_tokens.weight'
        q = self.write('input codes', self.dense.tensors[table + '.q'].reshape(-1, 2048)[token])
        s = self.write('input scales', self.dense.tensors[table + '.s'].reshape(-1, 16)[token])
        self.launch('loyal_embed', 2, q, s, self.buffer('x', 8192 * 4))

    def close(self):
        self.sync()
        for module in self.modules:
            self.hip.call('hipModuleUnload', module)
        self.hip.close()
