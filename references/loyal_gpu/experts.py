"""Bind the C cache to a bounded HIP host-mapped arena. One cache owner."""
import ctypes as c
import os
from pathlib import Path
import subprocess
import tempfile

import numpy as np

from engines.loyal.plan import EXPERTS, LAYERS, SLOT
from engines.loyal.prepare import ASSETS
from references.loyal_gpu.device import ROOT, digest


def native_cache():
    """Use the same readers, slot verification and promotion code as host replay."""
    p, size = c.c_void_p, c.c_size_t
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / 'cache.so'
        src = ROOT / 'engines/loyal'
        subprocess.run([os.environ.get('BONAIRE_LOYAL_CLANG', 'clang'), '-std=c11', '-O3',
                        '-march=btver2', '-Werror', '-Wall', '-Wextra', '-fPIC', '-shared',
                        '-pthread', '-I', str(ROOT / 'common'), str(ROOT / 'common/hash.c'),
                        *(str(src / f'{name}.c') for name in ('bank', 'cache', 'readers')),
                        '-o', str(path)], check=True)
        lib = c.CDLL(str(path))
    lib.loyal_bank_open.argtypes = [c.c_char_p]
    lib.loyal_bank_open.restype = p
    lib.loyal_cache_create_batched.argtypes = [p, size, p, size, p, p, p, c.c_uint]
    lib.loyal_cache_create_batched.restype = p
    lib.loyal_cache_route.argtypes = [p, c.c_uint32, p, p, p]
    lib.loyal_cache_destroy.argtypes = [p]
    lib.loyal_cache_destroy.restype = None
    lib.loyal_bank_close.argtypes = [p]
    lib.loyal_bank_close.restype = None
    lib.loyal_bank_verified_slots.argtypes = [p]
    lib.loyal_bank_verified_slots.restype = c.c_uint64
    return lib


class Experts:
    """A fenced read of the GPU route precedes every cache mutation."""
    def __init__(self, dev, bank, gpu_slots, host_slots, threads):
        if not (8 <= gpu_slots <= 1958 and 0 <= host_slots <= 3625 and threads in (1, 2, 4)):
            raise ValueError('invalid slot or reader budget')
        self.dev = dev
        self.lib = native_cache()
        for name, sha in ASSETS.items():
            if digest(bank / name) != sha:
                raise ValueError(f'wrong expert asset {name}')
        for name in ('signs-2048.f32', 'signs-512.f32', 'steps.f32'):
            dev.write(name, np.fromfile(bank / name, dtype='<f4'))

        self.host = np.empty(host_slots * SLOT, dtype='u1')
        self.mapped = c.c_void_p()
        self.arena = c.c_void_p()
        self.bank = self.lib.loyal_bank_open(bytes(bank))
        self.cache = None
        if not self.bank:
            raise ValueError('bank admission failed')
        try:
            # hipHostMallocMapped | hipHostMallocCoherent, ROCm 7.2.3.
            dev.hip.call('hipHostMalloc', c.byref(self.mapped), c.c_size_t(gpu_slots * SLOT),
                         c.c_uint(0x40000002))
            dev.hip.call('hipHostGetDevicePointer', c.byref(self.arena), self.mapped, c.c_uint(0))
            self.cache = self.lib.loyal_cache_create_batched(
                self.mapped, gpu_slots * SLOT, self.host.ctypes.data, self.host.nbytes,
                self.lib.loyal_bank_read, self.lib.loyal_bank_read_run, self.bank, threads)
            if not self.cache:
                raise ValueError('cache admission failed')
        except Exception:
            self.close()
            raise

    def close(self):
        self.dev.sync()
        self.lib.loyal_cache_destroy(self.cache)
        self.lib.loyal_bank_close(self.bank)
        if self.mapped.value:
            self.dev.hip.call('hipHostFree', self.mapped)

    @property
    def reads(self):
        return self.lib.loyal_bank_verified_slots(self.bank)

    def gather(self, layer, ids):
        if (not 0 <= layer < LAYERS or len(ids) != 8 or len(set(ids)) != 8
                or any(type(e) is not int or not 0 <= e < EXPERTS for e in ids)):
            raise ValueError('invalid route')
        row = np.asarray(ids, dtype='<u4')
        gu, down = np.empty((2, 8, 4), dtype='<u4')
        if self.lib.loyal_cache_route(self.cache, layer, row.ctypes.data, gu.ctypes.data, down.ctypes.data):
            raise ValueError('cache rejected the route')
        return self.dev.write('gate offsets', gu), self.dev.write('down offsets', down)

    def evaluate(self, layer, ids, h, weights):
        d = self.dev
        def ptr(name):
            return d.buffers[name][0]
        rot = d.buffer('routed input', 2048 * 4)
        d.launch('loyal_fwht', 4, h, ptr('signs-2048.f32'), rot, 4)
        gu, down = self.gather(layer, ids)
        tmp = d.buffer('gate up', 8 * 1024 * 4)
        z = d.buffer('routed hidden', 8 * 512 * 4)
        rows = d.buffer('down', 8 * 2048 * 4)
        out = d.buffer('routed', 2048 * 4)
        planes = [self.arena] * 3
        d.launch('loyal_gate_up', 8192, *planes, gu, ptr('steps.f32'), rot, tmp)
        d.launch('loyal_silu_fwht', 8, tmp, ptr('signs-512.f32'), z)
        d.launch('loyal_down', 16384, *planes, down, ptr('steps.f32'), z, rows)
        d.launch('loyal_mix', 8, rows, weights, out)
        return out
