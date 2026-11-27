#!/usr/bin/env python3
"""Independent published PTQ1_0 decoder and lossless t1p repack.

Semantics: Prism llama.cpp 43f31f4 ggml-quants.c, not Maple TQ1_0.
This implementation does not quantize weights. FP16 scale bits survive repack.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import struct

BLOCK_WEIGHTS = 128
BLOCK_BYTES = 28


def half(bits):
    """IEEE binary16 including signed zero, subnormals, infinity and NaN."""
    return struct.unpack('<e', struct.pack('<H', bits))[0]


def decode_block(block):
    if len(block) != BLOCK_BYTES:
        raise ValueError('PTQ1_0 block must contain 28 bytes')
    trits = []
    # 24 bytes are traversed in 16- and 8-byte stages, one digit plane
    # at a time, then two tail bytes in four digit planes.
    for begin, width, levels in ((0, 16, 5), (16, 8, 5), (24, 2, 4)):
        for level in range(levels):
            for j in range(begin, begin + width):
                trits.append((((block[j] * (3 ** level)) & 255) * 3) >> 8)
    bits = struct.unpack_from('<H', block, 26)[0]
    return trits, bits


def dequantize_block(block):
    trits, bits = decode_block(block)
    d = half(bits)
    return [(t - 1) * d for t in trits]


def decode_numpy(blocks):
    """Independent vectorized indexing path for the exhaustive oracle check."""
    import numpy as np
    a = np.frombuffer(blocks, dtype=np.uint8)
    if len(a) % BLOCK_BYTES:
        raise ValueError('unaligned PTQ1_0 data')
    a = a.reshape(-1, BLOCK_BYTES)
    columns, powers = [], []
    for i in range(BLOCK_WEIGHTS):
        if i < 80:
            column, power = i % 16, i // 16
        elif i < 120:
            column, power = 16 + (i - 80) % 8, (i - 80) // 8
        else:
            column, power = 24 + (i - 120) % 2, (i - 120) // 2
        columns.append(column)
        powers.append(3 ** power)
    q = (a[:, columns].astype(np.uint16) * np.array(powers, dtype=np.uint16)) & 255
    trits = ((q * 3) >> 8).astype(np.uint8)
    d = a[:, 26:28].copy().view('<u2').reshape(-1)
    return trits, d


def repack(raw, rows, columns):
    """[row][block][28 bytes] -> [64-row tile][block][7 dwords][lane]."""
    _shape(raw, rows, columns)
    blocks = columns // BLOCK_WEIGHTS
    out = bytearray(len(raw))
    for tile in range(rows // 64):
        for block in range(blocks):
            for word in range(7):
                for lane in range(64):
                    src = ((tile * 64 + lane) * blocks + block) * 28 + word * 4
                    dst = (((tile * blocks + block) * 7 + word) * 64 + lane) * 4
                    out[dst:dst + 4] = raw[src:src + 4]
    return bytes(out)


def unpack(packed, rows, columns):
    _shape(packed, rows, columns)
    blocks = columns // BLOCK_WEIGHTS
    out = bytearray(len(packed))
    for tile in range(rows // 64):
        for block in range(blocks):
            for word in range(7):
                for lane in range(64):
                    dst = ((tile * 64 + lane) * blocks + block) * 28 + word * 4
                    src = (((tile * blocks + block) * 7 + word) * 64 + lane) * 4
                    out[dst:dst + 4] = packed[src:src + 4]
    return bytes(out)


def _shape(data, rows, columns):
    if rows <= 0 or columns <= 0 or rows % 64 or columns % 128:
        raise ValueError('t1p requires full 64-row tiles and 128-column blocks')
    if len(data) != rows * (columns // 128) * 28:
        raise ValueError('PTQ1_0 tensor byte count mismatch')


def repack_numpy(raw, rows, columns):
    """Bounded callers may pass any whole number of 64-row tiles."""
    import numpy as np
    _shape(raw, rows, columns)
    return np.frombuffer(raw,dtype=np.uint8).reshape(rows//64,64,columns//128,7,4).transpose(0,2,3,1,4).tobytes()


def unpack_numpy(packed, rows, columns):
    import numpy as np
    _shape(packed, rows, columns)
    return np.frombuffer(packed,dtype=np.uint8).reshape(rows//64,columns//128,7,64,4).transpose(0,3,1,2,4).tobytes()


def scan_scales(raw):
    if len(raw) % BLOCK_BYTES:
        raise ValueError('truncated PTQ1_0 block')
    counts = dict(blocks=len(raw) // BLOCK_BYTES, zero=0, subnormal=0, nonfinite=0)
    for off in range(26, len(raw), BLOCK_BYTES):
        bits = struct.unpack_from('<H', raw, off)[0] & 0x7fff
        counts['zero'] += bits == 0
        counts['subnormal'] += 0 < bits < 0x400
        counts['nonfinite'] += bits >= 0x7c00
    return counts


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('operation', choices=['repack', 'unpack', 'scan'])
    p.add_argument('input', type=Path)
    p.add_argument('--output', type=Path)
    p.add_argument('--rows', type=int)
    p.add_argument('--columns', type=int)
    a = p.parse_args()
    data = a.input.read_bytes()
    if a.operation == 'scan':
        print(json.dumps(scan_scales(data)))
    else:
        if a.output is None or a.rows is None or a.columns is None:
            p.error('repack/unpack requires --output, --rows and --columns')
        out = (repack if a.operation == 'repack' else unpack)(data, a.rows, a.columns)
        a.output.write_bytes(out)
        print(json.dumps(dict(input_sha256=hashlib.sha256(data).hexdigest(),
                              output_sha256=hashlib.sha256(out).hexdigest())))


if __name__ == '__main__':
    main()
