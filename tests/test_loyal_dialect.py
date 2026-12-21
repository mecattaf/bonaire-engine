# SPDX-License-Identifier: GPL-3.0-only
"""Replay archived token IDs and count exact IDs without reading model files."""
from hashlib import sha256
from io import BytesIO
import json
import unittest

import numpy as np

from references import loyal_dialect as dialect

RECEIPT = json.loads((dialect.EV/'dialect/study.json').read_text())
PARAMS = [np.asarray(RECEIPT['metadata'][name],dtype=np.int64)
          for name in ('multipliers','head_sizes','offsets')]


class DialectTest(unittest.TestCase):
    def test_examples_are_actual_address_comparisons(self):
        for name, row in RECEIPT['examples'].items():
            with self.subTest(name=name):
                a, b = [dialect.ngram_ids(ids,*PARAMS)[-1] for ids in row['token_ids']]
                self.assertEqual(row['final_rows'], [a.tolist(),b.tolist()])
                self.assertEqual(row['pair_matches'], np.count_nonzero(a[:8]==b[:8]))
                self.assertEqual(row['triple_matches'], np.count_nonzero(a[8:]==b[8:]))
        self.assertEqual(RECEIPT['examples']['eos']['pair_matches'], 8)
        self.assertEqual(RECEIPT['examples']['turn end']['pair_matches'], 0)
        self.assertEqual(RECEIPT['examples']['earlier topic']['cosine_before_gate'], 1.0)

    def test_scale_and_trit_counts_exclude_last_pad_digit(self):
        table = RECEIPT['table']
        self.assertEqual(sum(table['trits']), dialect.ROWS*dialect.WIDTH*dialect.SHARDS)
        self.assertEqual(5*table['code_bytes']-sum(table['trits']), dialect.SHARDS)
        self.assertEqual(table['scales_bytes'], 2*dialect.ROWS*dialect.SHARDS)
        self.assertEqual(int(PARAMS[1].sum())+RECEIPT['metadata']['padding'], dialect.ROWS*dialect.SHARDS)
        self.assertEqual(table['scales_negative']+table['scales_zero'], 0)

    def test_exact_row_cache_replays_four_native_counts(self):
        native = json.loads((dialect.EV/'native/final.json').read_text())
        for role in dialect.ROLES:
            data = json.loads((dialect.EV/f'roles/{role}.json').read_text())
            prompt = data['prefix_ids']+data['suffix_ids']
            result = dialect.sequence(prompt+data['generated_ids'],PARAMS,len(prompt))
            self.assertEqual(result,RECEIPT['roles'][role])
            self.assertEqual(result['full_page_bytes'],native['roles'][role]['engram_bytes'])

    def test_shard_restart_and_nonzero_row_phase(self):
        self.assertEqual(dialect.page_id(dialect.ROWS-1), dialect.PAGES-1)
        self.assertEqual(dialect.page_id(dialect.ROWS),dialect.PAGES)
        page = bytearray(dialect.PAGE)
        # Row 1 begins at digit 3 within byte 25. Set just that digit to +1.
        page[25] = 2*27
        page[-294:-292] = np.asarray([.25],dtype='<f2').tobytes()
        expected = [-.25]*128
        expected[0] = .25
        vector = dialect.vector(BytesIO(page),sha256(page).digest(),[1])
        self.assertEqual(vector.tolist(),expected)
        with self.assertRaises(ValueError):
            dialect.vector(BytesIO(page),bytes(32),[1])

    def test_same_context_aliases_are_per_head(self):
        sweep = RECEIPT['vocabulary_sweep']
        self.assertEqual(len(sweep['heads']),16)
        for head in sweep['heads']:
            self.assertEqual(head['used']+head['aliases'],sweep['registered_ids'])
            self.assertGreater(head['aliases'],0)
            self.assertGreaterEqual(head['colliding_pairs'],head['aliases'])
        for corpus in RECEIPT['matched_lengths'].values():
            self.assertGreater(sum(corpus['aliases_by_head']),0)
            self.assertEqual(corpus['full_signature_aliases'],0)
