# SPDX-License-Identifier: GPL-3.0-only
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest

from references.loyal_bonaire_review import native, review as lab


class TraceTest(unittest.TestCase):
    def test_bad_trace_ids(self):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / 'bad.jsonl'
            for bad in (-1, 0, 256, True, 1.5):
                path.write_text(json.dumps([[*range(7), bad]] * 40))
                with self.assertRaises(ValueError):
                    lab.rows(path)

    def test_receipt_pins_and_counts(self):
        receipt = json.loads((lab.RECEIPTS / 'replay.json').read_text())
        self.assertEqual(receipt['source_and_input_sha256'], lab.provenance())
        self.assertFalse(receipt['console_qualified'])
        sweep = receipt['age_tile_four_roles_sweep']
        self.assertEqual([x['width'] for x in sweep], list(range(1, 33)))
        for width in lab.WIDTHS:
            entry = receipt['trials'][f'age-tile/{width}']
            total = lab.summarize(entry['jobs'])
            self.assertEqual(total, entry['four_roles'])
            record = sweep[width - 1]
            for k in lab.COUNTERS:
                self.assertEqual(record[k], total['prompt'][k] + total['decode'][k])
            self.assertEqual(total['prompt']['positions'], 596)
            self.assertEqual(total['decode']['positions'], 192)
            self.assertEqual(total['decode']['stream_floor'], 192 * 41)
        self.assertEqual([sweep[7][k] for k in lab.COUNTERS], [27314, 17417, 71830])
        self.assertEqual(sweep[7]['prompt_stream_floor'], 15067)
        self.assertEqual(sweep[6]['prompt_stream_floor'], 13890)

    def test_paired_projection_equivalence(self):
        old = json.loads((lab.DATA / 'bonaire_review/replay.json').read_text())
        paired = json.loads((lab.RECEIPTS / 'replay.json').read_text())
        self.assertEqual(paired['trials'].keys(), old['trials'].keys())
        for name, trial in paired['trials'].items():
            before = old['trials'][name]['jobs']
            self.assertEqual(trial['jobs'].keys(), before.keys())
            for job, result in trial['jobs'].items():
                for phase in ('prompt', 'decode'):
                    expected = before[job][phase].copy()
                    actual = result[phase].copy()
                    expected['calls'] -= 71 * expected['positions']
                    self.assertLessEqual(actual.pop('stream_floor'), expected.pop('stream_floor'))
                    self.assertEqual(actual, expected, (name, job, phase))


@unittest.skipUnless(shutil.which(os.environ.get('BONAIRE_LOYAL_CLANG',
                                                os.environ.get('CC', 'cc'))),
                     'requires a C11 compiler')
class GraphTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.exe = Path(temp.name) / 'schedule'
        lab.build(cls.exe)

    def test_zero_through_last_and_sparse_seam(self):
        for start, n, route, select, floor in [(0, 1, 40, 0, 41), (2048, 8, 80, 10, 212),
                                          (16352, 32, 40, 10, 725)]:
            x = lab.run(self.exe, lab.control_rows(n), n, width=32, first=start,
                        mode='age-tile')
            self.assertEqual(x['gpu_slots'], 1954)
            self.assertLessEqual(x['gtt_bytes'], 3512209408)
            p = x['prompt']
            self.assertEqual((p['route'], p['select'], p['stream_floor']), (route, select, floor))
            self.assertEqual(p['file'], n * 40 * 8)
            self.assertEqual(p['avoided'], 0)

    def test_hazards(self):
        self.assertEqual(len(lab.controls(self.exe)), 8)
        data = lab.control_rows(2)
        for kwargs, reason in [({'first': 16383}, 'window bounds'), ({'width': 33}, 'window bounds')]:
            lab.run(self.exe, data, 2, reject=reason, **kwargs)
        lab.run(self.exe, data[:-1], 2, reject='short routes')
        lab.run(self.exe, data + b'!', 2, reject='trailing routes')
        lab.run(self.exe, bytes(640), 2, width=2, mode='age-tile', reject='tile route')

    def test_native_builds_and_trace_match(self):
        actual = native.verify()
        self.assertEqual(actual, json.loads((lab.RECEIPTS / 'native.json').read_text()))
        self.assertEqual(sum(map(len, actual['matched'].values())), 42)
        self.assertEqual(actual['checked_slots'], 2253440)
        self.assertTrue(actual['host_identity_test'])
        self.assertEqual(actual['cpu_executor'], [
            'positions 0 and 1, 60 KV references, 1280 expert references',
            'positions 2050 and 2051, 81980 KV references, 1280 expert references',
            'positions 16382 and 16383, 81980 KV references, 1280 expert references',
            'CPU executor, KV and ticket checks passed',
        ])

    def test_cold_match_and_batched_followup(self):
        prior = json.loads((lab.DATA / 'fork-audit/readback.json').read_text())['3400']
        name, data, p, g = next(lab.fixtures())
        for mode in ('lru', 'age-tile'):
            baseline = lab.run(self.exe, data, p, g, mode=mode)
            lab.compare_prior(baseline, prior, name, mode)
            grouped = lab.run(self.exe, data, p, g, width=8, mode=mode)
            for phase in ('prompt', 'decode'):
                for key in ('logits', 'calls', 'checked_slots', 'index_appends', 'state_updates'):
                    self.assertEqual(baseline[phase][key], grouped[phase][key])
            self.assertEqual(grouped['decode']['tiles'], 48)
            self.assertEqual(grouped['decode']['avoided'], 0)
            if mode == 'age-tile':
                self.assertGreater(grouped['prompt']['avoided'], 0)
                self.assertEqual(grouped['prompt']['single_callbacks'], 0)
            else:
                self.assertGreater(grouped['prompt']['single_callbacks'], 0)


if __name__ == '__main__':
    unittest.main()
