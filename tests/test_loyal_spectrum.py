# SPDX-License-Identifier: GPL-3.0-only
"""Sanity checks for paired weight geometry, no checkpoint files required."""
import json
import unittest

import numpy as np

from references.loyal_pair import spectrum as s


class SpectrumTest(unittest.TestCase):
    def test_exact_low_rank_and_transpose(self):
        delta = np.array([[0, -3, 0], [4, 0, 0]], dtype=float)
        for d in (delta, delta.T):
            self.assertEqual(s.energies(d, 25, (1, 2)), {'1': 16, '2': 25})
        rank_one = np.outer([1, 2], [3, 4])
        self.assertAlmostEqual(s.energies(rank_one, 125, (1,))['1'], 125)

    def test_mismatch_and_invalid_rank(self):
        for d, sse, rank in ((np.eye(3), 4, 1), (np.eye(3), 3, 4), (np.eye(2), 2, 0),
                             (np.zeros((2, 3)), 0, 1), (np.array([[np.inf]]), 1, 1)):
            with self.assertRaises(ValueError):
                s.energies(d, sse, (rank,))

    def test_receipt_groups_against_original(self):
        data = json.loads(s.PAIR.with_name('spectrum.json').read_bytes())
        pair = json.loads(s.PAIR.read_bytes())
        self.assertEqual(data['pair_sha256'], s.digest(s.PAIR))
        self.assertEqual((data['qwen'], data['loyal']), (s.QWEN, s.REVISION))
        self.assertEqual([r['layer'] for r in data['rows']], list(range(40)))
        for row in data['rows']:
            layer = row['layer']
            proj = 'self_attn.o_proj' if layer % 4 == 3 else 'linear_attn.out_proj'
            ref = pair['detail'][f'{s.BASE}layers.{layer}.{proj}.weight']
            self.assertEqual((row['sse'], row['flips']), (ref['sse'], ref['sign_flips']))
            values = [row['energy'][str(k)] for k in s.RANKS]
            self.assertEqual(values, sorted(values))
            self.assertTrue(0 < values[0] <= values[-1] <= row['sse'])
        self.assertEqual(data['groups'], s.groups(data['rows']))
        self.assertEqual(len(data['groups']['higher']['layers']), 22)
        self.assertAlmostEqual(data['groups']['higher']['pooled']['8'], 0.4604373)
        self.assertAlmostEqual(data['groups']['lower']['pooled']['8'], 0.0451306)
