"""Independent block-512 references for the published Bonsai2B I/O fixture.

The dense parity matrix follows Prism's pinned llama-model.cpp loader, while
the scalar path supplies ordered-F32 butterfly checks. Neither reads t1p.
"""
import math
import struct
import numpy as np


def f32(value):
    return struct.unpack('<f', struct.pack('<f', value))[0]


def scalar_transform(values, signs, *, inverse=False, block=512):
    if block not in (512, 2048) or len(values) % block or len(values) != len(signs):
        raise ValueError('incomplete reference transform')
    scale = f32(1 / math.sqrt(block))
    result = []
    for offset in range(0, len(values), block):
        x = [f32(f32(value if inverse else f32(value * signs[offset+i])) * scale)
             for i, value in enumerate(values[offset:offset+block])]
        for stage in range(block.bit_length()-1):
            stride = 1 << stage
            for start in range(0, block, stride * 2):
                for j in range(stride):
                    a, b = x[start+j], x[start+j+stride]
                    x[start+j], x[start+j+stride] = f32(a+b), f32(a-b)
        if inverse:
            x = [f32(value * signs[offset+i]) for i, value in enumerate(x)]
        result.extend(x)
    return np.asarray(result, dtype=np.float32)


def parity_matrix():
    index = np.arange(512, dtype=np.uint32)
    mixed = index[:, None] & index[None, :]
    for shift in (16, 8, 4, 2, 1):
        mixed ^= mixed >> shift
    # Exact loader constant: F32 1.0f / sqrtf(512.0f), widened for accumulation.
    scale = np.float32(1) / np.sqrt(np.float32(512))
    return np.where(mixed & 1, -float(scale), float(scale)).astype(np.float64)


def dense_transform(values, signs, *, inverse=False):
    x = np.asarray(values, dtype=np.float64).reshape(-1, 512)
    s = np.asarray(signs, dtype=np.float64).reshape(x.shape)
    if not inverse:
        x = x * s
    result = x @ parity_matrix().T
    if inverse:
        result *= s
    return result.astype(np.float32).reshape(-1)


def final_norm(hidden, source_norm_weights, epsilon):
    x = np.asarray(hidden, dtype=np.float64)
    return (x / np.sqrt(np.mean(x*x) + epsilon) * source_norm_weights).astype(np.float32)
