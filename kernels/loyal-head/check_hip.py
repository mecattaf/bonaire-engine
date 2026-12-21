"""One gfx1151 dispatch per verified dense Loyal Q3_K vocabulary matrix."""
import argparse
import ctypes as c
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from packages.gguf_inventory import Header
from references.loyal_dense_io import verify as io
from tools.compile.lab_hip import Hip

CHIPS = '29d7703ed9cdf4e2a8bafc42e838972a6fe6179dbdcacd0dfdad39c1af8092cf'


def reference(ggml, weights, x):
    decode = ggml.dequantize_row_q3_K
    decode.argtypes = [c.c_void_p, c.c_void_p, c.c_int64]
    decode.restype = None
    result = np.empty(io.VOCAB, dtype=np.float64)
    for start in range(0, io.VOCAB, 512):
        rows = min(512, io.VOCAB - start)
        w = np.empty((rows, io.WIDTH), dtype=np.float32)
        decode(weights.ctypes.data + start * 2200, w.ctypes.data, w.size)
        result[start:start+rows] = np.einsum('ij,j->i', w, x, dtype=np.float64)
    return result


def probe(hip, ggml, model, expected_sha):
    if model.stat().st_size != 6163839520 or io.sha(model) != expected_sha:
        raise ValueError('unexpected model size or digest')
    with model.open('rb') as f:
        inv = Header(f.read(11121184)).inventory(model.stat().st_size)
    if inv['header_sha256'] != io.HEADER_SHA:
        raise ValueError('wrong GGUF header')
    table = io.tables(inv)
    weights = np.memmap(model, 'u1', 'r', offset=table[io.HEAD]['absolute_offset'],
                        shape=(io.VOCAB, 2200))
    norm = np.fromfile(model, '<f4', io.WIDTH, offset=table[io.NORM]['absolute_offset'])
    x = np.random.default_rng(42).standard_normal(io.WIDTH).astype(np.float32)
    eps = inv['metadata']['qwen35.attention.layer_norm_rms_epsilon']
    x = (x / np.sqrt(np.mean(x.astype(np.float64)**2) + eps) * norm).astype('<f4')
    actual = np.full(io.VOCAB, np.nan, dtype=np.float32)
    y = hip.buffer(actual)
    hip.launch('loyal_q3k_head', io.VOCAB, 64, [hip.buffer(weights), hip.buffer(x), y])
    hip.read(y, actual)
    hip.release_buffers()
    expected = reference(ggml, weights, x)
    err = actual - expected
    nmse = float(err @ err / (expected @ expected))
    top = np.argsort(-expected, kind='stable')[:10]
    if not 0 <= nmse <= 1e-7 or not np.array_equal(top, np.argsort(-actual, kind='stable')[:10]):
        raise ValueError(f'full vocabulary NMSE or ordered top ten failed, NMSE={nmse}')
    return dict(model_sha256=expected_sha, head_sha256=hashlib.sha256(weights).hexdigest(),
                normalized_input_sha256=hashlib.sha256(x).hexdigest(),
                logits_sha256=hashlib.sha256(actual).hexdigest(), matching_top10=top.tolist(),
                rows=io.VOCAB, width=io.WIDTH, bytes=weights.nbytes,
                nmse=nmse, max_abs=float(np.max(np.abs(err))))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('lab', type=Path)
    parser.add_argument('ggml', type=Path)
    parser.add_argument('original', type=Path)
    parser.add_argument('chips', type=Path)
    args = parser.parse_args()
    manifest = args.lab / 'manifest.json'
    lab = json.loads(manifest.read_text())
    module = args.lab / 'kernels.hsaco'
    if (lab['target'] != 'gfx1151' or lab['wavefront_size'] != 64 or lab['feature_defines']
            or lab['source_sha256'] != io.sha(HERE / 'head.cl')
            or lab['module_sha256'] != io.sha(module)):
        raise ValueError('expected matching Strix wave64 module')
    ggml = c.CDLL(str(args.ggml.resolve()))
    ggml.ggml_commit.restype = c.c_char_p
    rev = ggml.ggml_commit().decode()
    if len(rev) < 7 or not io.GGML_REV.startswith(rev):
        raise ValueError('wrong GGML revision')
    hip = Hip()
    try:
        hip.load(module)
        cases = [probe(hip, ggml, args.original, io.MODEL_SHA), probe(hip, ggml, args.chips, CHIPS)]
    finally:
        hip.close()
    if any(cases[0][k] != cases[1][k] for k in ('head_sha256', 'normalized_input_sha256', 'logits_sha256')):
        raise ValueError('expected identical vocabulary weights and identical synthetic probe outputs')
    print(json.dumps(dict(device=hip.name, kernel_sha256=lab['source_sha256'],
                          check_sha256=io.sha(Path(__file__)), lab_manifest_sha256=io.sha(manifest),
                          dense_io_sha256=io.sha(Path(io.__file__)), ggml_revision=io.GGML_REV,
                          ggml_sha256=io.sha(args.ggml), seed=42, cases=cases,
                          reference='GGML dequantize_row_q3_K, FP64 dots on synthetic final hidden input',
                          console_qualified=False, inference_supported=False, timing_measured=False),
                     indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
