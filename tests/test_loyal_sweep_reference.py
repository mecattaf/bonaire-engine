# SPDX-License-Identifier: GPL-3.0-only
"""Cold Engram prompt requests from archived token IDs. No C binary or model files."""
from hashlib import sha256
import json
import os
from pathlib import Path
import unittest

import numpy as np

from references.loyal_dialect import EV, REVISION, page_id, page_requests
from references.loyal_trace import EOS, ngram_ids

DIALECT = '5d8eab97a67824d9354b1fb6bbd0897c760273d325c1121c1658786e0de88ac3'
CAPACITY = 'd6e17ea6b56745e9c15ef793ee7812718fb95af27a447f80d29153b2e85134f8'
# row_capacity.sources order. Prompt IDs, input file stem, adjacent joins,
# adjacent joins still inside an eight-page read_many group.
CASES = (
    (443,443,20,16),
    (2048,2048,94,87),
    (4096,4096,152,129),
    (16320,16320,343,304),
    (3306,1,1004,874),
    (8810,3,5321,4679),
    (15916,5,14062,12278),
)


class SweepReferenceTests(unittest.TestCase):
    @unittest.skipUnless(os.environ.get('PUPS_GROWTH_STRIPE'),
                         'needs private stripe/*.u32 and sibling code-tests/*.u32')
    def test_prompt_pages_from_ids(self):
        stripe = Path(os.environ['PUPS_GROWTH_STRIPE'])
        raw = (EV/'dialect/study.json').read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),DIALECT)
        model = json.loads(raw)
        self.assertEqual((model['revision'],model['eos_id']),(REVISION,EOS))
        params = [np.asarray(model['metadata'][k],dtype=np.int64)
                  for k in ('multipliers','head_sizes','offsets')]

        sweep = json.loads((EV/'morning/sweep.json').read_bytes())
        ref = (EV/'layer/row-capacity.jsonl').read_bytes()
        self.assertEqual(sha256(ref).hexdigest(),CAPACITY)
        self.assertEqual(sweep['reference_sha256'],CAPACITY)
        self.assertIs(sweep['console_qualified'],False)
        _,*original = map(json.loads,ref.splitlines())
        for case,prior,trace in zip(CASES,original,sweep['traces'],strict=True):
            n,stem,joins,within = case
            kind,folder = ('log',stripe) if stem == n else ('code',stripe.parent/'code-tests')
            with self.subTest(kind=kind,prompt=n):
                for receipt in (prior,trace):
                    self.assertEqual((receipt['kind'],receipt['prompt']),(kind,n))
                prompt = (folder/f'{stem}.u32').read_bytes()
                self.assertEqual(len(prompt),4*n)
                self.assertEqual(sha256(prompt).hexdigest(),prior['input_sha256'])
                self.assertEqual(trace['input_sha256'],prior['input_sha256'])

                # No generated IDs, feedback cache state or page reads. A single
                # cold gather can request each addressed shard page only once.
                rows = ngram_ids(np.frombuffer(prompt,dtype='<u4').tolist(),*params)
                self.assertEqual(rows.shape,(n,16))
                pages = sorted({page_id(row) for row in rows.flat})
                full, = (r for r in trace['results'] if r['width']==n)
                self.assertEqual(len(pages),full['prompt_pages'])
                adjacent = [i for i in range(1,len(pages)) if pages[i]==pages[i-1]+1]
                self.assertEqual(len(adjacent),joins)
                self.assertEqual(sum(i%8 != 0 for i in adjacent),within)
                if n==15916:
                    self.assertEqual(sum(i%4 != 0 for i in adjacent),10556)

                # Reuse the independent Python row-cache model for the 64-ID control.
                baseline, = (r for r in trace['results'] if r['width']==64)
                batches = page_requests(rows,n)
                self.assertEqual(sum(map(len,batches)),baseline['prompt_pages'])
                self.assertEqual(sorted(set().union(*batches)),pages)
