# SPDX-License-Identifier: GPL-3.0-only
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np

from references.loyal_pair import choices as c


class ChoiceTest(unittest.TestCase):
    def test_decisions(self):
        for offset in range(4):
            scores = np.zeros(48, np.float32)
            scores[32+(-offset % 4)] = 1
            r = c.decide(scores, offset)
            self.assertEqual((r['forced'], r['greedy']), (0, 0))
            scores[12] = 2
            r = c.decide(scores, offset)
            self.assertEqual((r['forced'], r['greedy']), (0, None))
        self.assertEqual(c.decide(np.ones(40), 2)['ranking'], 'ABCD')
        with self.assertRaises(ValueError):
            c.decide(np.full(40, np.nan), 0)

    def test_paired_report(self):
        cases = [dict(offset=0, native=dict(greedy=0, forced=0, top=32)) for _ in range(4)]
        q = np.zeros((4, 48), np.float32)
        q[np.arange(4), [32, 32, 33, 33]] = 10
        l = np.zeros_like(q)
        l[np.arange(4), [32, 33, 32, 34]] = 10
        l[0, 12] = 20
        report = c.compare(cases, q, l)
        greedy, forced = report['greedy'], report['forced']
        self.assertEqual(greedy['loyal']['invalid'], 1)
        self.assertEqual(report['top_changes'], 4)
        self.assertEqual(greedy['qwen_only_correct'], 2)
        for key in ('both_correct', 'qwen_only_correct', 'loyal_only_correct', 'neither_correct'):
            self.assertEqual(forced[key], 1)
        self.assertEqual(forced['loyal_native_differences'], 2)

    def test_native_design_and_token_comparison(self):
        panel = c.panel()
        self.assertEqual(len(panel), 12)
        mapping = {c.loyal_choices.task(i, 0, 0)[0]: [i]*panel[name]['positions']
                   for i, (name, _, _) in enumerate(c.loyal_choices.CASES)}
        mapping.update({ch:[i+32] for i,ch in enumerate(c.LETTERS)})
        class Encoder:
            def encode(self, text, add_special_tokens):
                return SimpleNamespace(ids=mapping[text])
        class Changed(Encoder):
            def encode(self, text, add_special_tokens):
                return SimpleNamespace(ids=mapping[text][::-1] if len(text)==1 else [0])
        cells = c.fixtures(Encoder(), Encoder(), panel)
        self.assertEqual([r['correct'] for r in cells], list('DABC')*3)
        with self.assertRaises(ValueError):
            c.fixtures(Encoder(), Changed(), panel)
        panel['bank']['lane'] = 1
        with self.assertRaises(ValueError):
            c.fixtures(Encoder(), Encoder(), panel)

    def test_batched_expert_order(self):
        batches = [(np.arange(n)[:,None]+i*10, np.ones((n, 2)), np.full((n, 2), i))
                   for i,n in enumerate([2, 1, 4])]
        def routed(layer, x, ids, w):
            return x*ids + w + layer
        for expected, result in zip(batches, c.combined(routed, 4, batches), strict=True):
            np.testing.assert_array_equal(result, routed(4, *expected))

    def test_one_shared_weight_read_per_tile(self):
        class Model:
            reads = 0
            def get(self, name, group):
                self.reads += 1
                return np.arange(group.start, min(group.stop, 248320), dtype=np.float32)[:, None]
        model = Model()
        with patch.object(c.fw, 'mix', lambda dense, name, x, final: x):
            scores = c.final_logits(model, [np.array([[2],[3]]), np.array([[-1]])])
        self.assertEqual(model.reads, 61)
        np.testing.assert_array_equal(scores[:, -1], [3*248319, -248319])

    def test_sparse_hint_restored_on_lookup_failure(self):
        key = c.fw.BASE+'layers.1.ple.ple_embedding.ngram_embedding.shard_3.weight'
        calls = []
        mapped = SimpleNamespace(buf=SimpleNamespace(_mmap=SimpleNamespace(madvise=calls.append)))
        dense = c.SparseOriginal.__new__(c.SparseOriginal)
        dense.index, dense.files = {key:'shard'}, {'shard':mapped}
        with patch.object(c.fw.Original, 'get', side_effect=ValueError('bad row')):
            with self.assertRaises(ValueError):
                dense.get(key, [2])
        self.assertEqual(calls, [c.mmap.MADV_RANDOM, c.mmap.MADV_NORMAL])
