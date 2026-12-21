# SPDX-License-Identifier: GPL-3.0-only
import unittest
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from references.loyal_pair import forward as fw


class PairTest(unittest.TestCase):
    def test_bf16_bits_and_indexing(self):
        bits = np.array([0, 0x3f80, 0xc000, 0x8080], np.uint16)
        np.testing.assert_array_equal(fw.f32(bits), [0, 1, -2, -2**-126])
        with self.assertRaises(ValueError):
            fw.f32(bits.astype(np.int16))

    def test_batched_gated_expert(self):
        rng = np.random.default_rng(42)
        def values(shape):
            return rng.integers(-2, 3, size=shape).astype(np.float32)
        def pack(x):
            return (x.view(np.uint32) >> 16).astype(np.uint16)
        gu, down, x = values((5, 6, 4)), values((5, 4, 3)), values((4, 4))
        ids = np.array([[0, 2], [4, 0], [1, 0], [2, 4]])
        weights = np.array([[.25, .75]] * 4, np.float32)
        want = np.zeros_like(x)
        for i in range(len(x)):
            for e, w in zip(ids[i], weights[i]):
                gate, up = np.split(gu[e] @ x[i], 2)
                want[i] += w * (down[e] @ (gate / (1 + np.exp(-gate))*up))
        with ThreadPoolExecutor(2) as pool:
            got = fw.expert_project(pack(gu), pack(down), x, ids, weights, pool)
            np.testing.assert_allclose(got, want, atol=1e-5)
            ids[0] = 4
            with self.assertRaises(ValueError):
                fw.expert_project(pack(gu), pack(down), x, ids, weights, pool)

    def test_probability_distances(self):
        a = np.array([[0, 0], [1e4, -1e4]])
        b = np.array([[np.log(3), 0], [-1e4, 1e4]])
        tv, kl = fw.distances(a, b)
        np.testing.assert_allclose(tv, [.25, 1])
        np.testing.assert_allclose(kl, [.5*np.log(4/3), 20000])
        np.testing.assert_allclose(fw.distances(a, a+200), 0)
        with self.assertRaises(ValueError):
            fw.distances(a, np.full_like(a, np.nan))

    def test_router_and_residual(self):
        q = np.zeros((3, 256), np.float32)
        l = q.copy()
        l[0, 7] = 1
        l[1, 10:18] = 1
        a = np.ones((3, 4, 3))
        b = a * np.array([1, 2, -1])[:, None, None]
        stats = fw.route_stats(q, l, q.copy(), a, b)
        np.testing.assert_array_equal(stats['overlap'], [8, 0, 8])
        np.testing.assert_array_equal(stats['same_input_overlap'], [8, 8, 8])
        np.testing.assert_array_equal(stats['top1_change'], [True, True, False])
        np.testing.assert_allclose(stats['residual_cosine'], [1, 1, -1])
        np.testing.assert_allclose(stats['residual_relative_l2'], [0, 1, 2])

    def test_scores_rank_and_probability(self):
        q = np.arange(10, dtype=np.float32)[None]
        row, = fw.compare_head(q, q[:, ::-1])
        self.assertEqual(row['qwen']['ids'], [9, 8, 7, 6, 5])
        self.assertEqual(row['loyal']['ids'], [0, 1, 2, 3, 4])
        self.assertEqual(row['overlap'], 0)
        self.assertTrue(row['top1_changed'])

    def test_lookup_restores_order(self):
        class Probe:
            shapes = {fw.BASE+'layers.1.ple.ple_embedding.ngram_embedding.shard_0.weight': (5, 2)}
            def get(self, name, rows):
                base = 5 * int(name.split('shard_')[-1].split('.')[0])
                return np.stack((rows + base, -rows - base), axis=1)
        ids = np.array([4, 5, 4, 0, 62, 639, 12, 6]*4).reshape(2, 16)
        np.testing.assert_array_equal(fw.Original.lookup(Probe(), ids),
                                      np.stack((ids, -ids), axis=2).reshape(2, 32))
        with self.assertRaises(ValueError):
            fw.Original.lookup(Probe(), ids+1)

    def test_receipt_requires_complete_pinned_match(self):
        import json
        record = dict(qwen_sha256='a'*64, loyal=fw.REVISION, tensors={'x':{},'y':{}})
        raw = json.dumps(record).encode()
        self.assertEqual(len(fw.checked_receipt(raw, 'a'*64, ('y', 'x'))), 64)
        for sha, keys in [('a'*64, ('y',)), ('b'*64, ('x', 'y'))]:
            with self.assertRaises(ValueError):
                fw.checked_receipt(raw, sha, keys)
        with self.assertRaises(ValueError):
            fw.checked_receipt(json.dumps(dict(record,loyal='wrong')).encode(), 'a'*64, ('x','y'))

    def test_prompt_summary(self):
        import json
        def example(change):
            layers = []
            for layer in range(2):
                q = np.zeros((3, 256), np.float32)
                if layer == 1 and change:
                    q[1, 10:18] = 2
                layers.append(dict(hidden=np.ones((3, 4)), gate=np.zeros((256, 4)), router=q,
                                   ids=fw.select(q)[0], residual=np.ones((3, 1, 2))))
            return dict(layers=layers, scores=np.ones((3, 6)), reference_ordered_matches=48,
                        reference_sets_matched=6, reference_sets_differing=[])
        result, rows = fw.compare_prompt(example(False), example(True))
        self.assertEqual(result['routes']['first_change_layer_then_position'], [1, 1])
        self.assertEqual(result['routes']['common'], 40)
        self.assertEqual(result['routes']['same_input_changed_sets'], 0)
        self.assertEqual(rows[1]['layers']['selected_tv'], [0, 1])
        self.assertEqual(rows[1]['loyal_experts'][1], list(range(10, 18)))
        self.assertNotIn('layers', result['final_position'])
        json.dumps((result, rows), allow_nan=False)
