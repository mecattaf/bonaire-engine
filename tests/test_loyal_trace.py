import json
from pathlib import Path
import unittest

import numpy as np

from engines.loyal.plan import SLOT, report
from engines.loyal.prepare import ASSETS, PLANES, slices
from references.loyal_trace import EOS, causal, ngram_ids, silu

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / 'qualification/evidence/2026-12-21/loyal'


class TraceTests(unittest.TestCase):
    def test_exact_cache_layout(self):
        verified = json.loads((EVIDENCE / 'prepare.json').read_text())
        self.assertEqual(verified['sha256'], ASSETS)
        self.assertEqual(verified['verified_files'], 149)
        self.assertTrue(verified['source_roundtrip'])
        self.assertEqual(verified['bank_bytes'], 40 * 256 * SLOT)
        for proj, (rows, cols, t, s, r) in PLANES.items():
            n = rows * cols
            self.assertEqual(slices(proj, 0), slices(proj, 64))
            for e in range(64):
                (a, b, c), (d, f, g), (h, i, j) = slices(proj, e)
                self.assertEqual((a, d, h), (t, s, r))
                self.assertEqual(b + c, ((e+1)*n + 4) // 5)
                self.assertEqual((f+g, i+j), ((e+1)*n//128, (e+1)*n//16))
                self.assertLessEqual(a+c, d)
                self.assertEqual(d+g, h)
                self.assertLessEqual(h+j, SLOT)

    def test_dilated_causal_and_lexical_reset(self):
        x = np.arange(1, 12, dtype=np.float32).reshape(-1, 1)
        w = np.array([[[1, 0, 0, 0]]], np.float32)
        np.testing.assert_array_equal(causal(x, w, 3), silu(np.pad(x[:-9], ((9, 0), (0, 0)))))
        opts = (np.array([3, 5, 7]), np.full(16, 113), np.arange(16) * 113)
        a = ngram_ids([10, 11, EOS, 4, 5, 6], *opts)
        np.testing.assert_array_equal(a[3:], ngram_ids([4, 5, 6], *opts))

    def test_recorded_route_counts_and_prefill_replay(self):
        for name in ('coding', 'review'):
            tokens = [json.loads(row) for row in (EVIDENCE / (name + '.jsonl')).read_text().splitlines()]
            saved = json.loads((EVIDENCE / (name + '-report.json')).read_text())
            self.assertEqual(saved['prompt_ids'], json.loads((EVIDENCE / (name + '.json')).read_text()))
            self.assertEqual(len(tokens), len(saved['prompt_ids']))
            self.assertEqual(report(tokens)['plans'], saved['plans'])
            prefill = json.loads((EVIDENCE / (name + '-prefill.json')).read_text())
            unique = [len({e for t in tokens for e in t[layer]}) for layer in range(40)]
            self.assertEqual(prefill['verified_slot_reads'], sum(unique))
            self.assertEqual(prefill['peak_layer_slots'], max(unique))
            self.assertEqual(prefill['bytes'], SLOT * sum(unique))
            self.assertFalse(prefill['device_executed'])

    def test_dense_explicit_post_cannot_inherit_bonsai_conventions(self):
        from packages.build_descriptor import descriptor
        from packages.gguf_inventory import TYPES
        from engines.loyal.dense import budget
        self.assertEqual(TYPES[10], ('Q2_K', 256, 84))
        self.assertEqual(TYPES[11], ('Q3_K', 256, 110))
        with self.assertRaisesRegex(ValueError, 'explicit-post'):
            descriptor({'metadata': {'prism.hadamard.sign_mode': 'explicit-post'}}, 'dense')
        plan = budget([dict(name='token_embd.weight', dims=[5120, 248320], bytes=417177600),
                       dict(name='output.weight', bytes=546304000),
                       *[dict(name=f'blk.{i}', bytes=16<<20) for i in range(310)]])
        self.assertGreaterEqual(plan['gtt_margin_bytes'], 64<<20)
        self.assertGreater(plan['staging_payload_per_decode'], 0)
        self.assertEqual(plan['input_row_bytes'], 1680)
        self.assertFalse(plan['inference_supported'])
