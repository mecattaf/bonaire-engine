"""Bounded 27B vocabulary I/O consumers preserving published PTQ/PQ codes.

No layers, GPU dispatch, quantization or reduced-vocabulary mapping occurs.
The 27B has distinct untied 5120-wide tables and block-diagonal H1024.
"""
import numpy as np
from references.io_paths import decode_packed_tile as ptq_tile
from references.io_paths import head_inputs as common_head_inputs, vocabulary_logits as ptq_logits
from references.fwht import transform_numpy

WIDTH = 5120
VOCAB = 248320


def table_contract(record):
    codec = record.get('codec')
    if (record.get('dims') != [WIDTH, VOCAB] or codec not in ('PTQ1_0', 'PQ2_0')
            or record.get('name') not in ('token_embd.weight', 'output.weight')
            or record.get('row_permutation') is not None
            or record.get('import_action') not in ('identity', 'source_order')
            or record.get('layout') != ('t1p-tile64-block128-word7-lane64' if codec == 'PTQ1_0'
                                        else 'source-ggml-blocks')):
        raise ValueError('exact untied full-vocabulary 27B table required')
    return codec


def decode_tile(raw, codec):
    if codec == 'PTQ1_0':
        return ptq_tile(raw, WIDTH)
    if codec != 'PQ2_0' or len(raw) != 64 * WIDTH // 128 * 34:
        raise ValueError('complete source-order PQ2 27B tile required')
    blocks = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 34)
    scale = blocks[:, :2].copy().view('<f2').astype(np.float32)
    # Each source byte holds four consecutive values. Both codes and the
    # original IEEE-half scale bits are consumed without another quantizer.
    codes = ((blocks[:, 2:, None].astype(np.uint32) >>
              (2 * np.arange(4, dtype=np.uint32))) & 3).reshape(-1, 128)
    return ((codes.astype(np.float32)-np.float32(1))*scale).reshape(64, WIDTH)


def embeddings(weights, record, token_ids, signs):
    codec = table_contract(record)
    if record['name'] != 'token_embd.weight' or len(signs) != WIDTH:
        raise ValueError('27B source embedding and exact signs required')
    size = 64*WIDTH//128*(28 if codec == 'PTQ1_0' else 34)
    decoded, output = [], []
    for token in token_ids:
        if type(token) is not int or not 0 <= token < VOCAB:
            raise ValueError('token outside full 27B vocabulary')
        weights.seek(record['offset']+(token//64)*size)
        raw = weights.read(size)
        if len(raw) != size:
            raise ValueError('27B embedding tile truncated')
        row = decode_tile(raw, codec)[token % 64].copy()
        decoded.append(row)
        output.append(transform_numpy(row, signs, 1024, inverse=True))
    return np.asarray(decoded, dtype=np.float32), np.asarray(output, dtype=np.float32)


def head_inputs(hidden, norm_weights, signs, epsilon):
    x, w = np.asarray(hidden, dtype=np.float32), np.asarray(norm_weights, dtype=np.float32)
    if (x.shape != (WIDTH,) or w.shape != x.shape or len(signs) != WIDTH
            or not np.isfinite(w).all() or not np.isfinite(epsilon) or epsilon <= 0):
        raise ValueError('exact finite 27B final norm required')
    return common_head_inputs(x, w, signs, epsilon, block=1024)


def logits(weights, record, transformed_inputs):
    codec = table_contract(record)
    if record['name'] != 'output.weight':
        raise ValueError('27B output table is untied; embedding alias forbidden')
    x = np.asarray(transformed_inputs, dtype=np.float32)
    if x.ndim != 2 or x.shape[1] != WIDTH or not np.isfinite(x).all():
        raise ValueError('complete finite 27B head inputs required')
    if codec == 'PTQ1_0':
        return ptq_logits(weights, record, x)
    output = np.empty((len(x), VOCAB), dtype=np.float32)
    size = 64*WIDTH//128*34
    for begin in range(0, VOCAB, 64):
        weights.seek(record['offset']+(begin//64)*size)
        raw = weights.read(size)
        if len(raw) != size:
            raise ValueError('27B vocabulary tile truncated')
        output[:, begin:begin+64] = x @ decode_tile(raw, codec).T
    return output
