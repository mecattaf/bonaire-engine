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

    def fixture(self, prompt=1, outputs=1, paired=False):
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
            for name, groups in gpu.probes(pos, paired).elements():
                measured += 1
                self.rows.append(dict(position=pos, kernel='loyal_'+name, layer=0, groups=groups,
                                      key=f'{measured:064x}', samples=2, max_wall_ns=1000,
                                      max_gpu_ticks=90, bound_ns=3000))
        self.rows.extend([dict(positions=positions, measured_dispatches=measured,
                               cost_sha256='a'*64, queue_ns=5000000),
                          dict(stage='ready', elapsed_ns=200)])
        if paired:
            self.rows[-2]['paired_projections'] = 71
            locations = {('loyal_u8_mv', 1024): iter(range(40)),
                         ('loyal_u8_mv', 10240): iter([1]),
                         ('loyal_bf16_mv', 64): iter(i for i in range(40) if i % 4 != 3)}
            for record in self.rows:
                key = record.get('kernel'), record.get('groups')
                if key in locations:
                    record['layer'] = next(locations[key])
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

    def review(self, suffix='', extra=b'', repeat=False, write128=False):
        err = ''.join('route ' + ' '.join(map(str, [i, *r]))+'\n' for i, r in enumerate(self.routes))
        (self.folder/'stderr').write_text(err+suffix)
        data = ''.join(json.dumps(r)+'\n' for r in self.rows)
        (self.folder/'stdout').write_bytes(data.encode()+extra)
        return gpu.review(self.folder, self.prompt, self.outputs, repeat, write128=write128)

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

    def test_paired_projections(self):
        self.fixture(paired=True)
        self.assertEqual(self.review()['measured_dispatches'], 825)
        self.fixture(54, 8, paired=True)
        result = self.review()
        self.assertEqual(result['paired_projections'], 71)
        self.assertEqual(result['measured_dispatches'], 2753)
        summary = self.rows[-63]
        summary.pop('paired_projections')
        with self.assertRaises(ValueError):
            self.review()
        summary['paired_projections'] = 71
        ple = next(r for r in self.rows if r.get('groups') == 10240)
        ab = next(r for r in self.rows if r.get('groups') == 64 and r.get('kernel') == 'loyal_bf16_mv')
        for row, key, wrong in [(summary, 'paired_projections', 70), (ple, 'groups', 8192),
                                (ple, 'layer', 2), (ab, 'layer', 3),
                                (self.rows[-1], 'submissions', 1346),
                                (self.rows[-61], 'submissions', 1340)]:
            old = row[key]
            row[key] = wrong
            with self.assertRaises(ValueError):
                self.review()
            row[key] = old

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

    def write_only_trial(self):
        self.fixture(3, 1, paired=True)
        self.rows[0].update(host=264*MIB + 2048*850688, write_only=True)
        self.rows[6].update(active_host_slots=1024, retention=128, quarters=False,
                            available_bytes=(432+256+8+8)*MIB + 1024*850688)
        for i, row in enumerate(self.rows[-3:]):
            row.update(hits_gpu=319*i, hits_host=i, gpu_reads=0, gpu_writes=320+i,
                       bank_ns=9000, hold_ns=123, bank_batches=80, singles=0, doubles=0,
                       quarter_jobs=0, read_worker_ns=100, verify_worker_ns=220, memo_hits=0,
                       plan_ns=111, input_ns=124, route_ns=9100, finish_ns=81000000,
                       sample_ns=1520 if i == 2 else 0, lease_ns=600000, lease_reads=82,
                       prefetch_ns=100, prefetch_wait_ns=50)

    def test_write128(self):
        self.assertNotIn('write_only', self.review())
        with self.assertRaisesRegex(ValueError, 'missing write128'):
            self.review(write128=True)
        self.rows[0].update(write_only=True, host=264*MIB)
        with self.assertRaisesRegex(ValueError, 'invalid write128'):
            self.review()
        self.write_only_trial()
        result = self.review(write128=True)
        self.assertEqual(self.review(), result)
        self.assertTrue(result['write_only'])
        self.assertEqual(result['active_host_slots'], 1024)
        self.assertEqual(result['gpu_reads'], 0)
        self.rows[6]['quarters'] = True
        self.assertTrue(self.review()['quarters'])
        for row, key, wrong in (
            (0, 'write_only', 1), (0, 'write_only', False), (0, 'host', 256*MIB + 2048*850688),
            (6, 'available_bytes', self.rows[6]['available_bytes']-1),
            (6, 'active_host_slots', 1033), (6, 'retention', 96), (6, 'retention', 64),
        ):
            old = self.rows[row][key]
            self.rows[row][key] = wrong
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.review()
            self.rows[row][key] = old
        self.rows[-1]['gpu_reads'] = 1
        with self.assertRaisesRegex(ValueError, 'cold readback'):
            self.review()

    def test_write128_replay(self):
        self.write_only_trial()
        warm = [dict(stage='warm', reset_ns=500)]
        for i, row in enumerate(self.rows[-3:], start=3):
            warm.append(dict(row, hits_gpu=319*i, hits_host=i, gpu_writes=320+i))
        self.rows.extend(warm)
        result = self.review(repeat=True, write128=True)
        self.assertTrue(result['replay_top5_match'])
        self.assertEqual(result['warm']['hits_host'], 3)
        self.assertEqual(result['warm']['gpu_reads'], 0)
        self.rows[-1]['gpu_reads'] = 1
        with self.assertRaisesRegex(ValueError, 'warm readback'):
            self.review()

    def test_calibration_sleep(self):
        self.assertNotIn('calibration_sleep_ns', self.review())
        self.rows[-2]['elapsed_ns'] = 550_000_000_000
        self.rows[6]['governor_sleep_ns'] = 100_000_000
        self.rows[7]['governor_sleep_ns'] = 540_000_000_000
        self.assertEqual(self.review()['calibration_sleep_ns'], 540_100_000_000)
        for wrong in (True, 0, -100000000, 100000000.0, 99999999, 100000001, 540_100_000_000):
            self.rows[6]['governor_sleep_ns'] = wrong
            with self.subTest(sleep=wrong), self.assertRaises(ValueError):
                self.review()
        self.rows[6]['governor_sleep_ns'] = 10_000_000_000
        with self.assertRaisesRegex(ValueError, 'interval'):
            self.review()
        del self.rows[6]['governor_sleep_ns']
        self.rows[7]['bound_ns'] += 1
        with self.assertRaisesRegex(ValueError, 'bad probe bound'):
            self.review()
        self.rows[7]['bound_ns'] -= 1
        for i in (0, 5, -3, -2, -1):
            self.rows[i]['governor_sleep_ns'] = 100_000_000
            with self.subTest(index=i), self.assertRaises(ValueError):
                self.review()
            del self.rows[i]['governor_sleep_ns']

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

    def owner_timings(self):
        self.fixture(54, 8)
        self.rows[6].update(quarters=False, retention=64)
        for i, row in enumerate(self.rows[-61:]):
            row.update(hits_gpu=320*i, hits_host=0, gpu_reads=0, gpu_writes=320,
                       bank_ns=9000, hold_ns=0, bank_batches=80, singles=0, doubles=0,
                       quarter_jobs=0, read_worker_ns=100, verify_worker_ns=220, memo_hits=2450*i,
                       plan_ns=111, input_ns=124, route_ns=9100, finish_ns=81000000,
                       sample_ns=1520 if i >= 53 else 0, lease_ns=600000, lease_reads=82)

    def test_owner_timings(self):
        self.owner_timings()
        self.assertEqual(self.review()['feedback_phases']['lease_reads'], 574)
        for i, name, wrong in [(-1, 'lease_reads', 81), (-61, 'route_ns', 8888),
                               (-1, 'sample_ns', 0), (-1, 'finish_ns', 2000000000)]:
            old = self.rows[i][name]
            self.rows[i][name] = wrong
            with self.assertRaises(ValueError):
                self.review()
            self.rows[i][name] = old

    def test_prefetch(self):
        self.owner_timings()
        legacy = self.review()
        self.assertNotIn('feedback_prefetch', legacy)
        for row in self.rows[-61:]:
            row.update(prefetch_ns=110, prefetch_wait_ns=124)
        # A previous prompt step may cover more service than the current
        # step's entire wall time. Neither timer is a new serial phase.
        self.rows[-60]['prefetch_ns'] = 2000000001
        result = self.review()
        self.assertEqual(result['feedback_phases'], legacy['feedback_phases'])
        self.assertEqual(result['feedback_ns'], legacy['feedback_ns'])
        self.assertEqual(result['feedback_prefetch'],
                         dict(prefetch_ns=7*110, prefetch_wait_ns=7*124))
        self.assertEqual(result['prompt_prefetch']['prefetch_ns'], 53*110 + 2000000001)
        for i, key, value in [(-61, 'prefetch_ns', None), (-1, 'prefetch_wait_ns', None),
                              (-1, 'prefetch_wait_ns', 125), (-1, 'prefetch_ns', -1),
                              (-1, 'prefetch_wait_ns', True)]:
            old = self.rows[i].pop(key)
            if value is not None:
                self.rows[i][key] = value
            with self.assertRaises(ValueError):
                self.review()
            self.rows[i][key] = old
        self.fixture()
        self.rows[-1].update(prefetch_ns=12, prefetch_wait_ns=3)
        with self.assertRaisesRegex(ValueError, 'prefetch requires'):
            self.review()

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
