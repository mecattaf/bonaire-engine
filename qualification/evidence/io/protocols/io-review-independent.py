#!/usr/bin/env python3
"""Independent bounded I/O review fixtures; no GPU or complete model execution."""
import ctypes
import hashlib
import io
import json
import os
os.environ['OPENBLAS_NUM_THREADS'] = '1'
from pathlib import Path
import struct
import sys
import numpy as np

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from references.io_paths import decode_packed_tile, embedding_rows, vocabulary_logits
from references.fwht import transform_numpy


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    c_oracle = Path('/tmp/bonaire-io-lab-dec04/dequant.so')
    sidecar = json.loads(c_oracle.with_suffix('.json').read_text())
    assert sha(c_oracle) == sidecar['binary_sha256']
    lib = ctypes.CDLL(str(c_oracle))
    lib.dequantize_row_ptq1_0.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int64]
    lib.dequantize_row_ptq1_0.restype = None
    cases, negatives = [], []

    # Independently scatter original row bytes to t1p dword planes. This does
    # not import the converter's packing or inverse-packing implementations.
    scale_bits = [0x0000, 0x8000, 0x0001, 0x8001, 0x03ff, 0x83ff,
                  0x0400, 0x8400, 0x3555, 0xb555, 0x3c00, 0xbc00,
                  0x7bff, 0xfbff]
    total_mismatches = 0
    for batch in range(4):
        raw = bytearray()
        for row in range(64):
            value = batch * 64 + row
            raw.extend(bytes([value]) * 26)
            raw.extend(struct.pack('<H', scale_bits[row % len(scale_bits)]))
        packed = bytearray(len(raw))
        for row in range(64):
            for word in range(7):
                original_at = row * 28 + word * 4
                packed_at = (word * 64 + row) * 4
                packed[packed_at:packed_at + 4] = raw[original_at:original_at + 4]
        expected = np.empty((64, 128), dtype=np.float32)
        original = ctypes.create_string_buffer(bytes(raw))
        lib.dequantize_row_ptq1_0(original, expected.ctypes.data, expected.size)
        candidate = decode_packed_tile(packed, 128)
        mismatch = int(np.count_nonzero(candidate.view('<u4') != expected.view('<u4')))
        total_mismatches += mismatch
        cases.append({'kind': 'exhaustive-byte-digits-and-half-scales',
                      'byte_first': batch * 64, 'byte_last': batch * 64 + 63,
                      'float32_bit_mismatches': mismatch, 'pass': mismatch == 0})
    assert total_mismatches == 0
    cases.append({'kind': 'half-fixture-coverage', 'half_bits': scale_bits,
                  'includes_signed_zero_and_signed_subnormals': True, 'pass': True})

    # A direct Walsh parity formula provides a separate structural oracle.
    # Basis vectors have exact binary scaling, so no accumulated FP tolerance
    # is needed and the expected signs do not use the FWHT implementation.
    n = 4096
    rng = np.random.default_rng(20261204)
    signs = rng.choice([-1, 1], size=n).tolist()
    rows = np.arange(n, dtype=np.uint32)
    for column in [0, 1, 63, 64, 127, 2048, 4095]:
        basis = np.zeros(n, dtype=np.float32)
        basis[column] = 1
        walsh = np.array([(-1 if (int(i) & column).bit_count() & 1 else 1)
                          for i in rows], dtype=np.float32) / np.float32(64)
        expected_forward = walsh * np.float32(signs[column])
        expected_inverse = walsh * np.asarray(signs, dtype=np.float32)
        forward = transform_numpy(basis, signs, 4096)
        inverse = transform_numpy(basis, signs, 4096, inverse=True)
        fm = int(np.count_nonzero(forward.view('<u4') != expected_forward.view('<u4')))
        im = int(np.count_nonzero(inverse.view('<u4') != expected_inverse.view('<u4')))
        cases.append({'kind': 'direct-walsh-basis', 'column': column,
                      'forward_bit_mismatches': fm, 'inverse_bit_mismatches': im,
                      'pass': fm == 0 and im == 0})
        assert fm == im == 0
    basis = np.zeros(n, dtype=np.float32)
    basis[127] = 1
    right = transform_numpy(basis, signs, 4096, inverse=True)
    wrong_order = transform_numpy(basis, signs, 4096)
    wrong_block = transform_numpy(basis, signs, 1024, inverse=True)
    for name, wrong in [('forward-used-for-inverse', wrong_order),
                        ('wrong-hadamard-block-size', wrong_block)]:
        mismatches = int(np.count_nonzero(right.view('<u4') != wrong.view('<u4')))
        negatives.append({'kind': name, 'bit_mismatches': mismatches,
                          'rejected': mismatches > 0})
        assert mismatches > 0

    # Exact I/O row identity and tile boundaries use distinct constant digits
    # per source row and independent packing rather than repacker routines.
    columns, count_rows = 4096, 128
    raw = bytearray()
    for row in range(count_rows):
        block = bytes([(row * 17 + 3) & 255]) * 26 + struct.pack('<H', 0x3c00)
        raw.extend(block * (columns // 128))
    packed = bytearray(len(raw))
    for row in range(count_rows):
        for block in range(columns // 128):
            for word in range(7):
                src = (row * (columns // 128) + block) * 28 + word * 4
                dst = (((row // 64) * (columns // 128) + block) * 7 * 64
                       + word * 64 + row % 64) * 4
                packed[dst:dst+4] = raw[src:src+4]
    record = {'dims': [columns, count_rows], 'codec': 'PTQ1_0',
              'layout': 't1p-tile64-block128-word7-lane64',
              'row_permutation': None, 'import_action': 'identity', 'offset': 0}
    ids = [0, 1, 63, 64, 127]
    decoded, _ = embedding_rows(io.BytesIO(packed), record, ids, signs)
    expected = np.empty((len(ids), columns), dtype=np.float32)
    row_bytes = columns // 128 * 28
    for out, row in enumerate(ids):
        original = ctypes.create_string_buffer(bytes(raw[row*row_bytes:(row+1)*row_bytes]))
        lib.dequantize_row_ptq1_0(original, expected[out].ctypes.data, columns)
    mismatch = int(np.count_nonzero(decoded.view('<u4') != expected.view('<u4')))
    cases.append({'kind': 'independent-row-boundaries', 'token_ids': ids,
                  'bit_mismatches': mismatch, 'pass': mismatch == 0})
    assert mismatch == 0
    for name, bad in [('row-permutation', dict(record, row_permutation=list(reversed(range(128))))),
                      ('unexpected-import-action', dict(record, import_action='gdn-vhead-permutation'))]:
        try:
            embedding_rows(io.BytesIO(packed), bad, [0], signs)
        except ValueError:
            negatives.append({'kind': name, 'rejected': True})
        else:
            raise AssertionError(name)
    for name, bad in [('truncated-tile', packed[:-1])]:
        try:
            embedding_rows(io.BytesIO(bad), record, [127], signs)
        except ValueError:
            negatives.append({'kind': name, 'rejected': True})
        else:
            raise AssertionError(name)
    x = rng.normal(size=(1, columns)).astype(np.float32)
    candidate = vocabulary_logits(io.BytesIO(packed), record, x)
    assert candidate.shape == (1, 128)
    cases.append({'kind': 'head-complete-rows', 'rows': 128, 'pass': True})

    result = {'schema_version': 1, 'status': 'pass', 'location': 'lab-cpu',
              'contains_gpu_execution': False, 'contains_full_model_execution': False,
              'ps4_qualified': False,
              'source_hashes': {str(p.relative_to(ROOT)): sha(p) for p in
                                [ROOT/'references/io_paths.py', ROOT/'references/fwht.py',
                                 Path(__file__)]},
              'oracle': sidecar, 'runtime': {'python': sys.version, 'numpy': np.__version__},
              'cases': cases, 'negative_controls': negatives}
    (ROOT/'independent-cpu.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({'status': result['status'], 'cases': len(cases),
                      'negative_controls': len(negatives), 'weight_bit_mismatches': total_mismatches}))


if __name__ == '__main__':
    main()
