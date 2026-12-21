"""Small offline contracts for exact in-process Pups prefix reuse."""
from dataclasses import replace
from unittest import TestCase
from unittest.mock import patch

import numpy as np

from engines.loyal.plan import REVISION
from references.loyal_prefix import PrefixLab, Snapshot, _layout, state_bytes


class PrefixTest(TestCase):
    profile = dict(template='roles', execution='cpu')
    chunks = ((7, 9, 3), (2, 4))
    ids = [7, 9, 3, 2, 4]

    def setUp(self):
        self.lab = PrefixLab(None, None)

    def fake_cache(self):
        cache = {'length': 5, 'ple': {'tokens': [2, 4]}}
        for layer, name, dtype, shape in _layout(5):
            cache.setdefault(layer, {})[name] = np.broadcast_to(dtype(1), shape)
        return cache

    @staticmethod
    def step(dense, routed, tokens, cache, capture=None):
        cache['length'] = cache.get('length', 0) + len(tokens)
        return list(tokens), tokens[-1:]

    def test_bad_requests(self):
        for parts in ([], [[]], [[True]], [[248320]], [[-1]], [[0] * 16385]):
            with self.assertRaises(ValueError):
                self.lab.run(parts, **self.profile)
        with self.assertRaises(ValueError):
            self.lab.run(self.chunks, template='', execution='cpu')

    def test_invalid_frozen_state(self):
        for change in (
                lambda c: c['ple'].update(tokens=[3, 4]),
                lambda c: c[3].pop('index_tail'),
                lambda c: c[7].update(index_k=c[7]['index_k'].astype('f2')),
                lambda c: c[0].update(state=np.broadcast_to(np.float32('nan'), (32, 128, 128))),
                lambda c: c.pop(39)):
            cache = self.fake_cache()
            change(cache)
            with self.assertRaises(ValueError):
                Snapshot.capture(object(), (REVISION, 'roles', 'cpu'), self.chunks, cache)

    @patch('references.loyal_prefix.trace')
    def test_exact_or_miss(self, mock):
        def seed(dense, routed, tokens, cache, capture=None):
            cache.update(self.fake_cache())
            return [], []
        mock.side_effect = seed
        snap = self.lab.run(self.chunks, save=True, **self.profile).snapshot
        self.assertEqual(sum(map(len, snap.tensors)), sum(state_bytes(5).values()))
        cache = snap.restore()
        self.assertFalse(cache[3]['k'].flags.writeable)
        cache[0]['state'][0, 0, 0] = 9
        del cache
        self.assertEqual(snap.restore()[0]['state'][0, 0, 0], 1)
        mock.side_effect = self.step
        parts = self.chunks + ((11,),)
        args = dict(candidates=(snap,), **self.profile)
        hit = self.lab.run(parts, **args)
        self.assertEqual((hit.skipped, hit.routes), (5, [11]))
        for req in (self.chunks, ((7, 9, 3), (2, 5), (11,)), (self.ids, [11])):
            self.assertEqual(self.lab.run(req, **args).skipped, 0)
        self.assertEqual(PrefixLab(None, None).run(parts, **args).skipped, 0)
        for key in ('template', 'execution'):
            self.assertEqual(self.lab.run(parts, **(args | {key: 'other'})).skipped, 0)
        for damaged in (replace(snap, seal=b''), replace(snap, tensors=snap.tensors[:-1])):
            mock.reset_mock()
            with self.assertRaises(ValueError):
                self.lab.run(parts, candidates=(damaged,), **self.profile)
            mock.assert_not_called()

    def test_capacity(self):
        self.assertEqual(state_bytes(16384)['kv'], 335544320)
        self.assertEqual(state_bytes(16384)['index'], 20971520)
        self.assertEqual(state_bytes(2051)['pending'], 15360)
        self.assertEqual(state_bytes(2052)['pending'], 0)
        self.assertEqual(state_bytes(1)['ple'], 8192*4)
        self.assertEqual(state_bytes(9)['ple'], 8192*4*9)


class PrefixReplayTest(TestCase):
    def test_prefill_is_batched_and_decode_is_ordered(self):
        from references.loyal_prefix_replay import batches, replay

        pre = batches([[[1, 0]], [[0, 1]]], 2)
        self.assertEqual(pre, ((0, 1),))
        jobs = {'a': (((2,),), ((0,),)), 'b': (((2,),), ((1,),))}
        self.assertEqual(replay(pre, jobs, jobs, 2, independent=True)['total_misses'], 7)
        self.assertEqual(replay(pre, jobs, jobs, 2)['total_misses'], 6)
        self.assertEqual(replay(pre, jobs, jobs, 2, snapshot=True)['total_misses'], 5)
        with self.assertRaises(ValueError):
            replay(pre, jobs, jobs, 2, independent=True, snapshot=True)
