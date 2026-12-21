"""Compare the two Pack of Pups GPU GEMV sources on a CPU with NumPy.

Run as python -m references.loyal_kernel.check CACHE DONOR --clang PATH.
Activations are deterministic synthetic probes. The model slots, lookup
table and signs come from the verified cache. No GPU or full graph runs.
"""
import argparse
import ctypes as c
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

import numpy as np

from engines.loyal.plan import EXPERTS, LAYERS, METADATA, REVISION, SLOT
from engines.loyal.prepare import ASSETS, PLANES, slices, step_lut
from references.loyal import error_metrics, projections, rotate_input

HERE = Path(__file__).resolve().parent
KERNEL = HERE.parents[1] / 'kernels/loyal/pups.cl'


def build(folder, clang):
    # Stop exactly at the second GEMV instantiation. The separate LDS FWHT
    # requires workgroup barriers and is outside this host oracle.
    end = 'GEMV(loyal_down, 2048, 512, 128)\n'
    source, marker, _ = KERNEL.read_text().partition(end)
    if not marker or 'GEMV(loyal_gate_up, 1024, 2048, 0)' not in source:
        raise ValueError('unexpected GEMV source layout')
    source = (source + marker).replace('__attribute__((reqd_work_group_size(64,1,1)))', '')
    (folder / 'gemv.inc').write_text(source)
    lib = folder / 'host.so'
    subprocess.run([clang, '-std=c11', '-O2', '-ffp-contract=off', '-fno-strict-aliasing',
                    '-Wall', '-Wextra', '-Werror', '-fPIC', '-shared', '-I', str(folder),
                    str(HERE / 'host.c'), '-o', str(lib)], check=True)
    fn = c.CDLL(str(lib)).run
    fn.argtypes = [c.c_uint, c.c_uint] + [c.c_void_p] * 5
    fn.restype = c.c_int
    return fn


def check_projection(fn, slots, experts, proj, signs, lut, rng):
    rows, cols, t, s, r = PLANES[proj]
    down = proj == 'down_proj'
    nslots = len(experts)
    if not 1 <= nslots <= 8 or slots.shape != (nslots, SLOT) or slots.dtype != np.uint8:
        raise ValueError('expected one to eight complete slots')
    if lut.shape != (4, 81, 4) or lut.dtype != np.float32 or not np.isfinite(lut).all():
        raise ValueError('invalid quartet lookup table')
    bank = np.ascontiguousarray(slots)
    table = np.ascontiguousarray(lut)
    x = rng.standard_normal((nslots if down else 1, cols), dtype=np.float32)
    rotated = np.stack([rotate_input(v, signs) for v in x])
    descriptors = np.empty((nslots, 4), dtype=np.uint32)
    expected = []
    for i, expert in enumerate(experts):
        phase = (expert % 64) * rows * cols % 5
        base = i * SLOT
        descriptors[i] = (base + t, phase, base + r, (base + s) // 2)
        planes = [bank[i, begin:begin + size] for begin, _, size in slices(proj, expert)]
        planes[1] = planes[1].view('<f2')
        expected.append(projections(*planes, signs, x[i if down else 0], phase=phase))
    actual = np.full((nslots, rows), np.nan, dtype=np.float32)
    if fn(down, nslots, *(a.ctypes.data for a in (bank, descriptors, table, rotated, actual))):
        raise RuntimeError('unexpected wave reduction')
    return [dict(expert=e, phase=int(descriptors[i, 1]),
                 **{k: error_metrics(actual[i], v) for k, v in expected[i].items()})
            for i, e in enumerate(experts)]


def check_cache(fn, cache, donor, layer, experts, seed):
    if not 0 <= layer < LAYERS or not 1 <= len(set(experts)) == len(experts) <= 8:
        raise ValueError('invalid layer or duplicate/empty/oversized expert set')
    if any(not 0 <= e < EXPERTS for e in experts):
        raise ValueError('expert id out of range')
    raw = (donor / 'pack.json').read_bytes()
    if hashlib.sha256(raw).hexdigest() != METADATA['pack.json']:
        raise ValueError('unexpected pack metadata')
    meta = json.loads(raw)
    receipt = json.loads((cache / 'receipt.json').read_text())
    if (receipt['revision'] != REVISION or receipt['source_roundtrip'] is not True
            or receipt['sha256'] != ASSETS):
        raise ValueError('source roundtrip required')
    hashes = (cache / 'slots.sha256').read_bytes()
    if hashlib.sha256(hashes).hexdigest() != receipt['sha256']['slots.sha256']:
        raise ValueError('changed slot hashes')
    slots = np.empty((len(experts), SLOT), dtype=np.uint8)
    with (cache / 'experts.bin').open('rb') as f:
        for i, expert in enumerate(experts):
            k = layer * EXPERTS + expert
            f.seek(k * SLOT)
            if f.readinto(slots[i]) != SLOT or hashlib.sha256(slots[i]).digest() != hashes[32*k:32*k+32]:
                raise ValueError('corrupt expert slot')
    lut = step_lut(meta['levels'])
    if lut.tobytes() != (cache / 'steps.f32').read_bytes():
        raise ValueError('changed lookup table')
    rng = np.random.default_rng(seed)
    cases = {}
    for proj, (_, cols, *_) in PLANES.items():
        signs = np.asarray(meta['signs'][str(cols)], dtype='<f4')
        if signs.tobytes() != (cache / f'signs-{cols}.f32').read_bytes():
            raise ValueError('changed signs')
        cases[proj] = check_projection(fn, slots, experts, proj, signs, lut, rng)
    return dict(revision=REVISION, layer=layer, seed=seed, numpy=np.__version__,
                kernel_sha256=hashlib.sha256(KERNEL.read_bytes()).hexdigest(),
                host_sha256=hashlib.sha256((HERE / 'host.c').read_bytes()).hexdigest(),
                check_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                reference_sha256=hashlib.sha256((HERE.parent / 'loyal.py').read_bytes()).hexdigest(),
                slot_hashes_sha256=receipt['sha256']['slots.sha256'],
                scope='CPU GEMV source emulation, synthetic inputs with NumPy FWHT',
                gpu_executed=False, inference_supported=False, cases=cases)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cache', type=Path)
    parser.add_argument('donor', type=Path)
    parser.add_argument('--clang', default='clang')
    parser.add_argument('--layer', type=int, default=0)
    parser.add_argument('--experts', nargs='+', type=int, default=[0, 1, 2, 3, 4, 64, 128, 255])
    parser.add_argument('--seed', type=int, default=42)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as d:
        fn = build(Path(d), args.clang)
        report = check_cache(fn, args.cache, args.donor, args.layer, args.experts, args.seed)
        report['compiler'] = subprocess.check_output([args.clang, '--version'], text=True).splitlines()[0]
        print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
