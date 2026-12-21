"""Strix wave64 check for LoyalAI/loyal-6gb, using the original GGUF."""
import argparse
import ctypes
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from packages.gguf_inventory import Header
from references.fwht import transform_numpy
from tools.compile.lab_hip import Hip

ORIGINAL = 'fd6c4ab8bad7bd626b70c14fe139818b2501c54ced96130672afc01aed8ec079'


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def decode(raw):
    """GGML dequantize_row_tq1_0 byte order. Decode bounded chunks only."""
    data = np.frombuffer(raw, dtype='u1').reshape(-1, 54)
    codes = np.arange(256, dtype=np.uint32)[:, None] * (1, 3, 9, 27, 81)
    digits = (((codes & 255) * 3 >> 8) - 1).astype(np.int8)
    q = np.empty((len(data), 256), dtype=np.int8)
    for begin, end, n, offset in ((0, 32, 5, 0), (32, 48, 5, 160), (48, 52, 4, 240)):
        part = digits[data[:, begin:end], :n].transpose(0, 2, 1)
        q[:, offset:offset+n*(end-begin)] = part.reshape(len(data), -1)
    return q * data[:, 52:].view('<f2').astype(np.float32)


def compare(actual, expected):
    err = actual.astype(np.float64) - expected
    nmse = float(err @ err / (expected @ expected))
    if not 0 <= nmse <= 1e-10:
        raise ValueError(f'failed projection NMSE {nmse}')
    return dict(nmse=nmse, max_abs=float(np.max(np.abs(err))))


def probe(hip, f, tensor, signs):
    width, rows = tensor['dims']
    f.seek(tensor['absolute_offset'])
    raw = f.read(tensor['bytes'])
    if len(raw) != rows * (width // 256) * 54 or width % 1024:
        raise ValueError('invalid native projection extent')
    x = np.random.default_rng(width).standard_normal(width).astype(np.float32)
    expected_x = transform_numpy(x, signs, 1024, inverse=True)
    actual_x = np.full_like(x, np.nan)
    output = np.full(rows, np.nan, dtype=np.float32)
    rotated, y = hip.buffer(actual_x), hip.buffer(output)
    hip.launch('loyal_h1024', width // 1024, 256, [hip.buffer(x), hip.buffer(signs), rotated])
    hip.launch('loyal_tq1_mv', rows, 64, [hip.buffer(np.frombuffer(raw, 'u1')), rotated, y,
                                         ctypes.c_uint(width // 256)])
    hip.read(rotated, actual_x)
    hip.read(y, output)
    hip.release_buffers()
    mismatches = int(np.count_nonzero(actual_x.view(np.uint32) != expected_x.view(np.uint32)))
    if mismatches:
        raise ValueError(f'FWHT differs in {mismatches} components')
    expected = np.empty(rows, dtype=np.float64)
    stride = width // 256 * 54
    for start in range(0, rows, 128):
        chunk = decode(raw[start*stride:(start+128)*stride]).reshape(-1, width)
        expected[start:start+128] = chunk.astype(np.float64) @ expected_x.astype(np.float64)
    return dict(name=tensor['name'], width=width, rows=rows, bytes=len(raw),
                sha256=hashlib.sha256(raw).hexdigest(), rotation_bit_mismatches=mismatches,
                **compare(output, expected))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('lab', type=Path)
    parser.add_argument('gguf', type=Path)
    args = parser.parse_args()
    manifest = args.lab / 'manifest.json'
    lab = json.loads(manifest.read_text())
    module = args.lab / 'kernels.hsaco'
    if (lab['target'] != 'gfx1151' or lab['wavefront_size'] != 64 or lab['feature_defines']
            or lab['source_sha256'] != digest(HERE / 'dense.cl')
            or lab['module_sha256'] != digest(module)):
        raise ValueError('expected matching Strix wave64 module')
    if digest(args.gguf) != ORIGINAL:
        raise ValueError('expected original LoyalAI/loyal-6gb')
    with args.gguf.open('rb') as f:
        inv = Header(f.read(16 << 20)).inventory(args.gguf.stat().st_size)
        meta = inv['metadata']
        if (meta['prism.hadamard.block_size'] != 1024
                or meta['prism.hadamard.sign_mode'] != 'explicit-post'):
            raise ValueError('wrong transform metadata')
        widths = meta['prism.hadamard.sign_widths']
        values = np.asarray(meta['prism.hadamard.sign_values'], dtype=np.float32)
        if values.size != sum(widths) or not np.isin(values, (-1, 1)).all():
            raise ValueError('wrong sign vector')
        signs = dict(zip(widths, np.split(values, np.cumsum(widths)[:-1]), strict=True))
        tensors = [t for t in inv['tensors'] if t['codec'] == 'TQ1_0']
        if {t['name'] for t in tensors} != set(meta['prism.hadamard.weight_names']):
            raise ValueError('unexpected transformed tensor set')
        selected = {}
        for tensor in tensors:
            selected.setdefault(tuple(tensor['dims']), tensor)
        hip = Hip()
        try:
            hip.load(module)
            cases = [probe(hip, f, t, signs[w]) for (w, _), t in selected.items()]
        finally:
            hip.close()
    print(json.dumps(dict(device=hip.name, kernel_sha256=lab['source_sha256'],
                          check_sha256=digest(Path(__file__)), lab_manifest_sha256=digest(manifest),
                          gguf_sha256=ORIGINAL, transformed_tensors=len(tensors),
                          reference='synthetic projection inputs in GGUF column order, F32 FWHT and F64 dot',
                          console_qualified=False, inference_supported=False, cases=cases),
                     indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
