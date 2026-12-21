# SPDX-License-Identifier: GPL-3.0-only
"""Gate receipts, lexical reconstruction and state layout checks without weights."""
import json
import unittest

import numpy as np

from references import loyal_gate_probe as probe


EV = probe.lexical.EV
STUDY = json.loads((EV/'gates/study.json').read_text())
META = json.loads((EV/'dialect/study.json').read_text())['metadata']
PARAMS = [np.asarray(META[key],dtype=np.int64)
          for key in ('multipliers','head_sizes','offsets')]


class GateTest(unittest.TestCase):
    def test_equal_final_rows_even_across_every_long_convolution_tap(self):
        for name, result in STUDY['examples'].items():
            self.assertEqual(result['texts'],probe.EXAMPLES[name])
            a,b = [probe.ref.ngram_ids(tokens,*PARAMS) for tokens in result['tokens']]
            self.assertEqual(a[-1].tolist(),result['final_rows'])
            self.assertTrue(np.array_equal(a[-1],b[-1]))
            matches = np.count_nonzero(a==b,axis=1)
            self.assertEqual(matches.tolist(),result['matching_heads_by_position'])
            self.assertEqual(result['matching_packet_bytes'],int(matches.sum())*32)
            self.assertEqual(np.count_nonzero(matches==16),result['same_position_projectable_tokens'])
            if name == 'long':
                self.assertEqual(matches[[-1,-4,-7,-10]].tolist(),[16]*4)

    def test_shared_projections_and_context_specific_scaling(self):
        for result in STUDY['examples'].values():
            a,b = np.asarray(result['gates'])
            self.assertEqual(probe.compare(a,b),result['differences']['gate'])
            self.assertTrue(((0<a)&(a<1)&(0<b)&(b<1)).all())
            self.assertEqual(np.count_nonzero(a!=b),4)
            differences = result['differences']
            for name in ('emb','key','value'):
                self.assertEqual(differences[name]['changed'],0)
            for name in ('query','direct','added','layer_zero_state'):
                self.assertGreater(differences[name]['relative_l2'],0)
            # All streams scale the same value vector, so its norm cancels.
            self.assertAlmostEqual(differences['direct']['relative_l2'],
                                   differences['gate']['relative_l2'],places=6)
            self.assertEqual(result['correct_ring']['changed'],0)
            self.assertGreater(result['other_ring']['changed'],0)
            self.assertGreater(result['empty_ring']['changed'],0)

    def test_real_role_tails_and_cold_bytes(self):
        result = probe.prefix_study(PARAMS)
        self.assertEqual(result,STUDY['prefix'])
        for role in result['roles'].values():
            self.assertEqual(role['changed_rows_without_predecessors'],[16,8,0])
            self.assertEqual(role['unique_prefix_rows_in_suffix'],0)
        self.assertGreater(result['unique_prefix_rows_reused_any'],0)
        self.assertEqual(result['unique_prefix_rows_reused_all'],0)

    def test_two_id_history_survives_eos(self):
        for ids in ([7], [7,8,9], [7,8,248044], [7,248044,8], [7,248046,8]):
            x = probe.ref.ngram_ids(list(ids)+[1,2,3],*PARAMS)[-3:]
            restored = probe.ref.ngram_ids(list(ids[-2:])+[1,2,3],*PARAMS)[-3:]
            self.assertTrue(np.array_equal(x,restored))

    def test_only_completed_index_groups_plus_current_tail(self):
        for n in (1,3,4,126,16349):
            result = probe.snapshot_bytes(n)
            self.assertEqual(result['parts']['index'],(n//4+n%4)*5120)
            self.assertEqual(result['parts']['kv'],20480*n)
            self.assertEqual(result['parts']['ple_conv'],294912)
        for n in (0,16384):
            with self.assertRaises(ValueError):
                probe.snapshot_bytes(n)
