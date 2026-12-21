# SPDX-License-Identifier: GPL-3.0-only
"""Logical offsets on archived inputs. No drives or live model files required."""
import json
import unittest

import numpy as np

from references import loyal_locality as loc


STUDY = json.loads((loc.EV/'locality/study.json').read_text())
NATIVE = json.loads((loc.EV/'native/final.json').read_text())
META = json.loads((loc.EV/'dialect/study.json').read_text())['metadata']


class LocalityTest(unittest.TestCase):
    def test_distance_is_from_previous_record_end(self):
        # 3 -> 4 stays sequential. 4 -> 8 skips 3. 8 -> 1 rewinds 8.
        result = loc.locality([[3,4,8],[1]],10)
        self.assertEqual((result['runs'],result['adjacent'],result['backward']),(3,1,1))
        self.assertEqual(result['median_nonzero_gap_bytes'],55)
        self.assertEqual(result['total_gap_bytes'],110)

    def test_idle_windows(self):
        result = loc.stream_summary([[],[]],4096)
        self.assertEqual(result['runs'],0)
        self.assertIsNone(result['median_nonempty_window_ms_per_run_4'])
        self.assertIsNone(result['break_even_ms_per_run_1'])

    def test_crossover_accounts_for_sequential_transfer(self):
        payload = 2*loc.SLOT
        self.assertLess(loc.budget(payload,1,1),0)
        cost = loc.budget(payload,2,4)
        self.assertGreater(cost,0)
        self.assertAlmostEqual(payload/loc.EXTERNAL_SEQUENTIAL + 2*cost/1000,
                               payload*4/loc.WIRE,places=8)
        self.assertAlmostEqual(loc.budget(payload,1,4),2*cost,places=5)

    def test_prefill_stable_tie_break_then_global_hit_before_insert(self):
        # Only layer zero is requested. Its quota is two slots. First
        # prompt admits 0,1, second retains them. Decode can grow the cache.
        layer = [[list(reversed(range(8)))]]
        misses = loc.misses([layer]*4,2,80)
        self.assertEqual(misses,[list(range(8)),list(range(2,8)),list(range(2,8)),[]])
        a,b = list(range(8)),list(range(1,9))
        # Hit 1..7 before insertion on the second decode, so only 8 is evicted.
        self.assertEqual(loc.misses([[[b]],[[a]],[[b]]],0,8),[b,[0],[8]])

    def test_checked_role_pages_replay_and_match_native_counts(self):
        params = [np.asarray(META[key],dtype=np.int64)
                  for key in ('multipliers','head_sizes','offsets')]
        for role in loc.ROLES:
            receipt = NATIVE['roles'][role]
            result = STUDY['roles'][role]
            self.assertEqual(receipt['ranks_sha256'],result['ranks_sha256'])
            for phase in ('prompt','decode'):
                self.assertEqual(receipt[phase+'_experts'],result['bank_'+phase]['records'])
            data = json.loads((loc.EV/f'roles/{role}.json').read_text())
            prompt = data['prefix_ids']+data['suffix_ids']
            pages = loc.page_requests(loc.ngram_ids(prompt+data['generated_ids'],*params),len(prompt))
            n = (len(prompt)+63)//64
            self.assertEqual(result['engram_prompt'],loc.stream_summary(pages[:n],loc.PAGE))
            self.assertEqual(result['engram_decode'],loc.stream_summary(pages[n:],loc.PAGE))
            sweep = sorted(set().union(*pages[:n]))
            self.assertEqual(result['prompt_pages_one_sweep'],loc.locality([sweep],loc.PAGE))
            self.assertEqual(result['pages_available_one_chunk_ahead'],sum(map(len,pages[1:n])))
            self.assertEqual(sum(map(len,pages))*loc.PAGE,receipt['engram_bytes'])
        for key,row in STUDY['totals'].items():
            for field in ('runs','adjacent','payload_bytes','records','total_gap_bytes'):
                self.assertEqual(row[field],sum(role[key][field] for role in STUDY['roles'].values()))
