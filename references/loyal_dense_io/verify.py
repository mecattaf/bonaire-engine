"""Full, untied vocabulary check against the upstream ggml C dequantizers."""
import argparse
import ctypes as c
import hashlib
import json
from pathlib import Path

import numpy as np

from packages.gguf_inventory import Header

GGML_REV = '50283ac0e2d0eb3ff3b7b12cbf24cb46ffad9abb'
MODEL_REV = '5a1e0aadca6e25468146e0ef18e1f191102de693'
MODEL_SHA = 'fd6c4ab8bad7bd626b70c14fe139818b2501c54ced96130672afc01aed8ec079'
HEADER_SHA = '80b8f38d0ecda0b0f2c61c8d89c2ead5e20789ed6211e0ee2956c9ebe569a8de'
WIDTH, VOCAB = 5120, 248320
EMBED, HEAD, NORM = 'token_embd.weight', 'output.weight', 'output_norm.weight'


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def tables(inventory):
    by_name = {t['name']: t for t in inventory['tensors']}
    rotated = inventory['metadata']['prism.hadamard.weight_names']
    for name, codec, dims, size in ((EMBED, 'Q2_K', [WIDTH, VOCAB], VOCAB * 1680),
                                    (HEAD, 'Q3_K', [WIDTH, VOCAB], VOCAB * 2200),
                                    (NORM, 'F32', [WIDTH], WIDTH * 4)):
        t = by_name.get(name, {})
        if (name in rotated or t.get('codec') != codec or t.get('dims') != dims
                or t.get('bytes') != size):
            raise ValueError(f'wrong Loyal 6GB table or unexpected transform: {name}')
    return by_name


def native(lib):
    decoder = c.CDLL(str(lib.resolve()))
    args = [c.c_void_p, c.c_size_t, c.c_uint]
    decoder.loyal_embedding_rows.argtypes = args + [c.c_void_p]
    decoder.loyal_head_rows.argtypes = args + [c.c_void_p] * 3
    return decoder


def verify(model, ggml_path, io_path):
    if model.stat().st_size != 6163839520 or sha(model) != MODEL_SHA:
        raise ValueError('expected the exact original LoyalAI/loyal-6gb GGUF')
    with model.open('rb') as f:
        inv = Header(f.read(11121184)).inventory(model.stat().st_size)
    if inv['header_sha256'] != HEADER_SHA:
        raise ValueError('GGUF header mismatch')
    binding = tables(inv)
    oracle = c.CDLL(str(ggml_path.resolve()))
    oracle.ggml_commit.restype = c.c_char_p
    commit = oracle.ggml_commit().decode()
    if len(commit) < 7 or not GGML_REV.startswith(commit):
        raise ValueError('wrong llama.cpp build revision')
    decoder = native(io_path)
    result = dict(model='LoyalAI/loyal-6gb', revision=MODEL_REV, model_sha256=MODEL_SHA,
                  header_sha256=HEADER_SHA, llama_cpp_revision=GGML_REV,
                  ggml_base_sha256=sha(ggml_path), candidate_sha256=sha(io_path),
                  source_sha256=sha(Path(__file__).with_name('dense_io.c')),
                  platform='host-cpu', inference_supported=False, console_qualified=False,
                  scope='GGUF vocabulary weights and one synthetic hidden vector after final norm',
                  tables={})
    # Deterministic final hidden vector, not a model generation. Both paths
    # consume the same FP32 normalized input. Oracle dot products use FP64.
    norm = np.fromfile(model, '<f4', WIDTH, offset=binding[NORM]['absolute_offset'])
    x = np.random.default_rng(42).standard_normal(WIDTH).astype(np.float32)
    eps = inv['metadata']['qwen35.attention.layer_norm_rms_epsilon']
    x = (x / np.sqrt(np.mean(x.astype(np.float64)**2) + eps) * norm).astype('<f4')
    logits = np.empty(VOCAB, dtype='<f4')
    reference = np.empty(VOCAB, dtype='<f8')
    for name, row_bytes, symbol in ((EMBED, 1680, 'dequantize_row_q2_K'),
                                    (HEAD, 2200, 'dequantize_row_q3_K')):
        fn = getattr(oracle, symbol)
        fn.argtypes = [c.c_void_p, c.c_void_p, c.c_int64]
        fn.restype = None
        with model.open('rb') as f:
            f.seek(binding[name]['absolute_offset'])
            for start in range(0, VOCAB, 512):
                rows = min(512, VOCAB - start)
                raw = f.read(rows * row_bytes)
                if len(raw) != rows * row_bytes:
                    raise ValueError('truncated vocabulary table')
                want = np.empty((rows, WIDTH), dtype='<f4')
                got = np.empty_like(want)
                fn(raw, want.ctypes.data, want.size)
                if name == EMBED:
                    status = decoder.loyal_embedding_rows(raw, len(raw), rows, got.ctypes.data)
                else:
                    status = decoder.loyal_head_rows(raw, len(raw), rows, x.ctypes.data,
                                                     logits[start:].ctypes.data, got.ctypes.data)
                    reference[start:start+rows] = np.einsum('ij,j->i', want, x, dtype=np.float64)
                if (status or not np.isfinite(got).all()
                        or not np.array_equal(got.view('<u4'), want.view('<u4'))):
                    raise ValueError(f'{name} failed at tile beginning at row {start}')
        result['tables'][name] = dict(codec=binding[name]['codec'], rows=VOCAB,
                                      values=WIDTH * VOCAB, bit_mismatches=0)
    nmse = float(np.sum((reference - logits)**2) / np.sum(reference**2))
    top = np.argsort(-reference, kind='stable')[:10]
    if not nmse <= 1e-7 or not np.array_equal(top, np.argsort(-logits, kind='stable')[:10]):
        raise ValueError('full head NMSE or ordered top-10 mismatch')
    result.update(nmse=nmse, nmse_limit=1e-7, matching_top10=top.tolist(), status='pass')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('model', type=Path)
    parser.add_argument('ggml', type=Path)
    parser.add_argument('candidate', type=Path)
    a = parser.parse_args()
    print(json.dumps(verify(a.model, a.ggml, a.candidate), indent=2))
