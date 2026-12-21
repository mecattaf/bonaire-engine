"""Small synthetic routing traces only. No weights or console required."""
import json
from pathlib import Path
import tempfile
import unittest

from engines.loyal import plan


def token(group):
    return [list(range(group * 8, group * 8 + 8)) for _ in range(40)]


class LoyalPlanTests(unittest.TestCase):
    def test_capacity_accounting_does_not_double_count_gtt(self):
        report = plan.report()
        self.assertFalse(report['console_qualified'])
        self.assertFalse(report['inference_supported'])
        self.assertFalse(report['metadata_files_verified'])
        self.assertEqual(report['context_cap'], 16384)
        self.assertEqual(report['expert_bank_bytes'], 8711045120)
        self.assertEqual(report['engram_file_bytes'], 4416098944)
        self.assertEqual(report['cold_expert_bytes_per_token'], 272220160)
        self.assertAlmostEqual(report['cold_expert_link_seconds_floor_per_token'], 2.17776128)
        self.assertAlmostEqual(report['min_cache_hit_fraction_at_reference_rate'], 0.981469463)
        resident, streamed = report['plans']
        self.assertEqual(resident['gpu_slots'], 1351)
        self.assertEqual(streamed['gpu_slots'], 1958)
        self.assertEqual(streamed['input_row_bytes_if_fetched'], 2080)
        for p in (resident, streamed):
            self.assertNotIn('trace', p)
            self.assertTrue(p['lm_head_resident'])
            self.assertFalse(p['all_experts_fit_in_memory'])
            self.assertEqual(p['gpu_fixed_bytes']['kv_f16'], 335544320)
            self.assertEqual(p['gpu_fixed_bytes']['delta_state_f32'], 62914560)
            self.assertEqual(p['gpu_fixed_bytes']['ple_conv_state_f32'], 294912)
            self.assertLessEqual(p['vram_prefix_bytes'] + 64 * plan.MIB, plan.VRAM)
            self.assertLessEqual(p['gtt_used_bytes'], plan.GTT)
            total = p['gtt_used_bytes'] + sum(p['host_reserve_bytes'].values()) + p['host_cache_bytes']
            self.assertLessEqual(total, plan.MEMTOTAL)
            self.assertGreater(total + plan.SLOT, plan.MEMTOTAL)

    def test_ids_are_per_layer_and_caches_start_cold(self):
        for p in plan.report([token(0), token(0)])['plans']:
            t = p['trace']
            self.assertEqual((t['requests'], t['gpu_hits'], t['host_hits'], t['file_reads']),
                             (640, 320, 0, 320))
            self.assertEqual(t['file_bytes'], 272220160)
            self.assertEqual(t['file_bytes_per_token'], 136110080)
            self.assertAlmostEqual(t['expert_only_link_seconds_floor'], 2.17776128)

    def test_host_victims_and_evictions(self):
        # Reuse distances of 1919 and 5119 straddle the two plans' GPU and
        # combined capacities respectively. A single-pass generator suffices.
        for n, expected in ((6, [(0, 320), (320, 0)]), (16, [(0, 0), (0, 320)])):
            trace = (token(i % n) for i in range(n + 1))
            for p, hits in zip(plan.report(trace)['plans'], expected, strict=True):
                t = p['trace']
                self.assertEqual((t['gpu_hits'], t['host_hits']), hits)
                self.assertEqual(t['file_bytes'], (t['requests'] - sum(hits)) * plan.SLOT)
                self.assertEqual(t['gpu_fill_bytes'], (t['requests'] - hits[0]) * plan.SLOT)

    def test_lru_promotes_hits_in_order(self):
        # Reverse the second layer-local dispatch order. Just the oldest ID
        # of each layer misses the smaller cache, at reuse distance 319.
        p = {'gpu_slots': 319, 'exclusive_host_slots': 2}
        plan.replay([token(0), [row[::-1] for row in token(0)]], [p])
        self.assertEqual(p['trace']['gpu_hits'], 280)
        self.assertEqual(p['trace']['host_hits'], 40)
        self.assertEqual(p['trace']['file_reads'], 320)

    def test_trace_rejects_malformed_input(self):
        for bad in ([], [None], [token(0)[:-1]], [token(0) + [[0]]]):
            with self.assertRaises(ValueError):
                plan.report(bad)
        for invalid in (True, 1.0, -1, 256, 7, None, [0]):
            route = token(0)
            route[3][0] = invalid
            with self.assertRaisesRegex(ValueError, 'token 1 layer 3'):
                plan.report([route])

    def test_metadata_mismatch(self):
        with tempfile.TemporaryDirectory() as root:
            directory = Path(root)
            (directory / 'pack.json').write_text(json.dumps({'version': 2}))
            with self.assertRaisesRegex(ValueError, 'pack.json'):
                plan.report(metadata_dir=directory)
