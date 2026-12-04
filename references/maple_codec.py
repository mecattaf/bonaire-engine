#!/usr/bin/env python3
"""Reversible Maple TQ1_0 storage preparation, never Prism PTQ1_0.

Published GGML TQ1_0 is 54 bytes per 256 weights: qs[48], qh[4], scale[2].
The row packing and 64-row dword interleave follow Fanom2813/garlic-llm
pc/maple/convert_maple.py at 0dbdb782c57c2e686d8e2320cbd1dc78231a48ee.
That GPL-3.0 donor rearranges the original bits without re-quantization.
This module provides the inverse and strict shape checks for independent
whole-source reconstruction. It does not claim a Maple execution graph.
"""


def shape(data, rows, columns):
    if rows <= 0 or rows % 64 or columns <= 0 or columns % 256:
        raise ValueError('Maple TQ1 layout requires complete 64-row/256-column tiles')
    blocks = columns // 256
    row_bytes = blocks * 54
    if row_bytes % 4 or len(data) != rows * row_bytes:
        raise ValueError('Maple TQ1 tensor byte count/dword alignment differs')
    return blocks, row_bytes


def repack_numpy(raw, rows, columns):
    import numpy as np
    blocks, row_bytes = shape(raw, rows, columns)
    a = np.frombuffer(raw, dtype=np.uint8).reshape(rows, blocks, 54)
    grouped = np.concatenate((a[:, :, :48].reshape(rows, blocks * 48),
                              a[:, :, 48:52].reshape(rows, blocks * 4),
                              a[:, :, 52:54].reshape(rows, blocks * 2)), axis=1)
    return grouped.reshape(rows // 64, 64, row_bytes // 4, 4).transpose(0, 2, 1, 3).tobytes()


def unpack_numpy(packed, rows, columns):
    import numpy as np
    blocks, row_bytes = shape(packed, rows, columns)
    grouped = np.frombuffer(packed, dtype=np.uint8).reshape(rows // 64, row_bytes // 4, 64, 4)
    grouped = grouped.transpose(0, 2, 1, 3).copy().reshape(rows, row_bytes)
    raw = np.empty((rows, blocks, 54), dtype=np.uint8)
    raw[:, :, :48] = grouped[:, :blocks * 48].reshape(rows, blocks, 48)
    raw[:, :, 48:52] = grouped[:, blocks * 48:blocks * 52].reshape(rows, blocks, 4)
    raw[:, :, 52:54] = grouped[:, blocks * 52:].reshape(rows, blocks, 2)
    return raw.tobytes()


def unpack(packed, rows, columns):
    """Scalar inverse for small independent fixtures."""
    blocks, row_bytes = shape(packed, rows, columns)
    raw = bytearray(len(packed))
    for row in range(rows):
        tile, lane = divmod(row, 64)
        for block in range(blocks):
            for byte in range(54):
                if byte < 48:
                    grouped_byte = block * 48 + byte
                elif byte < 52:
                    grouped_byte = blocks * 48 + block * 4 + byte - 48
                else:
                    grouped_byte = blocks * 52 + block * 2 + byte - 52
                word, part = divmod(grouped_byte, 4)
                offset = ((tile * (row_bytes // 4) + word) * 64 + lane) * 4 + part
                raw[(row * blocks + block) * 54 + byte] = packed[offset]
    return bytes(raw)
