"""Strix wave64 source check. Never load a Bonaire PKRN on a lab GPU."""
import argparse
import ctypes
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from tools.compile.lab_hip import Hip

FILES = {
    'pack.json': '048334d6b7a723d9db3a65e4144795882855d3b39f3005f2f40fb781df437520',
    'experts-00001-of-00004.safetensors': 'a867b67f02043bb5c379671c72bb026c101d522181e3687edc3df4f212dae0b1',
    'expert-steps-00001-of-00004.safetensors': '769b81394c03a01e98af10a94660fc9bca7885e307e9e07905c0836d4ba33736',
}
IDS = [63, 2, 4, 1, 0, 3, 32, 54]


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def read_planes(folder):
    planes = {}
    for filename, sha in FILES.items():
        path = folder / filename
        if digest(path) != sha:
            raise ValueError(f'wrong v2 source {filename}')
        if path.suffix == '.json':
            continue
        with path.open('rb') as f:
            entries = json.loads(f.read(int.from_bytes(f.read(8), 'little')))
            for key, desc in entries.items():
                stem = 'model.language_model.layers.0.mlp.experts.'
                if key.startswith(stem) and not key.endswith('.shape'):
                    start, end = desc['data_offsets']
                    planes[key[len(stem):]] = np.memmap(path, dtype='u1', mode='r',
                                                        offset=f.tell() + start, shape=end - start)
    return json.loads((folder / 'pack.json').read_text()), planes


def unsigned_digits(packed, radix, digits):
    return (packed[:, None].astype(np.int32) // (radix ** np.arange(digits, dtype=np.int32))) % radix


def reference(planes, name, rows, width, expert, activation, levels):
    # Independent unpack on the original plane address, not the staged ABI.
    begin, size = expert * rows * width, rows * width
    packed = planes[name + '.trits'][begin // 5:(begin + size + 4) // 5]
    digits = unsigned_digits(packed, 3, 5).ravel()[begin % 5:begin % 5 + size]
    trits = (digits - 1).reshape(-1, 4)
    nnz = np.maximum(1, np.count_nonzero(trits, axis=1))
    ratio = planes[name + '.ratio'][begin // 16:(begin + size) // 16]
    codes = unsigned_digits(ratio, 4, 4).ravel()
    step = np.clip(1 + levels[codes] / np.sqrt(nnz), 0.125, 2)
    scales = planes[name + '.scale'].view('<f2')[begin // 256:(begin + size) // 256]
    values = trits * (step * scales.repeat(64))[:, None]
    return values.reshape(rows, width) @ activation


def compare(result, ref):
    delta = result - ref
    nmse = float(np.sum(delta**2) / np.sum(ref**2))
    if not np.isfinite(nmse) or nmse > 1e-10:
        raise ValueError(f'failed NMSE {nmse}')
    return {'elements': int(result.size), 'nmse': nmse, 'max_abs': float(np.abs(delta).max())}


def slots(cache):
    # Check each selected record before submitting even this small lab case.
    records = []
    with (cache / 'experts.bin').open('rb') as f, (cache / 'slots.sha256').open('rb') as hashes:
        for i in IDS:
            f.seek(i * 850688)
            hashes.seek(i * 32)
            record = f.read(850688)
            if len(record) != 850688 or hashlib.sha256(record).digest() != hashes.read(32):
                raise ValueError(f'expert record {i} failed checksum')
            records.append(np.frombuffer(record, dtype=np.uint8))
    return np.concatenate(records)


def f32(cache, name, count):
    data = np.fromfile(cache / name, dtype='<f4')
    if data.size != count or not np.isfinite(data).all():
        raise ValueError(f'invalid {name}')
    return data


def projection(hip, pack, planes, cache, bo, lut, x_gpu, ref_x, down):
    name, rows, width = ('down_proj', 2048, 512) if down else ('gate_up_proj', 1024, 2048)
    kernel = 'loyal_down' if down else 'loyal_gate_up'
    offsets = []
    for slot, expert in enumerate(IDS):
        t, s, r = (567040, 776960, 785152) if down else (0, 419584, 435968)
        base = slot * 850688
        offsets.append([base + t, (expert * rows * width) % 5, base + r, (base + s) // 2])

    levels = np.array(pack['levels'], dtype=np.float64)
    signs = np.array(pack['signs'][str(width)], dtype=np.float64)
    h = np.ones((1, 1))
    for _ in range(9):
        h = np.block([[h, h], [h, -h]])
    rotated = (ref_x.reshape(-1, 512) @ (h / np.sqrt(512))).reshape(ref_x.shape) * signs
    expected = np.stack([reference(planes, name, rows, width, expert, rotated[i if down else 0], levels)
                         for i, expert in enumerate(IDS)])

    actual_x = np.full(ref_x.shape, np.nan, dtype=np.float32)
    actual_y = np.full(expected.shape, np.nan, dtype=np.float32)
    a, y = map(hip.buffer, (actual_x, actual_y))
    sign_buffer = hip.buffer(f32(cache, f'signs-{width}.f32', width))
    hip.launch('loyal_fwht', ref_x.size // 512, 256, [x_gpu, sign_buffer, a, ctypes.c_uint(width // 512)])
    hip.launch(kernel, actual_y.size, 64, [bo, bo, bo, hip.buffer(np.array(offsets, dtype=np.uint32)), lut, a, y])
    hip.read(a, actual_x)
    hip.read(y, actual_y)
    result = {'kernel': kernel, 'fwht': compare(actual_x, rotated), 'gemv': compare(actual_y, expected)}
    return y, expected, result


def check(hip, activation, pack, planes, cache):
    arena = slots(cache)
    bo = hip.buffer(arena)
    lut = hip.buffer(f32(cache, 'steps.f32', 4 * 81 * 4))
    x = np.random.default_rng(2048).standard_normal((1, 2048)).astype(np.float32)
    gate_up, ref, gate_case = projection(hip, pack, planes, cache, bo, lut, hip.buffer(x), x, False)
    gate, up = np.split(ref, 2, axis=1)
    intermediate = (gate / (1 + np.exp(-gate))) * up
    actual = np.full(intermediate.shape, np.nan, dtype=np.float32)
    hidden = hip.buffer(actual)
    activation.launch('loyal_silu_up', 16, 256, [gate_up, hidden])
    hip.read(hidden, actual)
    silu = compare(actual, intermediate)

    down, ref_down, down_case = projection(hip, pack, planes, cache, bo, lut, hidden, intermediate, True)
    routes = np.array([59, 52, 45, 37, 29, 21, 10, 3], dtype=np.float32) / 256
    output = np.full(2048, np.nan, dtype=np.float32)
    y = hip.buffer(output)
    activation.launch('loyal_mix', 8, 256, [down, hip.buffer(routes), y])
    hip.read(y, output)
    return {'cases': [gate_case, down_case], 'silu_up': silu, 'routes': routes.tolist(),
            'mix': compare(output, routes @ ref_down), 'slots_sha256': hashlib.sha256(arena).hexdigest()}


def load(hip, lab, source):
    meta = json.loads((lab / 'manifest.json').read_text())
    module = lab / 'kernels.hsaco'
    if (meta['target'] != 'gfx1151' or meta['wavefront_size'] != 64 or
            digest(source) != meta['source_sha256'] or digest(module) != meta['module_sha256']):
        raise ValueError('expected a matching wave64 Strix lab build')
    hip.load(module)
    return digest(lab / 'manifest.json')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('lab', type=Path)
    parser.add_argument('activation_lab', type=Path)
    parser.add_argument('folder', type=Path)
    parser.add_argument('cache', type=Path)
    args = parser.parse_args()
    pack, planes = read_planes(args.folder)
    hip = Hip()
    try:
        lab_hash = load(hip, args.lab, HERE / 'pups.cl')
        activation = Hip()
        try:
            act_hash = load(activation, args.activation_lab, HERE.parent / 'loyal-activation/activation.cl')
            # Both modules run on the same device. Hip.launch synchronizes
            # each dispatch. No intermediate is recomputed or re-uploaded.
            report = check(hip, activation, pack, planes, args.cache)
        finally:
            activation.close()
        report.update(device=hip.name, lab_manifest_sha256=lab_hash, activation_manifest_sha256=act_hash,
                      check_sha256=digest(Path(__file__)), layer=0, experts=IDS, files=FILES,
                      console_qualified=False, reference='packed formula before BF16 export rounding, '
                      'external activation and routes, no shared expert')
        print(json.dumps(report, indent=2))
    finally:
        hip.close()


if __name__ == '__main__':
    main()
