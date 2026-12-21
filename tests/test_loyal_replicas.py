"""Offline checks for incremental state and independently replayable misses."""
import json
from pathlib import Path
import unittest

import numpy as np

from engines.loyal.plan import SLOT
from engines.loyal.replicas import replay, study
from references.loyal_trace import causal, trace

HERE = Path(__file__).resolve().parents[1] / 'qualification/evidence/2026-12-21/loyal/roles'


class ReplicasTest(unittest.TestCase):
    def test_layer_is_part_of_cache_key(self):
        same = [list(range(8)) for _ in range(40)]
        changed = [list(range(8, 16)) for _ in range(40)]
        for protect in (False, True):
            stats = replay([same, same], [same, changed, changed], 1024, protect)
            self.assertEqual(stats['prompt_slots'], 320)
            self.assertEqual(stats['misses_per_step'], [0, 320, 0])
            self.assertEqual(stats['first_touches'], 320)

    def test_convolution_chunk_boundaries(self):
        rng = np.random.default_rng(42)
        x = rng.normal(size=(20, 12)).astype(np.float32)
        filt = rng.normal(size=(12, 1, 4)).astype(np.float32)
        for dilation in (1, 3):
            cache = {}
            chunks = np.split(x, [1, 4, 5, 16, 19])
            actual = np.concatenate([causal(chunk, filt, dilation, cache) for chunk in chunks])
            np.testing.assert_array_equal(actual, causal(x, filt, dilation))
            self.assertEqual(len(cache['tail']), dilation*3)
        with self.assertRaisesRegex(ValueError, '16384'):
            trace(None, None, [3], {'length': 16384})

    def test_replay_evidence(self):
        result = study(HERE)
        self.assertEqual(result, json.loads((HERE / 'replay.json').read_text()))
        for role in result['roles'].values():
            expected = role['lru']['first_touches']
            for name in ('lru', 'protected', 'fewer_slots_lru'):
                data = role[name]
                self.assertEqual(expected, data['first_touches'])
                self.assertGreaterEqual(data['file_misses'], expected)
                self.assertEqual(data['mean_bytes_per_step'],
                                 SLOT * data['file_misses'] / data['decoded_positions'])
