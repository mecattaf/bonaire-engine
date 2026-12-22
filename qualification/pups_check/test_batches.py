# SPDX-License-Identifier: GPL-3.0-only
"""Offline checks with archived prompt routes and synthetic boundaries."""
import json
from pathlib import Path
import tempfile
import unittest

if __package__:
    from . import batches
else:
    import batches


class Batches(unittest.TestCase):
    def test_batch_boundary_and_empty(self):
        measure = batches.summarize([(n, 0, 0) for n in (0, 1, 2, 3, 4, 5, 6, 7, 8)])
        self.assertEqual(measure['batch_histogram'], {'1': 2, '2': 2, '3': 2, '4': 6})
        self.assertEqual(measure['batches'], 12)
        self.assertEqual(measure['ideal_split_rounds'], 9.5)
        self.assertEqual(measure['layers_with_misses'], 8)
        self.assertIsNone(batches.summarize([])['occupied_lane_fraction'])

    def test_order_and_validation(self):
        lines = [f'0 {i} 0 1 2 3 4 5 6 7' for i in reversed(range(40))]
        self.assertEqual(batches.ordered('\n'.join(lines), 1)[0][:2], (0, 0))
        for bad in (lines[0], lines[-1][:-1]+'256', lines[-1][:-1]+'6', ''):
            with self.assertRaises(ValueError):
                batches.ordered('\n'.join(lines[:-1]+[bad]), 1)
        with tempfile.TemporaryDirectory(dir='/tmp') as tmp:
            (Path(tmp)/'coding.routes').write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError, 'unexpected native trace'):
                batches.report(Path(tmp))

    def test_archived_coding_prompt(self):
        root = batches.EVIDENCE
        prompt = (root/'2026-12-21/loyal/coding.jsonl').read_text().splitlines()
        rows = [(i, layer, *ids) for i, line in enumerate(prompt)
                for layer, ids in enumerate(json.loads(line))]
        self.assertEqual(len(rows), 54*40)
        actual = batches.replay(rows, 54)
        record = json.loads((root/'2026-12-22/loyal/batches.json').read_text())
        self.assertEqual(actual['first']['total'], record['coding']['first']['prompt'])
        self.assertEqual(actual['repeat']['total']['experts'], 0)
        self.assertEqual(actual['first']['total']['experts'],
                         len({(row[1], e) for row in rows for e in row[2:]}))


if __name__ == '__main__':
    unittest.main()
