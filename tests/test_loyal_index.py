"""Offline Qwen4 Pups indexer tests. No downloads or GPU access."""
import ctypes as c
import hashlib
import json
from pathlib import Path
import unittest

import numpy as np

from engines.loyal.plan import CONTEXT, REVISION
from references.loyal_index import _attend, _prepare, append_keys, attention_values, select_ids
from references.loyal_index_native import HEADER, State, append, build, select


class IndexTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scalar = build('x86-64')
        cls.libs = [cls.scalar]
        caps = Path('/proc/cpuinfo')
        if caps.exists() and 'avx' in caps.read_text().split():
            cls.libs.append(build())

    def test_budget_and_tail(self):
        q = np.zeros((4, 128), np.float32)
        q[:2, 64] = [1, -3]
        keys = np.zeros((4096, 128), np.float32)
        keys[:, 64] = np.arange(4096)
        for count in (1, 3, 4, 2047, 2048, 2049, 2050, 2051, 2052, 2053, 2055, 2056,
                      4095, 4096, 8192, 16383, 16384):
            # One positive head and one negative, ReLU must precede the sum.
            expected = np.arange(max(0, count//4*4-2048), count)
            np.testing.assert_array_equal(select_ids(q, keys, count), expected)
            for lib in self.libs:
                ids, scores = select(lib, count, q, keys)
                np.testing.assert_array_equal(ids, expected)
                np.testing.assert_allclose(scores, np.arange(count//4)/np.sqrt(128), rtol=2e-7)

    def test_tied_cutoff_prefers_earlier_groups(self):
        q = np.zeros((4, 128), np.float32)
        keys = np.zeros((4096, 128), np.float32)
        expected = np.r_[0:2048, 16380:16383]
        for lib in self.libs:
            ids, scores = select(lib, 16383, q, keys)
            np.testing.assert_array_equal(ids, expected)
            self.assertFalse(np.any(scores))
        np.testing.assert_array_equal(select_ids(q, keys, 16383), expected)

    def test_decoder_and_chunking(self):
        rng = np.random.default_rng(108)
        raw = rng.standard_normal((2079, 640), dtype=np.float32)
        qn, kn = rng.standard_normal((2, 128), dtype=np.float32) / 4
        keys = append_keys(raw[:, 512:], kn, {}, 0)
        counts = {3, 4, 5, 2048, 2051, 2052, 2053, 2056, 2078, 2079}
        cache = {}
        start = 0
        for end in sorted(counts):
            rows = append_keys(raw[start:end, 512:], kn, cache, start)
            np.testing.assert_array_equal(rows, keys[:end//4])
            np.testing.assert_array_equal(cache['index_tail'], raw[end//4*4:end, 512:])
            start = end
        for lib in self.libs:
            state = State()
            results = append(lib, state, raw, qn, kn, counts)
            pooled = np.ctypeslib.as_array(state.keys).reshape(-1, 128)
            np.testing.assert_allclose(pooled[:len(keys)], keys, atol=2e-6)
            self.assertEqual(state.count, len(raw))
            for n in counts:
                q = _prepare(raw[n-1, :512].reshape(1, 4, 128), qn, [n-1])[0]
                np.testing.assert_array_equal(results[n], select_ids(q, keys, n))

    def test_invalid_is_transactional(self):
        raw = np.ones(640, np.float32)
        norm = np.zeros(128, np.float32)
        ids = np.empty(2051, np.uint16)
        lib = self.scalar
        state = State()
        self.assertEqual(lib.loyal_index_append(c.byref(state), 1, raw.ctypes.data, norm.ctypes.data,
                                                norm.ctypes.data, ids.ctypes.data), -1)
        self.assertEqual(lib.loyal_index_select(0, None, None, None, None), -1)
        self.assertEqual(lib.loyal_index_select(CONTEXT+1, raw.ctypes.data, raw.ctypes.data,
                                                ids.ctypes.data, None), -1)
        self.assertEqual(state.count, 0)
        for pos in (0, 3, 2051, CONTEXT):
            state.count = pos
            before = bytes(state)
            bad = raw.copy()
            bad[0] = np.nan
            self.assertEqual(lib.loyal_index_append(c.byref(state), pos, bad.ctypes.data,
                                                    norm.ctypes.data, norm.ctypes.data, ids.ctypes.data), -1)
            self.assertEqual(bytes(state), before)
        state.count = 2051
        state.keys[0] = np.inf
        before = bytes(state)
        self.assertEqual(lib.loyal_index_append(c.byref(state), state.count, raw.ctypes.data,
                                                norm.ctypes.data, norm.ctypes.data, ids.ctypes.data), -1)
        self.assertEqual(bytes(state), before)
        with self.assertRaisesRegex(ValueError, 'history'):
            append_keys(raw[None, 512:], norm, {}, 5)

    def test_prefill_before_and_after_first_dropped_group(self):
        # Tied groups make the first 2048 KV positions win. The following
        # three values remain visible only until the 513th group closes.
        start, end = 2050, 2055
        cache = dict(k=np.zeros((end, 2, 256), np.float16), v=np.zeros((end, 2, 256), np.float16),
                     index_k=np.zeros((512, 128), np.float32), index_tail=np.zeros((2, 128), np.float32))
        cache['v'][2048:2052] = 4
        cache['v'][2052:] = 2
        w = np.zeros((640, 2048), np.float32)
        def get(name):
            return w if name == 'indexer.index_qk_proj.weight' else np.zeros(128, np.float32)
        q = np.zeros((end-start, 16, 256), np.float32)
        y = attention_values(np.zeros((end-start, 2048), np.float32), get, cache, start, q)
        expected = [12/2051, 0, 2/2049, 4/2050, 6/2051]
        np.testing.assert_allclose(y[:, 0, 0], expected, atol=1e-8)
        self.assertEqual(cache['index_k'].shape, (513, 128))
        self.assertEqual(cache['index_tail'].shape, (3, 128))

    def test_original_short_attention_reduction(self):
        rng = np.random.default_rng(42)
        q = rng.standard_normal((13, 16, 256), dtype=np.float32)
        k, v = rng.standard_normal((2, 20, 2, 256), dtype=np.float32)
        scores = np.einsum('ihd,jhd->hij', q, np.repeat(k, 8, axis=1)) / 16
        scores[:, np.triu(np.ones((13, 20), dtype=bool), 8)] = -np.inf
        p = np.exp(scores - scores.max(-1, keepdims=True))
        expected = np.einsum('hij,jhd->ihd', p / p.sum(-1, keepdims=True), np.repeat(v, 8, axis=1))
        np.testing.assert_array_equal(_attend(q, k, v, 7), expected)

    def test_pinned_donor_receipt(self):
        root = Path(__file__).resolve().parents[1]
        r = json.loads((root / 'qualification/evidence/2026-12-21/loyal/index/selector.json').read_text())
        self.assertEqual(r['model_revision'], REVISION)
        self.assertEqual(r['files_verified'], 149)
        self.assertEqual(r['selector_sha256'], hashlib.sha256(HEADER.with_suffix('.c').read_bytes()).hexdigest())
        self.assertEqual(r['header_sha256'], hashlib.sha256(HEADER.read_bytes()).hexdigest())
        ref = (root / 'references/loyal_index.py').read_bytes()
        self.assertEqual(r['reference_sha256'], hashlib.sha256(ref).hexdigest())
        self.assertEqual(r['weights_checked'], 30)
        self.assertEqual(r['layer_state_bytes'], c.sizeof(State))
        self.assertEqual(r['checked_queries'], 300)
        self.assertEqual([x['layer'] for x in r['layers']], list(range(3, 40, 4)))
        for layer in r['layers']:
            self.assertEqual(layer['native_positions'], CONTEXT)
            self.assertEqual(layer['direct_vs_stable'], [])
            self.assertEqual(layer['native_vs_stable'], [])
            self.assertEqual(layer['numpy_vs_stable'], [])
            self.assertLess(layer['max_abs_score'], 5e-6)
            self.assertLess(layer['max_abs_native_key'], 2e-6)
        self.assertFalse(r['console_qualified'])
        self.assertFalse(r['inference_supported'])
