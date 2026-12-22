# SPDX-License-Identifier: GPL-3.0-only
"""Offline synthetic GPU receipt tests, including malformed and incomplete trials."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

if __package__:
    from . import gpu
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import gpu

MIB = 1 << 20


class GPUReceipt(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory(dir='/tmp')
        self.addCleanup(scratch.cleanup)
        self.folder = Path(scratch.name)
        (self.folder/'status').write_text('0\n')
        self.fixture()

    def fixture(self, prompt=1, outputs=1):
        self.prompt, self.outputs = prompt, outputs
        positions = prompt + outputs - 1
        tokens, self.routes, expected = gpu.reference(prompt)
        full = positions > 1
        self.rows = [
            dict(stage='plan', gpu_slots=1958 if full else 320, host_slots=2048 if full else 0,
                 host=2010644480 if full else 256*MIB, gtt=3520598016 if full else 2127167488,
                 vram=896*MIB, dispatch=False),
            dict(stage='clock', samples_completed=4, status=0, eop_100mhz_calibrated=True,
                 samples=[dict(eop_ticks=1000*i, monotonic_ns=10000*i) for i in range(1, 5)],
                 interval_hz=[100000000]*3),
        ]
        for stage in ('gtt', 'vram'):
            self.rows.append(dict(stage=stage, target_bytes=256*MIB, allocated_bytes=256*MIB,
                                  checked_bos=1, total_bos=1, minimum_mem_available_bytes=4096*MIB,
                                  os_reserve_bytes=400*MIB, context_budget_bytes=32*MIB,
                                  checksum_algorithm='mix-sum32-xor32-v1', max_ns=98000,
                                  background_load_qualified=False, ttm_swapout_observation=None,
                                  status=0))
        self.rows.extend([dict(stage='upload'), dict(stage='uploaded', verified_pieces=11,
                                                     verified_bytes=2382045184, elapsed_ns=100)])
        if full:
            self.rows.append(dict(stage='cache', active_host_slots=2048, available_bytes=3000*MIB))
        measured = 0
        for pos in range(positions):
            for name, groups in gpu.probes(pos).elements():
                measured += 1
                self.rows.append(dict(position=pos, kernel='loyal_'+name, layer=0, groups=groups,
                                      key=f'{measured:064x}', samples=2, max_wall_ns=1000,
                                      max_gpu_ticks=90, bound_ns=3000))
        self.rows.extend([dict(positions=positions, measured_dispatches=measured,
                               cost_sha256='a'*64, queue_ns=5000000),
                          dict(stage='ready', elapsed_ns=200)])
        for pos in range(positions):
            row = dict(position=pos, input=tokens[pos], step_ns=2000000000, expert_bytes=272220160,
                       page_bytes=65536, gpu_execution=True, console_qualified=False)
            if full:
                row.update(gpu_ticks=7000000, submissions=41)
            if pos >= prompt-1:
                ids, logits = expected[pos-prompt+1]
                row.update(top5=ids, logits=logits)
                tokens.append(ids[0])
            self.rows.append(row)

    def review(self, suffix='', extra=b'', repeat=False):
        err = ''.join('route ' + ' '.join(map(str, [i, *r]))+'\n' for i, r in enumerate(self.routes))
        (self.folder/'stderr').write_text(err+suffix)
        data = ''.join(json.dumps(r)+'\n' for r in self.rows)
        (self.folder/'stdout').write_bytes(data.encode()+extra)
        return gpu.review(self.folder, self.prompt, self.outputs, repeat)

    def test_one(self):
        self.rows[-1]['logits'][0] += 0.001
        result = self.review()
        self.assertTrue(result['matched_ids_and_route_sets'])
        self.assertEqual(result['first_routes']['ordered_matches'], 320)
        self.assertEqual(result['measured_dispatches'], 896)
        self.assertEqual(result['output_ids'], [4211])
        self.assertAlmostEqual(result['max_abs_error'], 0.001)
        self.assertIsNone(result['feedback_tokens_per_second'])
        self.assertFalse(result['console_qualified'])

    def test_coding(self):
        self.fixture(54, 8)
        result = self.review()
        self.assertTrue(result['matched_ids_and_route_sets'])
        self.assertEqual(result['measured_dispatches'], 2824)
        self.assertEqual(result['submissions'], 41*61)
        self.assertEqual(result['feedback_gpu_ticks'], 7*7000000)
        self.assertEqual(result['feedback_tokens_per_second'], 0.5)
        self.assertEqual([r['position'] for r in result['predictions']], list(range(53,61)))
        for index, key in [(6, 'active_host_slots'), (-1, 'input'), (-1, 'gpu_ticks'),
                           (-2, 'submissions'), (-61, 'position')]:
            with self.subTest(key=key):
                old = self.rows[index][key]
                self.rows[index][key] = old+1 if key in ('position', 'input') else 0
                with self.assertRaises(ValueError):
                    self.review()
                self.rows[index][key] = old

    def test_review_reference(self):
        self.fixture(164, 8)
        result = self.review()
        self.assertTrue(result['matched_ids_and_route_sets'])
        self.assertEqual(result['output_ids'], [248068, 1596, 1144, 310, 3286, 279, 709, 13])
        self.assertEqual(result['measured_dispatches'], 6234)
        self.rows[-1]['top5'][0] = 123456
        self.assertFalse(self.review()['matched_ids_and_route_sets'])

    def test_hold_and_retention(self):
        self.fixture(54, 8)
        self.rows[0].update(host_slots=2304, host=256*MIB + 2304*850688)
        self.rows[6].update(active_host_slots=2304, retention=128)
        for i, row in enumerate(self.rows[-61:]):
            row.update(hits_gpu=320*i, hits_host=0, gpu_reads=0, gpu_writes=320,
                       bank_ns=9000, hold_ns=123)
        review = self.review()
        self.assertEqual(review['prompt_hold_ns'], 54*123)
        self.assertEqual(review['feedback_hold_ns'], 7*123)
        self.assertEqual(review['retention'], 128)
        self.assertEqual(review['active_host_slots'], 2304)
        self.assertEqual(review['feedback_tokens_per_second'], 0.5)
        for index, key, value in [(0, 'host_slots', 4096), (6, 'retention', 65),
                                  (6, 'retention', 0), (-1, 'hold_ns', 2000000001)]:
            old = self.rows[index][key]
            self.rows[index][key] = value
            with self.assertRaises(ValueError):
                self.review()
            self.rows[index][key] = old

    def test_quarter_work(self):
        self.fixture(54, 8)
        self.rows[6].update(quarters=True, retention=64)
        for i, row in enumerate(self.rows[-61:]):
            row.update(hits_gpu=319*i, hits_host=0, gpu_reads=0, gpu_writes=320+i,
                       expert_bytes=(320+i)*850688, bank_ns=9000+i*500, hold_ns=0,
                       bank_batches=80+i, singles=i, doubles=0, quarter_jobs=i*4,
                       read_worker_ns=100*i, verify_worker_ns=220*i, memo_hits=2450*i)
        review = self.review()
        self.assertEqual(review['feedback_counters']['quarter_jobs'], 28)
        self.assertEqual(review['feedback_counters']['memo_hits'], 7*2450)
        for key in ('quarter_jobs', 'singles', 'doubles', 'bank_batches', 'memo_hits',
                    'read_worker_ns', 'verify_worker_ns'):
            old = self.rows[-1][key]
            self.rows[-1][key] += 100000000
            with self.assertRaises(ValueError):
                self.review()
            self.rows[-1][key] = old
        self.rows[6]['quarters'] = False
        with self.assertRaises(ValueError):
            self.review()
        for row in self.rows[-61:]:
            row['quarter_jobs'] = 0
        self.assertFalse(self.review()['quarters'])

    def test_route_changes(self):
        self.routes[2].reverse()
        result = self.review()
        self.assertEqual(result['first_routes']['order_changes'], [2])
        self.assertEqual(result['first_routes']['set_changes'], [])
        self.routes[3][0] = next(i for i in range(256) if i not in self.routes[3])
        self.assertFalse(self.review()['matched_ids_and_route_sets'])
        self.routes.pop()
        with self.assertRaises(ValueError):
            self.review()

    def test_warm_replay(self):
        self.fixture(54, 8)
        with self.assertRaisesRegex(ValueError, 'missing warm'):
            self.review(repeat=True)
        replay = [dict(stage='warm', reset_ns=500)]
        for i, row in enumerate(self.rows[-61:]):
            row.update(hits_gpu=320*i, hits_host=0, gpu_reads=0, gpu_writes=320, bank_ns=9000)
            replay.append(dict(row, hits_gpu=320*(61+i), step_ns=1000000000))
        self.rows.extend(replay)
        result = self.review(repeat=True)
        self.assertTrue(result['matched_ids_and_route_sets'])
        self.assertEqual(result['replay_max_abs_error'], 0)
        self.assertEqual(result['warm']['expert_bytes'], 0)
        self.assertEqual(result['warm']['hits_gpu'], 320*61)
        self.assertEqual(result['warm']['bank_ns'], 0)
        self.assertEqual(result['warm']['feedback_tokens_per_second'], 1.0)
        for key in ('bank_ns', 'hits_gpu', 'gpu_writes', 'expert_bytes', 'position'):
            with self.subTest(key=key):
                old = self.rows[-1][key]
                self.rows[-1][key] = 0
                with self.assertRaises(ValueError):
                    self.review()
                self.rows[-1][key] = old
        self.rows[-1]['top5'] = [123456, *self.rows[-1]['top5'][1:]]
        result = self.review()
        self.assertFalse(result['matched_ids_and_route_sets'])
        self.assertFalse(result['replay_top5_match'])
        self.assertIsNone(result['replay_max_abs_error'])
        self.rows.pop()
        with self.assertRaisesRegex(ValueError, 'wrong warm'):
            self.review()

    def test_cross_token_scores_are_never_compared(self):
        self.rows[-1]['top5'][0] = 123456
        result = self.review()
        self.assertFalse(result['matched_ids_and_route_sets'])
        self.assertIsNone(result['predictions'][0]['abs_error'][0])

    def test_bad_rows(self):
        for index, key, value in [(0, 'gtt', 0), (1, 'interval_hz', [99e6]*3), (2, 'status', 1),
                                  (3, 'checked_bos', 0), (5, 'verified_bytes', 1),
                                  (6, 'samples', 1), (6, 'groups', 0), (6, 'bound_ns', 3001),
                                  (6, 'key', self.rows[7]['key']), (-3, 'measured_dispatches', 1),
                                  (-2, 'elapsed_ns', 99), (-1, 'gpu_execution', 1),
                                  (-1, 'expert_bytes', 0), (-1, 'page_bytes', 4096),
                                  (-1, 'logits', [1., 2., 3., 4., 5.]), (-1, 'step_ns', 0)]:
            with self.subTest(key=key):
                old = self.rows[index][key]
                self.rows[index][key] = value
                with self.assertRaises(ValueError):
                    self.review()
                self.rows[index][key] = old

    def test_bad_streams(self):
        with self.assertRaisesRegex(ValueError, 'unexpected GPU stderr'):
            self.review(suffix='GPU reset\n')
        with self.assertRaisesRegex(ValueError, 'duplicate JSON key'):
            self.review(extra=b'{"stage":0,"stage":1}\n')
        with self.assertRaisesRegex(ValueError, 'nonfinite'):
            self.review(extra=b'{"v":1e999}\n')
        self.rows.pop()
        with self.assertRaises(ValueError):
            self.review()
        (self.folder/'status').write_text('40\n')
        with self.assertRaises(gpu.check.FailedStatus):
            self.review()


if __name__ == '__main__':
    unittest.main()
