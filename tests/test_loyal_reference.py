"""Offline synthetic fixtures for the Pack of Pups projection oracle."""
import json
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from references import loyal


def pack(values, phase):
    # Prefix/suffix digits stand for adjacent weights outside this slice.
    digits = [2] * phase + [int(v) + 1 for v in values] + [1] * 4
    return bytes(sum(digits[i + j] * 3**j for j in range(5))
                 for i in range(0, len(digits) - 4, 5))


class LoyalProjectionTests(unittest.TestCase):
    def test_round_even_and_signed_zero(self):
        bits = np.array([0, 0x80000000, 0x3f807fff, 0x3f808000, 0x3f808001,
                         0x3f818000, 0xbf818000, 0x3fff8000], dtype=np.uint32)
        out = loyal._bf16(bits.view(np.float32))
        self.assertEqual(out.view(np.uint32).tolist(),
                         [0, 0x80000000, 0x3f800000, 0x3f800000, 0x3f810000,
                          0x3f820000, 0xbf820000, 0x40000000])

    def test_signs_follow_independent_butterflies(self):
        x = np.zeros(2048, dtype=np.float32)
        x[512 + 17] = 2
        signs = np.where(np.arange(2048) % 3, 1, -1)
        expected = np.zeros_like(x)
        for i in range(512):
            expected[512 + i] = signs[512 + i] * (-1)**((i & 17).bit_count()) * 2 / np.sqrt(512)
        np.testing.assert_array_equal(loyal.rotate_input(x, signs), expected)
        self.assertEqual(np.count_nonzero(x), 1)

    def test_quartet_and_scale_boundaries(self):
        # x=e_0 makes the normalized Hadamard column constant, so a scalar
        # sum of signed weights is an independent expected projection.
        x = np.zeros(512, dtype=np.float32)
        x[0] = 1
        signs = np.ones(512, dtype=np.int8)
        signs[260] = -1
        scale = np.array([0.25, 2], dtype='<f2')
        q = np.zeros(512, dtype=np.int8)
        q[252:256] = [-1, 1, 1, 1]
        q[256:268] = [1, 0, 0, 0, 1, 0, -1, 0, -1, 1, 1, 0]
        ratio = np.zeros(32, dtype=np.uint8)
        ratio[15], ratio[16] = 3 << 6, 0 | (1 << 2) | (2 << 4)
        l0, l1, l2, l3 = loyal.LEVELS
        want = (0.25 * 2 * (1 + l3 / 2) + 2 * ((1 + l0) - 2 * (1 + l1 / np.sqrt(2))
                                                 + (1 + l2 / np.sqrt(3)))) / np.sqrt(512)
        for phase in range(5):
            out = loyal.projections(pack(q, phase), scale, ratio, signs, x, phase=phase)
            for key in ('fast', 'fp32'):
                self.assertAlmostEqual(float(out[key][0]), want, places=6)
            self.assertEqual(out['bf16'][0], loyal._bf16(out['fp32'])[0])

    def test_both_expert_widths_all_phases(self):
        rng = np.random.default_rng(42)
        for width in (512, 2048):
            n = 17 * width
            q = rng.integers(-1, 2, n, dtype=np.int8)
            scales = rng.uniform(0, 0.1, n // 256).astype('<f2').tobytes()
            ratio = rng.bytes(n // 16)
            signs = rng.choice([-1, 1], width)
            x = rng.standard_normal(width, dtype=np.float32)
            for phase in range(5):
                report = loyal.compare(pack(q, phase), scales, ratio, signs, x, phase=phase)
                json.dumps(report, allow_nan=False)
                self.assertEqual((report['rows'], report['cols']), (17, width))
                self.assertLess(report['fast_vs_fp32']['relative_l2'], 2e-6)
                # The published BF16 unpack introduces another rounding step.
                self.assertGreater(report['fast_vs_bf16']['relative_l2'], 1e-5)
                self.assertLess(report['fast_vs_bf16']['relative_l2'], 0.01)

    def test_zero_and_invalid_slices(self):
        args = [pack(np.zeros(512), 0), bytes(4), bytes(32), [1] * 512, np.ones(512)]
        report = loyal.compare(*args)
        self.assertEqual(report['fast_vs_fp32']['max_abs'], 0)
        self.assertIsNone(report['fast_vs_bf16']['cosine'])
        for index, bad in [(0, bytes(102)), (0, bytes([243]) * 103), (1, bytes(2)),
                           (1, np.array([1, np.inf], dtype='<f2')), (2, bytes(31)),
                           (3, [0] * 512), (3, [-1] * 511), (4, np.ones(1024)),
                           (4, np.full(512, np.nan))]:
            with self.subTest(index=index), self.assertRaises(ValueError):
                loyal.projections(*args[:index], bad, *args[index + 1:])
        for phase in (-1, 5, 0.1):
            with self.assertRaises(ValueError):
                loyal.projections(*args, phase=phase)


if __name__ == '__main__':
    unittest.main()
