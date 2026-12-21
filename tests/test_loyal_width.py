# SPDX-License-Identifier: GPL-3.0-only
"""Layout replay checks using only checked-in receipts and token IDs."""
import json
import statistics
import unittest

from references import loyal_width as width


EVIDENCE = json.loads((width.lx.EV/'width/study.json').read_text())
OFFSETS = EVIDENCE['native_file_and_byte_offsets']


class WidthTest(unittest.TestCase):
    def test_native_tensor_phase_and_row_crossing(self):
        self.assertEqual(len(OFFSETS),128)
        self.assertTrue(all(offset%256 for _,offset in OFFSETS))
        for shard in range(128):
            first = shard*width.lx.ROWS
            native = [width.locate('bf16_native',first+i,OFFSETS) for i in range(16)]
            self.assertEqual(sum(map(len,native)),17)
            for i in range(16):
                self.assertEqual(len(width.locate('bf16_aligned',first+i,OFFSETS)),1)
        self.assertEqual(len(width.span(0,4096-130,130)),1)
        self.assertEqual(len(width.span(0,4096-129,130)),2)

    def test_ternary_split_and_prepared_boundary(self):
        self.assertEqual(width.locate('loyal_prepared',147,OFFSETS),((0,0),))
        self.assertEqual(width.locate('loyal_prepared',148,OFFSETS),((0,1),))
        self.assertEqual(width.locate('loyal_prepared',width.lx.ROWS,OFFSETS),((0,width.lx.PAGES),))
        self.assertEqual(len(width.locate('loyal_raw',0,OFFSETS)),2)
        with self.assertRaises(ValueError):
            width.locate('loyal_raw',width.N,OFFSETS)

    def test_row_cache_budgets_include_tags_and_replacement_index(self):
        for name,layout in EVIDENCE['layouts'].items():
            self.assertLessEqual(layout['fixed_cache_bytes'],width.CACHE)
            self.assertLessEqual(layout['dense_cache_bytes'],width.CACHE)
            self.assertGreaterEqual(layout['dense_rows'],layout['fixed_rows'])
            self.assertEqual(layout['fixed_sets']&(layout['fixed_sets']-1),0)
            if name=='loyal_prepared':
                self.assertEqual(layout['fixed_cache_bytes'],296960)
                self.assertEqual(layout['fixed_rows'],8192)

    def test_every_configuration_matches_archive(self):
        result,sequences = width.replay(OFFSETS)
        self.assertEqual(result,EVIDENCE['layouts'])
        self.assertEqual(len(set(sequences['loyal_prepared'])),EVIDENCE['checked_prepared_pages'])
        for name,request in sequences.items():
            self.assertEqual(len(request),result[name]['fixed_bytes']['requests'])
            timing = EVIDENCE['warm_synthetic_64mib'][name]
            self.assertEqual(len(timing['wall_ns']),len(result))
            self.assertEqual(statistics.median(timing['wall_ns']),timing['median_ns'])

    def test_only_layout_changes_with_equal_row_capacity(self):
        result = EVIDENCE['layouts']
        expected = result['loyal_prepared']['same_rows']['phases']
        for item in result.values():
            for phase in expected:
                self.assertEqual(item['same_rows']['phases'][phase]['miss_rows'],expected[phase]['miss_rows'])
        for name in ('bf16_aligned','q4_group_paged','q8_group_paged'):
            self.assertEqual(result[name]['same_rows']['requests'],11386)
        self.assertEqual(result['loyal_prepared']['fixed_bytes']['bytes'],46637056)
