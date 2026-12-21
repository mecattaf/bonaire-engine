# SPDX-License-Identifier: GPL-3.0-only
"""Retrospective checks only. The model and governor are never invoked."""
import json
from pathlib import Path
import unittest
from xml.etree import ElementTree

from references import loyal_thermal as thermal

OUT = Path(__file__).resolve().parents[1]/'qualification/evidence/2026-12-21/loyal/thermal'


def sequence(*observations):
    return [thermal.Sample(i+2, (i+1)*thermal.NS, int(c), c, 0, 0)
            for i, c in enumerate(observations)]


class ThermalTest(unittest.TestCase):
    def test_receipt_is_reproducible(self):
        rows = thermal.archive_rows()
        result = thermal.archive_summary(rows)
        self.assertEqual(result, json.loads((OUT/'summary.json').read_text()))
        self.assertEqual(result['samples'], 1514)
        self.assertEqual(result['gaps_at'], [])
        self.assertEqual([x['level'] for x in result['levels']], [0, 1, 3])
        self.assertEqual([x['first']['line'] for x in result['at_or_above_82']], [391,705,1015])
        self.assertAlmostEqual(result['first_level_one_to_82_s'], 52.149363869)
        self.assertAlmostEqual(result['final_82_to_85_s'], 16.621201374)
        self.assertEqual(result['after_85']['minimum_hot_c'], 77.25)
        self.assertIsNone(result['after_85']['first_below_s']['72'])
        self.assertEqual(result['after_85']['sampled_span_s'], 503.70102841)

    def test_residency_matches_control_durations_within_two_samples(self):
        result = thermal.archive_summary(thermal.archive_rows())
        windows = result['vram_windows']
        self.assertEqual([w['committed_prompt_positions'] for w in windows], [60,58,458])
        self.assertEqual([w['output_tokens'] for w in windows], [8,256,0])
        self.assertEqual([w['status'] for w in windows], [0,0,40])
        for w in windows:
            total = w['load_s']+w['prefill_s']+w['decode_s']
            self.assertLess(abs(total-w['sampled_span_s']), 2*result['maximum_interval_s'])

    def test_every_archive_alert_is_already_level_one(self):
        rows = thermal.archive_rows()
        result = thermal.backtest(rows)
        self.assertEqual(result['eligible_samples'], 1477)
        rules = result['rules']
        self.assertEqual(rules['projected'], dict(hits=[390,704,1014], false_alerts=[510], misses=[]))
        for alert in [390,704,1014,510]:
            self.assertEqual(rows[alert-2].level, 1)
        self.assertEqual(len(rules['at_81']['false_alerts']), 35)
        self.assertEqual(rules['twice']['misses'], [391,705,1015])
        self.assertEqual(rules['projected_level_zero']['hits'], [])

    def test_candidate_cannot_see_next_sample(self):
        history = sequence(79, 80, 81)
        self.assertTrue(thermal.forecast(history[1], history[2]))
        missed = thermal.backtest(sequence(79, 80, 81, 81.75))['rules']['projected']
        hit = thermal.backtest(sequence(79, 80, 81, 82))['rules']['projected_level_zero']
        self.assertEqual(missed['false_alerts'], [4])
        self.assertEqual(hit['hits'], [4])
        self.assertFalse(thermal.forecast(*sequence(80.5, 81.25)))
        self.assertFalse(thermal.forecast(*sequence(81, 82)))

    def test_warm_warning_tracks_a_continuous_level_zero_run(self):
        events = thermal.warm_alerts(thermal.archive_rows())
        self.assertEqual(len(events), 1)
        event = events[0]
        self.assertEqual(event['start']['line'], 283)
        self.assertEqual(event['warning']['line'], 327)
        self.assertEqual(event['warning']['level'], 0)
        self.assertEqual(event['next_boundary']['level'], 1)
        self.assertAlmostEqual(event['lead_s'], 14.586440582)
        warm = sequence(*([77]*46))
        self.assertIsNone(thermal.warm_alerts(warm)[0]['lead_s'])
        self.assertEqual(thermal.warm_alerts(warm[:20]+warm[21:]), [])
        cool = sequence(*([77]*44+[76.875]+[77]*5))
        self.assertEqual(thermal.warm_alerts(cool), [])

    def test_no_interpolation_through_pauses(self):
        rows = sequence(79,80,81,82,82,82)
        rows.pop(4)
        self.assertIsNone(thermal.forecast(rows[-2], rows[-1]))
        result = thermal.analyze(rows)
        self.assertEqual(result['gaps_at'], [7])
        self.assertEqual(len(result['at_or_above_82']), 2)
        self.assertIsNone(result['at_or_above_82'][-1]['previous'])
        self.assertEqual(result['forecast']['eligible_samples'], 1)

    def test_reject_invalid_log(self):
        sample = '100,70,72,0,1000000000,50,100,0,80'
        header = ','.join(thermal.COLUMNS)
        tail = [sample.replace('100,70', f'{t},70') for t in (101,102)]
        for bad in ('', '100', sample+',20', sample.replace('72', 'nan'),
                    sample.replace('70', 'inf'), sample.replace('80', '79'),
                    sample.replace('100,70', '101,70'), sample.replace('72,0', '72,5')):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                thermal.read_trace([header, bad, *tail])
        self.assertEqual(len(thermal.read_trace([header,sample,*tail])), 3)

    def test_plot_is_reproducible(self):
        svg = thermal.chart(thermal.archive_rows())
        self.assertEqual((OUT/'trace.svg').read_text(), svg+'\n')
        root = ElementTree.fromstring(svg)
        self.assertEqual(len(root.findall('.//{http://www.w3.org/2000/svg}polyline')), 4)
