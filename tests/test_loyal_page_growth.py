# SPDX-License-Identifier: GPL-3.0-only
"""Cold, changing-capacity file cache behind the recorded expert cache schedules."""
from hashlib import sha256
import json
import os
from pathlib import Path
import unittest

import numpy as np

from engines.loyal.residency import page_growth as p
from engines.loyal.residency import growth as g


def evidence():
    return json.loads((g.ARCHIVE/'residency/page-growth.json').read_bytes())


def block(key):
    return range(key*850688//4096, ((key+1)*850688-1)//4096+1)


class PageGrowthTests(unittest.TestCase):
    def test_rounding_and_fractions(self):
        self.assertEqual(p.charged(2)*2,p.charged(4)+4096)
        for n,start,before,after in [(443,2566,65,28225),(4096,2411,1,60417),(16320,1940,30,158238)]:
            for share in p.SHARES:
                self.assertEqual(p.capacity(g.reserve(n),start,0,share),before*share//100)
                self.assertEqual(p.capacity(g.BASE,start,0,share),after*share//100)
                self.assertEqual(p.capacity(g.BASE,start,2701-start,share),187*share//100)
        for args in [(g.BASE,1940,762,100),(g.BASE-1,1940,1,0),(g.BASE,-1,1,0),
                     (g.BASE,1940,-1,0),(g.BASE,1940,0,True),(g.BASE,1940,0,101)]:
            with self.assertRaises(ValueError):
                p.capacity(*args)

    def test_prefill_suffix_only(self):
        for k in (-1,True,10240):
            with self.assertRaises(ValueError):
                p.span(k)
        with self.assertRaises(ValueError):
            p.FileLRU(0,209)
        cold = p.FileLRU(0,2)
        cold.resize(500)
        cold.visit(0)
        self.assertEqual((cold.missing,cold.touched,cold.edge,cold.cached),(206,208,1,0))
        cold.visit(0)
        self.assertEqual((cold.missing,cold.cached),(206,1))
        cold.visit(1)
        self.assertEqual((cold.missing,cold.requests),(414,2))
        cold.resize(0)
        cold.visit(1)
        self.assertEqual((cold.missing,cold.cached),(623,1))

    def test_against_literal_stack_with_resizes(self):
        # A plain list oracle retains a changing number of distinct page IDs.
        keys = [0,1,0,2,2,0,1,15,16,15,0,10239]
        sizes = [209,416,420,209,208,2,1,208,420,416,0,210]
        stack = list(block(0))[-5:]
        run = p.FileLRU(0,5)
        misses = spans = warm = 0
        for key,cap in zip(keys,sizes,strict=True):
            run.resize(cap)
            run.visit(key)
            stack = stack[-cap:] if cap else []
            loaded = []
            for page in block(key):
                if page in stack:
                    stack.remove(page)
                else:
                    loaded.append(page)
                if cap:
                    stack.append(page)
                    stack = stack[-cap:]
            spans += sum(j == 0 or page != loaded[j-1]+1 for j,page in enumerate(loaded))
            misses += len(loaded)
            warm += not loaded
            self.assertEqual(list(run.pages),stack)
            self.assertEqual((run.missing,run.requests,run.cached),(misses,spans,warm))
        self.assertEqual(p.distinct(keys),len({page for key in keys for page in block(key)}))

    def test_slab_first_touch_and_empty_groups(self):
        # With one old slot free, the new slab is still untouched after the first miss.
        trace = dict(resident=1939,prefill_slots=1940,reserve=g.reserve(16320))
        batches = [[[],[0]],[[1,2],[]]]
        early = p.simulate(7,trace,batches[:1],1942,100,lazy=True)
        self.assertEqual(early['final_capacity'],early['first_capacity'])
        late = p.simulate(7,trace,batches,1942,100,lazy=True)
        full = p.simulate(7,trace,batches,1942,100)
        self.assertEqual(late['final_capacity'],full['first_capacity'])
        self.assertEqual(late['first_capacity']-late['final_capacity'],416)
        self.assertEqual(late['feedback_hits'],2)
        with self.assertRaises(ValueError):
            p.simulate(7,trace,[[list(range(9))]],1942,100)

    def test_order_and_digest(self):
        ids = np.tile(np.arange(7,-1,-1,dtype=np.uint8),(513,40,1))
        ids[-1] += 3
        self.assertEqual(p.prompt_order(ids)[:12],list(range(11))+[256])
        initial,head = g.prefill(ids,512,8)
        self.assertEqual(sha256(g.pack(p.prompt_order(ids))).hexdigest(),head['prefill_misses_sha256'])
        arm = g.feedback(initial,ids[-2:],512)
        groups = p.feedback_order(initial,ids[-2:],arm)
        self.assertEqual([sum(map(len,row)) for row in groups],arm['by_step'])
        for bad in (dict(arm,decode_misses_sha256='0'*64),dict(arm,by_step=[0])):
            with self.assertRaises(ValueError):
                p.feedback_order(initial,ids[-2:],bad)

    def test_published_schedules(self):
        raw = (g.ARCHIVE/'residency/growth.json').read_bytes()
        doc = evidence()
        self.assertEqual(sha256(raw).hexdigest(),doc['growth_sha256'])
        self.assertFalse(doc['console_qualified'])
        expected = [(556728,546531,526528),(546663,513179,502362),(667190,541128,532184)]
        for row,src,counts in zip(doc['traces'],json.loads(raw)['traces'],expected,strict=True):
            self.assertEqual(row['prefill_misses_sha256'],src['prefill_misses_sha256'])
            self.assertLess(row['unbounded']['pages']*4096,row['prefill'][-1]['missed_bytes']+counts[-1]*4096)
            for name,count in zip(p.ARMS,counts,strict=True):
                arm = row['arms'][name]
                self.assertEqual(arm['decode_misses_sha256'],src['results'][name]['decode_misses_sha256'])
                self.assertEqual(arm['reserved'][-1]['spans_4k'],count)
                for mode in ('reserved','first_touch'):
                    for data,pre in zip(arm[mode],row['prefill'],strict=True):
                        self.assertEqual(data['carried_pages'],pre['cache_pages'])
                        self.assertEqual(data['feedback_hits'],data['shared_edge_hits'])
                        self.assertEqual(data['feedback_pages']-data['feedback_hits'],data['spans_4k'])
                        self.assertEqual(data['spans_1m'],arm['decode_fills'])
                        self.assertEqual(data['cached_records'],0)
                        self.assertEqual(data['total_missed_bytes'],pre['missed_bytes']+data['spans_4k']*4096)
                        self.assertLessEqual(data['final_capacity']*4096+arm['app_slots_bytes']+g.BASE,g.AVAILABLE)

    @unittest.skipUnless(os.environ.get('PUPS_GROWTH_STRIPE'),'needs archived private rank traces')
    def test_full_trace_replay(self):
        self.assertEqual(p.study(Path(os.environ['PUPS_GROWTH_STRIPE'])),evidence())
