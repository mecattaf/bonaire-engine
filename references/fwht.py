"""F32 FWHT fixture oracle in Prism fwht.comp butterfly order.

Prism reference: 43f31f400c66dd44ce52a044119db77c271fed06.
Scale is multiplied before butterflies, exactly as the Vulkan shader does.
The forward transform is H(Dx); the inverse is D(Hx).
"""
import math
import struct


def f32(x):
    return struct.unpack('<f', struct.pack('<f', x))[0]


def transform(values, signs=None, *, inverse=False):
    n = len(values)
    if n not in (1024, 4096):
        raise ValueError('qualified fixture block sizes are 1024 and 4096')
    if signs is not None and (len(signs) != n or any(s not in (-1, 1) for s in signs)):
        raise ValueError('one exact +/-1 sign per element required')
    scale = f32(1 / math.sqrt(n))
    x = [f32(f32(v if inverse or signs is None else f32(v * signs[i])) * scale)
         for i, v in enumerate(values)]
    # Vulkan traverses the contiguous lane butterflies first, then per-lane
    # register butterflies. Each output follows the same ascending h order.
    h = 1
    while h < n:
        for begin in range(0, n, 2 * h):
            for k in range(h):
                a, b = x[begin + k], x[begin + k + h]
                x[begin + k] = f32(a + b)
                x[begin + k + h] = f32(a - b)
        h *= 2
    if inverse and signs is not None:
        x = [f32(v * signs[i]) for i, v in enumerate(x)]
    return x


def shader_order(values, signs=None, *, block_size=64):
    """Literal lane/register arrangement of fwht.comp, independent indexing."""
    n = len(values)
    if n not in (1024, 4096) or block_size not in (32, 64):
        raise ValueError('unsupported FWHT fixture shape')
    scale = f32(1 / math.sqrt(n))
    reg = [[f32(f32(values[i * block_size + tid] *
                        (1 if signs is None else signs[i * block_size + tid])) * scale)
            for i in range(n // block_size)] for tid in range(block_size)]
    h = 1
    while h < block_size:
        old = [list(r) for r in reg]
        for tid in range(block_size):
            for j in range(n // block_size):
                val, other = old[tid][j], old[tid ^ h][j]
                reg[tid][j] = f32(val + other if tid & h == 0 else other - val)
        h *= 2
    while h < n:
        step = h // block_size
        for tid in range(block_size):
            for j in range(0, n // block_size, 2 * step):
                for k in range(step):
                    a, b = reg[tid][j+k], reg[tid][j+k+step]
                    reg[tid][j+k], reg[tid][j+k+step] = f32(a+b), f32(a-b)
        h *= 2
    return [reg[tid][i] for i in range(n // block_size) for tid in range(block_size)]
