# SPDX-License-Identifier: GPL-3.0-only
"""Logical cache transitions only. No inference or hardware."""
from hashlib import sha256
import json
import os
from pathlib import Path
import unittest

import numpy as np

from engines.loyal.residency import growth as g


def ids(n):
    return np.tile(np.arange(g.TOP_K,dtype=np.uint8), (n,g.LAYERS,1))


def evidence():
    return json.loads((g.ARCHIVE/'residency/growth.json').read_bytes())


class GrowthTests(unittest.TestCase):
    def test_capacity_edges(self):
        for n,start in ((443,2566),(4096,2411),(16320,1940)):
            self.assertEqual(g.limits(n),(start,2701))
            threshold = g.reserve(n) + 512*g.SLOT
            self.assertEqual(g.limits(n,threshold)[0],512)
            with self.assertRaises(ValueError):
                g.limits(n,threshold-1)
            self.assertEqual(g.limits(n,threshold+4096*g.SLOT),(4096,4096))
        for bad in (0,-1,True,16384):
            with self.assertRaises(ValueError):
                g.limits(bad)

    def test_grouping_preserves_queue_and_fills(self):
        rows = ids(515)
        # Shift the active IDs at each chunk, including a partial final group.
        for i in range(0,len(rows),64):
            rows[i:i+64] += i//64
        small,a = g.prefill(rows,512,1)
        full,b = g.prefill(rows,512,8)
        self.assertEqual(small,full)
        self.assertEqual(a['prefill_fills'],b['prefill_fills'])
        self.assertEqual(b['prefill_fills'],16*40)
        self.assertEqual(a['unique_total'],9*8*40)
        self.assertEqual(b['unique_total'],(15+8)*40)
        self.assertEqual(len(full),512-g.EXPERTS)
        self.assertEqual(len(set(full)),len(full))

    def test_all_hits_before_eviction(self):
        # The lowest ID misses. The next is the oldest entry and must still hit.
        order = [layer*256+e for layer in range(40) for e in range(8)][1:]
        filler = list(range(8,8+512-len(order)))
        # If filler comes last, each admission evicts the first key of the next layer.
        self.assertEqual(g.feedback(order+filler,ids(2),512)['by_step'],[40,0])
        order[1:1] = filler
        for cap in (512,520):
            row = g.feedback(order,ids(2),cap)
            self.assertEqual(row['by_step'],[1,0])
            self.assertEqual(row['final_resident'],min(cap,513))
        self.assertEqual(g.feedback(order,ids(0),520)['decode_fills'],0)
        with self.assertRaises(ValueError):
            g.feedback(order+[1],ids(1),520)

    def test_frozen_fills_and_costs(self):
        doc = evidence()
        self.assertFalse(doc['console_qualified'])
        self.assertEqual([r['prompt'] for r in doc['traces']],list(g.LENGTHS))
        expected = [(7689,2669,2524),(9041,2621,2408),(9343,3200,2551)]
        for row,(cold,base,grown) in zip(doc['traces'],expected,strict=True):
            n = row['prompt']
            start,target = g.limits(n)
            self.assertEqual(row['prefill_slots'],start)
            self.assertEqual(row['resident'],start-256)
            self.assertEqual(row['prefill_fills'],cold)
            self.assertEqual(row['unique_total']-row['hits_total'],cold)
            arms = row['results']
            self.assertEqual(arms['fixed']['decode_fills'],base)
            self.assertEqual(arms['full']['decode_fills'],grown)
            self.assertEqual(arms['full']['decode_slots'],target)
            self.assertEqual(arms['full']['unused_budget'],770304)
            self.assertEqual(arms['chunk_reuse']['decode_slots'],g.capacity(n,start))
            for arm in arms.values():
                self.assertEqual(len(arm['by_step']),50)
                self.assertEqual(sum(arm['by_step']),arm['decode_fills'])
                self.assertEqual((cold+arm['decode_fills'])*g.SLOT,arm['expert_bytes'])
                self.assertEqual(arm['extra_payload'],(arm['decode_slots']-start)*g.SLOT)
                self.assertEqual(arm['unused_budget']+g.BASE+arm['decode_slots']*g.SLOT,g.AVAILABLE)
            if n in (443,4096):
                ref = json.loads((g.ARCHIVE/f'morning/fixed-group-{n}.json').read_bytes())
                self.assertEqual((ref['input_sha256'],ref['slots'],ref['prefill_fills'],
                                  ref['decode_fills'],ref['expert_bytes']),
                                 (row['input_sha256'],start,cold,base,arms['fixed']['expert_bytes']))

    @unittest.skipUnless(os.environ.get('PUPS_GROWTH_STRIPE'),'needs archived private rank traces')
    def test_raw_trace_and_historical_feedback(self):
        folder = Path(os.environ['PUPS_GROWTH_STRIPE'])
        self.assertEqual(g.study(folder),evidence())
        legacy = json.loads((g.ARCHIVE/'layer/recycled.json').read_bytes())
        for old in legacy['results']:
            n,slots = old['prompt'],old['slots']
            if n not in g.LENGTHS:
                continue
            trace,ref,_ = g.read_trace(folder,old)
            order,_ = g.prefill(trace[:n],slots,1)
            for name,limit,digest in ((f'layer-{n}',slots,ref['trial_sha256']),
                                      (f'recycle-{n}-{slots}',old['decode_slots'],old['trial_sha256'])):
                stream = (folder/(name+'.jsonl')).read_bytes()
                self.assertEqual(sha256(stream).hexdigest(),digest)
                rows = [r['expert_bytes_total'] for r in map(json.loads,stream.splitlines())
                        if 'expert_bytes_total' in r]
                self.assertEqual(len(rows),51)
                predicted = g.feedback(order,trace[n:],limit)
                self.assertEqual([b-a for a,b in zip(rows,rows[1:])],
                                 [x*g.SLOT for x in predicted['by_step']])
