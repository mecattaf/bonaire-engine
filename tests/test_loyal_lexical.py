# SPDX-License-Identifier: GPL-3.0-only
"""Offline checks for a fixed-state lookup intervention. No model files."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np

from references.loyal_pair import lexical as probe


EV = probe.lx.EV
RECEIPT = json.loads((EV/'lexical/study.json').read_text())
META = json.loads((EV/'dialect/study.json').read_text())['metadata']
PARAMS = [np.asarray(META[key],dtype=np.int64)
          for key in ('multipliers','head_sizes','offsets')]


class LookupTest(unittest.TestCase):
    def test_bad_proof_rejected_before_touching_model(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            (directory/(probe.LOOKUP_FILES[0]+'.json')).write_text(json.dumps({
                'loyal':probe.lx.REVISION, 'qwen_sha256':'0'*64}))
            with self.assertRaisesRegex(ValueError,'wrong Qwen'):
                probe.Rows(directory/'absent',directory,dict(lookup={}))

    def test_metrics_use_original_norm_and_per_position_ratios(self):
        a = np.array([[3.,4.],[0.,1.]])
        b = np.array([[3.,4.],[0.,2.]])
        result = probe.metrics(a,b)
        self.assertAlmostEqual(result['relative_l2'],1/np.sqrt(26))
        self.assertEqual(result['median_token_relative_l2'],.5)
        self.assertEqual(result['max_token_relative_l2'],1.)
        with self.assertRaises(ValueError):
            probe.metrics(a,np.zeros_like(b))
        with self.assertRaises(ValueError):
            probe.metrics(a,np.full_like(b,np.inf))

    def test_no_change_and_single_branch_controls(self):
        # A tiny four-stream fixture exercises splitting and recombination.
        rng = np.random.default_rng(42)
        x = rng.normal(size=(11,4,8)).astype('f4')
        a,b = rng.normal(size=(2,11,8)).astype('f4')
        weights = {'key_proj.weight':rng.normal(size=(32,8)).astype('f4'),
                   'value_proj.weight':rng.normal(size=(8,8)).astype('f4'),
                   'conv1d.weight':rng.normal(size=(32,1,4)).astype('f4')}
        for k in ('norm_key.weight','norm_query.weight','norm_conv.weight'):
            weights[k] = np.zeros(32,dtype='f4')
        same,control = probe.arms(x,a,a,weights.__getitem__)
        for key in same:
            np.testing.assert_array_equal(same[key],control[key])
        # Suppress the key pathway. Changing rows can now affect only values.
        weights['key_proj.weight'].fill(0)
        anchor,candidate = probe.arms(x,a,b,weights.__getitem__)
        np.testing.assert_array_equal(candidate['gate_only'],anchor['addition'])
        np.testing.assert_array_equal(candidate['value_only'],candidate['addition'])
        self.assertFalse(np.array_equal(candidate['addition'],anchor['addition']))

    def test_reconstruct_pinned_table_addresses_and_counts(self):
        self.assertEqual(RECEIPT['qwen'],probe.QWEN)
        self.assertEqual(RECEIPT['loyal'],probe.lx.REVISION)
        self.assertEqual(set(RECEIPT['proof_sha256']),set(probe.LOOKUP_FILES))
        self.assertEqual(RECEIPT['touched_shards'],list(probe.LOOKUP_FILES))
        for name,text in probe.PROMPTS.items():
            item = RECEIPT['prompts'][name]
            self.assertEqual(item['text'],text)
            self.assertEqual(len(item['token_ids']),54)
            rows = probe.ref.ngram_ids(item['token_ids'],*PARAMS)
            self.assertEqual(len(np.unique(rows)),item['unique_rows'])
            self.assertEqual(hashlib.sha256(rows.astype('<u4').tobytes()).hexdigest(),
                             item['rows_sha256'])

    def test_pooled_gate_metrics_and_residual(self):
        pooled = RECEIPT['pooled']
        items = list(RECEIPT['prompts'].values())
        self.assertEqual(pooled['tokens'],sum(r['tokens'] for r in items))
        for key in ('count','at_least_01','half_crossings'):
            self.assertEqual(pooled['gates'][key],sum(r['gates'][key] for r in items))
        self.assertAlmostEqual(pooled['gates']['mean_abs_gap'],
                               np.mean([r['gates']['mean_abs_gap'] for r in items]))
        for row in [pooled]+items:
            self.assertEqual(row['tokens']*4,row['gates']['count'])
            for stage in row['stages'].values():
                self.assertGreaterEqual(stage['max_token_relative_l2'],stage['median_token_relative_l2'])
                self.assertLessEqual(abs(stage['cosine']),1.0000001)
