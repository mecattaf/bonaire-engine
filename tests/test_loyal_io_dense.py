"""Model-free coverage for the original Loyal 6GB C vocabulary decoders."""
import ctypes as c
import os
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest

import numpy as np

from references.loyal_dense_io.verify import native, WIDTH

SRC = Path(__file__).resolve().parents[1] / 'references/loyal_dense_io/dense_io.c'


class DenseIOTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        lib = Path(temp.name) / 'dense_io.so'
        compiler = os.environ.get('BONAIRE_LOYAL_CLANG', os.environ.get('CC', 'cc'))
        subprocess.run([compiler, '-std=c11', '-O3', '-ffp-contract=off', '-fPIC', '-shared',
                        '-Wall', '-Wextra', '-Werror', str(SRC), '-lm', '-o', str(lib)], check=True)
        cls.io = native(lib)

    def test_q2_row(self):
        # Offsets and scales vary every 16 weights. Each byte carries four 2-bit planes.
        block = bytes(range(0, 256, 17)) + bytes([0xe4] * 64) + struct.pack('<ee', 1, 0.5)
        row = np.empty(WIDTH, np.float32)
        self.assertEqual(self.io.loyal_embedding_rows(block * 20, 1680, 1, row.ctypes.data), 0)
        expected = [g * ((g // 2) % 4 - 0.5) for g in range(16)]
        np.testing.assert_array_equal(row, np.tile(np.repeat(expected, 16), 20))

    def test_q3_head_with_and_without_debug_output(self):
        # Scales use both nibbles of the low bytes and all 4 high-bit pairs.
        block = bytes([0xaa] * 32 + [0x55] * 64 + [0x21] * 8 + [0xe4] * 4)
        block += struct.pack('<e', 0.5)
        x = np.arange(WIDTH, dtype=np.float32) % 7
        logits = np.empty(1, np.float32)
        row = np.empty(WIDTH, np.float32)
        groups = [0.5 * (1 + g // 8 + 16 * (g // 4) - 32) * (-3 if g % 4 < 2 else 1)
                  for g in range(16)]
        expected = np.tile(np.repeat(groups, 16), 20)
        for out in (row.ctypes.data, None):
            logits.fill(np.nan)
            self.assertEqual(self.io.loyal_head_rows(block * 20, 2200, 1, x.ctypes.data,
                                                    logits.ctypes.data, out), 0)
            np.testing.assert_array_equal(row, expected)
            self.assertEqual(logits[0], expected @ x)

    def test_truncation_and_invalid_scale(self):
        row = np.empty(WIDTH, np.float32).ctypes.data_as(c.c_void_p)
        self.assertNotEqual(self.io.loyal_embedding_rows(bytes(1679), 1679, 1, row), 0)
        self.assertNotEqual(self.io.loyal_embedding_rows(bytes([255]) * 1680, 1680, 1, row), 0)
        self.assertNotEqual(self.io.loyal_head_rows(bytes(2199), 2199, 1, row, row, None), 0)
        self.assertNotEqual(self.io.loyal_head_rows(bytes([255]) * 2200, 2200, 1, row, row, None), 0)
