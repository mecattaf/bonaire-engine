"""CPU consumers for Bonsai 2B's tied, Hadamard-v2 vocabulary table.

This is a distinct block-512 fixture, not an extension of the qualified 9B
block-4096 primitive. Only the exact packed PTQ decoder/head walk are shared.
No transformer layers or GPU execution are implemented here.
"""
import math
import numpy as np
from references.io_paths import decode_packed_tile, vocabulary_logits


def transform_v2(values, signs, *, inverse=False):
    """Block-diagonal normalized H512; forward H(Dx), inverse D(Hx)."""
    x = np.asarray(values, dtype=np.float32)
    s = np.asarray(signs, dtype=np.float32)
    if (x.ndim != 1 or x.size not in (2048, 6144) or s.shape != x.shape
            or not np.isfinite(x).all() or not np.isin(s, (-1, 1)).all()):
        raise ValueError('Bonsai2B requires its full 2048/6144-wide sign vector')
    x = x.reshape(-1, 512).copy()
    s = s.reshape(x.shape)
    if not inverse:
        x *= s
    x *= np.float32(1 / math.sqrt(512))
    h = 1
    while h < 512:
        v = x.reshape(-1, 2 * h)
        left, right = v[:, :h].copy(), v[:, h:].copy()
        v[:, :h], v[:, h:] = left + right, left - right
        h *= 2
    if inverse:
        x *= s
    return x.reshape(-1)


def tied_embedding_rows(weights, record, token_ids, signs):
    if (record['name'] != 'token_embd.weight' or record['dims'] != [2048, 248320]
            or record['codec'] != 'PTQ1_0'
            or record['layout'] != 't1p-tile64-block128-word7-lane64'
            or record['row_permutation'] is not None
            or record['import_action'] not in ('identity', 'source_order')):
        raise ValueError('complete source-order Bonsai2B tied table required')
    tile_bytes = 64 * 2048 // 128 * 28
    decoded, output = [], []
    for token in token_ids:
        if type(token) is not int or not 0 <= token < 248320:
            raise ValueError('token outside the published vocabulary')
        weights.seek(record['offset'] + (token // 64) * tile_bytes)
        raw = weights.read(tile_bytes)
        if len(raw) != tile_bytes:
            raise ValueError('tied vocabulary tile truncated')
        row = decode_packed_tile(raw, 2048)[token % 64].copy()
        decoded.append(row)
        output.append(transform_v2(row, signs, inverse=True))
    return np.asarray(decoded, dtype=np.float32), np.asarray(output, dtype=np.float32)


def tied_head_inputs(hidden, norm_weights, signs, epsilon):
    x, w = np.asarray(hidden, dtype=np.float32), np.asarray(norm_weights, dtype=np.float32)
    if (x.shape != (2048,) or w.shape != x.shape or not np.isfinite(w).all()
            or not np.isfinite(x).all() or not math.isfinite(epsilon) or epsilon <= 0):
        raise ValueError('complete finite Bonsai2B final norm required')
    denominator = np.float32(math.sqrt(float(np.mean(x * x, dtype=np.float32)) + epsilon))
    normalized = (x / denominator * w).astype(np.float32)
    return normalized, transform_v2(normalized, signs)


def tied_vocabulary_logits(weights, embedding_record, transformed_inputs):
    # The head is an alias of the latent embedding table. No inverse transform
    # is applied to stored rows, and no second weight allocation is necessary.
    if embedding_record['name'] != 'token_embd.weight' or embedding_record['dims'] != [2048, 248320]:
        raise ValueError('Bonsai2B head must alias its exact token table')
    return vocabulary_logits(weights, embedding_record, transformed_inputs)
