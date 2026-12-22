# SPDX-License-Identifier: GPL-3.0-only
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np

from engines.loyal.pups import group_counts as gc


class ProjectionReplay(unittest.TestCase):
    def test_hot_experts_split_at_64_even_after_grouping(self):
        ids = np.broadcast_to(np.arange(8, dtype=np.uint8), (129, 40, 8)).copy()
        ids[64:128] += 4
        one = gc.project_counts(ids, 1)
        full = gc.project_counts(ids, 3)
        self.assertEqual(full['uses_histogram'], {'64': 160, '65': 160, '129': 160})
        self.assertEqual(full['batch_size_histogram'], {'1': 320, '64': 640})
        self.assertEqual(one['decode_passes'], 24 * 40)
        self.assertEqual(full['decode_passes'], one['decode_passes'])
        self.assertEqual(full['distinct_in_groups'], 12 * 40)

    def test_no_cross_layer_or_group_sharing(self):
        ids = np.broadcast_to(np.arange(8, dtype=np.uint8), (129, 40, 8)).copy()
        ids[1::2] += 8
        self.assertEqual(gc.project_counts(ids, 1)['decode_passes'], 40 * 40)
        two = gc.project_counts(ids, 2)
        self.assertEqual(two['distinct_in_groups'], 24 * 40)
        self.assertEqual(two['batch_size_histogram'], {'1': 320, '64': 640})
        self.assertEqual(two['projection_rows'], 24 * 40 * 3072)

    def test_memory_is_incremental_and_capped_by_length(self):
        self.assertEqual(gc.memory(65, 1)['additional_payload_bytes'], 0)
        self.assertEqual(gc.memory(65, 8)['additional_payload_bytes'], 82032)
        self.assertEqual(gc.memory(512, 8)['routed_out_bytes'], 32 * gc.MIB)
        full = gc.memory(16384, 256)
        self.assertEqual(full['full_layer_reserve_bytes'], 516 * gc.MIB)
        self.assertLess(full['hypothetical_slots'], 512)

    def test_receipt_identity_and_feedback_exclusion(self):
        # 65 input positions, two later greedy positions with new experts.
        rows = np.broadcast_to(np.arange(256, dtype=np.uint8), (67, 40, 256)).copy()
        rows[1:65:2] = np.roll(rows[1:65:2], -8, axis=-1)
        rows[65:] = np.roll(rows[65:], -16, axis=-1)
        raw = rows[:65].transpose(1, 0, 2).tobytes() + rows[65:].tobytes()
        common = dict(positions=65, feedback=2, chunk_distinct=960, cold_floor=640,
                      ranks_sha256=hashlib.sha256(rows).hexdigest(), scores_sha256='0' * 64)
        layer = dict(common, name='layer', chunks=2, group_distinct=640, prefill_fills=640,
                     raw_ranks_sha256=hashlib.sha256(raw).hexdigest())
        cold = dict(common, name='cold', chunks=1, group_distinct=960)
        report = dict(layer=gc.LAYER, stock=gc.BINARY, console_qualified=False,
                      input_sha256='1' * 64, traced_rank_rows=67 * 40, results=[cold, layer])
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            receipt = directory / 'check-65.json'
            path = directory / 'layer-65.ranks'
            receipt.write_text(json.dumps(report))
            path.write_bytes(raw)
            result = gc.replay(directory, 65)
            self.assertEqual(result['routed_uses'], 65 * 40 * 8)
            self.assertEqual(set(result['groups']), {'1', '2', '4', '8', 'full'})
            full = result['groups']['full']
            self.assertEqual(full['saved_passes'], 320)
            self.assertEqual(full['batch_size_histogram'], {'32': 320, '33': 320})
            for bad in (raw[:-1], raw[:-2] + raw[-2:][::-1]):
                path.write_bytes(bad)
                with self.assertRaises(ValueError):
                    gc.replay(directory, 65)
            path.write_bytes(raw)
            cold['ranks_sha256'] = layer['ranks_sha256'] = '0' * 64
            receipt.write_text(json.dumps(report))
            with self.assertRaises(ValueError):
                gc.replay(directory, 65)
