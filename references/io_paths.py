"""Bounded published-PTQ embedding and vocabulary-head preparation consumers.

This consumes Bonaire t1p tiles directly; it does not call the repacker's
inverse. Independent comparisons use the pinned Prism C source codec.
It is a CPU fixture path, not a complete inference graph.
"""
import math
import numpy as np
from references.fwht import transform_numpy


def decode_packed_tile(packed, columns):
    if columns <= 0 or columns % 128 or len(packed) != 64 * columns // 128 * 28:
        raise ValueError('incomplete published PTQ tile')
    # [block][seven dwords][lane] is the actual kernel load address. Extract
    # the original codec digit planes directly from these integer words.
    words = np.frombuffer(packed, dtype='<u4').reshape(columns // 128, 7, 64).transpose(2, 0, 1)
    element = np.arange(128)
    byte = np.where(element < 80, element % 16,
                    np.where(element < 120, 16 + (element - 80) % 8, 24 + (element - 120) % 2))
    power = np.where(element < 80, element // 16,
                     np.where(element < 120, (element - 80) // 8, (element - 120) // 2))
    encoded = (words[:, :, byte // 4] >> (8 * (byte % 4))) & 255
    digit = ((((encoded * (3 ** power)) & 255) * 3) >> 8).astype(np.float32)
    scales = (words[:, :, 6] >> 16).astype('<u2').view('<f2').astype(np.float32)
    return ((digit - np.float32(1)) * scales[:, :, None]).reshape(64, columns)


def embedding_rows(weights, record, token_ids, signs, *, block=4096):
    columns, rows = record['dims']
    if record['codec'] != 'PTQ1_0' or record['layout'] != 't1p-tile64-block128-word7-lane64':
        raise ValueError('embedding requires the published PTQ tile layout')
    if record['row_permutation'] is not None or record['import_action'] not in ('identity', 'source_order'):
        raise ValueError('embedding row identity must be preserved')
    if len(signs) != columns:
        raise ValueError('complete embedding sign vector required')
    tile_bytes = 64 * columns // 128 * 28
    decoded, output = [], []
    for token in token_ids:
        if type(token) is not int or not 0 <= token < rows:
            raise ValueError('token outside the published vocabulary')
        weights.seek(record['offset'] + (token // 64) * tile_bytes)
        tile = weights.read(tile_bytes)
        if len(tile) != tile_bytes:
            raise ValueError('embedding tile truncated')
        row = decode_packed_tile(tile, columns)[token % 64].copy()
        decoded.append(row)
        output.append(transform_numpy(row, signs, block, inverse=True))
    return np.array(decoded, dtype=np.float32), np.array(output, dtype=np.float32)


def head_inputs(hidden, norm_weights, signs, epsilon, *, block=4096):
    x = np.asarray(hidden, dtype=np.float32)
    w = np.asarray(norm_weights, dtype=np.float32)
    if x.shape != w.shape or x.ndim != 1 or len(signs) != len(x) or not np.isfinite(x).all():
        raise ValueError('complete finite vocabulary-head input required')
    # Published norm weights are already 1+w. No additional offset/folding.
    squared = x * x
    denominator = np.float32(math.sqrt(float(np.mean(squared, dtype=np.float32)) + epsilon))
    norm = (x / denominator * w).astype(np.float32)
    return norm, transform_numpy(norm, signs, block)


def vocabulary_logits(weights, record, transformed_inputs):
    columns, rows = record['dims']
    if (record['codec'] != 'PTQ1_0' or record['layout'] != 't1p-tile64-block128-word7-lane64'
            or record['row_permutation'] is not None or rows % 64):
        raise ValueError('complete source-order published vocabulary head required')
    x = np.asarray(transformed_inputs, dtype=np.float32)
    if x.ndim != 2 or x.shape[1] != columns:
        raise ValueError('head inputs have wrong shape')
    output = np.empty((len(x), rows), dtype=np.float32)
    tile_bytes = 64 * columns // 128 * 28
    for begin in range(0, rows, 64):
        weights.seek(record['offset'] + begin // 64 * tile_bytes)
        tile = weights.read(tile_bytes)
        if len(tile) != tile_bytes:
            raise ValueError('vocabulary head truncated')
        matrix = decode_packed_tile(tile, columns)
        output[:, begin:begin + 64] = x @ matrix.T
    return output


def topk(logits, count=10):
    values = np.asarray(logits, dtype=np.float32)
    if values.ndim != 1 or not np.isfinite(values).all() or not 0 < count <= len(values):
        raise ValueError('finite complete logits and bounded top-k required')
    ids = np.arange(len(values))
    return np.lexsort((ids, -values))[:count].tolist()
