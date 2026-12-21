"""Synthetic edge cases for routed support and quartet boundaries."""
import unittest
import numpy as np

from references.loyal_pair import boundary


class Boundaries(unittest.TestCase):
    def test_strict_tie_and_inversion(self):
        y = np.array([[2., 2., 1., 1.], [2., 1., 1., 0.], [2., .9, 1., 0.]])
        nz = np.array([[True, True, False, False]]*3)
        low, high = boundary.bounds(y, nz)
        self.assertEqual((low > high).tolist(), [True, False, False])
        self.assertEqual((low == high).tolist(), [False, True, False])
        self.assertEqual((low < high).tolist(), [False, False, True])

    def test_ratio_edges(self):
        # Mean one, scale 1.02. The first pair straddles the middle cut.
        y = np.ones((1, 256))
        y[0, :4] = 1.075001
        y[0, 4:8] = 1.074999
        y[0, 8:12] = .85
        nz = np.arange(256)[None, :] < 172
        codes = np.ones((1, 64), dtype=np.int64)
        codes[0, 0] = 2
        for dtype in (np.float32, np.float64):
            p, err, dist = boundary.ratio_grid(y.astype(dtype), nz, np.array([1.02]), codes)
            self.assertEqual(dist.dtype, dtype)
            np.testing.assert_array_equal(p, codes)
            self.assertFalse(err.any())
            self.assertLess(dist[0, :2].max(), .000002)
            self.assertTrue((p[0, 43:] == 1).all())

    def test_one_and_two_swaps(self):
        support = np.zeros((2, 256), dtype=np.int8)
        support[:, :172] = 1
        coord = support*2.
        coord[:, 0] = 1.
        coord[:, 172] = 1.0001  # Same bin in half precision.
        coord[1, 1] = 1.
        coord[1, 173] = -1.02
        signs = np.ones(512)
        x = boundary.transform(coord.reshape(1, 512), signs)
        scale = np.full(2, 2.)
        codes = np.ones((2, 64), dtype=np.int64)
        c, gaps, _ = boundary.stats(x, signs, support, scale, codes)
        self.assertEqual((c["inverted"], c["one_swap_suffices"]), (2, 1))
        self.assertEqual(c["fp16_inverted_shared_bin"], 1)
        self.assertEqual(c["bf16_inverted_shared_bin"], 1)
        self.assertEqual(c["inverted_opposite_sign"], 1)
        np.testing.assert_allclose(gaps, [.0001, .02], atol=1e-12)
        support[1, 10] = 0
        with self.assertRaises(ValueError):
            boundary.stats(x, signs, support, scale, codes)

    def test_projection(self):
        x = np.arange(1024, dtype=np.float64).reshape(1, -1) % 17
        signs = np.where(np.arange(1024) % 3, 1, -1)
        y = boundary.transform32(x, signs)
        self.assertEqual(y.dtype, np.float32)
        np.testing.assert_allclose(y, boundary.transform(x, signs), rtol=2e-7)
