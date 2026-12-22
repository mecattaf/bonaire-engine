# SPDX-License-Identifier: GPL-3.0-only
"""Pure replay of synthetic public receipts. Never run a model or call a tool."""
from copy import deepcopy
from dataclasses import replace
from itertools import product
import json
import unittest

from references.loyal_swarm import replay as r
from references.loyal_swarm.receipts import Archive, ROOT, SLOT, validate_batch, validate_job


class ReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.archive = Archive()
        cls.report = r.replay(cls.archive)

    def test_receipt(self):
        actual = json.dumps(self.report,indent=2,sort_keys=True,allow_nan=False)+'\n'
        self.assertEqual(actual,(ROOT/'swarm/replay.json').read_text())
        self.assertEqual(len(self.report['inputs']),22)
        self.assertEqual(sum(map(len,self.archive.jobs.values())),138)
        self.assertEqual(sum('ids' in j.run for jobs in self.archive.jobs.values() for j in jobs),114)
        for key in ('"text"', '"ids"', '"prompt_sha256"', '"scores_sha256"'):
            self.assertNotIn(key,actual)

    def test_termination_and_bounds(self):
        j = self.archive.jobs['api-brief'][0]
        for field,value in [('ids',[248046,248046]),('ids',[1]),('seed',0),('completed',False),
                            ('prompt',16321),('expert_bytes',SLOT+1),('scores_sha256','bad')]:
            with self.subTest(field=field),self.assertRaises(ValueError):
                validate_job(replace(j,run={**j.run,field:value}))
        j = self.archive.jobs['dsh-off'][0]
        with self.assertRaises(ValueError):
            validate_job(replace(j,run={**j.run,'terminated':False}))

    def test_changed_branch_fails(self):
        a = self.archive
        for key,value in [('ids',[1,248046]),('positions',50),('scores_sha256','a'*64),
                          ('prompt_bytes',SLOT),('prompt_sha256','0'*64)]:
            b = deepcopy(a.warm['api-brief'])
            b['queries'][1][key] = value
            with self.subTest(key=key),self.assertRaises(ValueError):
                validate_batch(a.jobs['api-brief'],b,64)
        for key,value in [('prefix',0),('slots',2701),('console_qualified',True),
                          ('expert_bytes',2*SLOT),('queries',[])]:
            b = {**a.warm['directory'],key:value}
            with self.subTest(key=key),self.assertRaises(ValueError):
                validate_batch(a.jobs['directory'],b,192)

    def test_all_positions_and_charges(self):
        g = self.report['placements']['schema-off']
        self.assertEqual((g['jobs'],g['correct'],g['correct_declines']),(48,43,9))
        self.assertEqual(g['whole']['evaluated'],3496 + 703 - 48)
        self.assertEqual(g['whole']['output'],g['fresh']['output'])
        self.assertEqual(g['fresh']['prompt']-g['whole']['prompt'],11*(128+192+320+374))
        self.assertEqual(g['split']['prompt']-g['whole']['prompt'],3*(128+192+320+374))
        self.assertEqual(g['split']['prefix_bytes_alone'],
                         4*sum(self.archive.warm[k]['prefix_expert_bytes'] for k in g['queues']))
        self.assertEqual(g['matched']['no_rewind']['calls'],36)
        self.assertEqual(g['matched']['reuse']['expert_bytes'],77470454784)
        self.assertNotIn('inventory-schema',g['matched']['queues'])

    def test_keep_inconclusive_floor(self):
        for name,g in self.report['placements'].items():
            self.assertGreater(g['split']['contiguous_floor'],g['whole']['expert_bytes'])
            self.assertEqual(g['split']['round_robin_floor'] > g['whole']['expert_bytes'],
                             name!='compact-low')

    def test_placement_never_drops_a_queue(self):
        loads = dict(a=30,b=20,c=10,d=5)
        for p,expected in zip(r.placements(loads),(65,35,30,30),strict=True):
            self.assertEqual(len(p['lanes']),p['workers'])
            self.assertEqual(sorted(sum(p['lanes'],[])),sorted(loads))
            self.assertEqual(p['peak_expert_bytes'],expected)
            self.assertEqual(max(sum(loads[k] for k in lane) for lane in p['lanes']),expected)

    def test_canonical_is_blind_to_grade(self):
        same = ('stock_count','A33','B72')
        self.assertEqual(r.canonical('inventory-compact','stock_count A33 B72'),same)
        swapped = r.tools.answer('stock_count',[('bin','B72'),('item','A33')])
        self.assertEqual(r.canonical('transfer-schema',swapped),same)
        self.assertNotEqual(r.canonical('inventory-compact','stock_count B72 A33'),same)
        for s in ('stock_count A33','stock_count A33 B72 OK','recent_scans A33 10'):
            self.assertIsNone(r.canonical('inventory-compact',s))
        self.assertIsNone(r.canonical('transfer-schema',swapped+swapped))
        self.assertIsNone(r.canonical('transfer-schema',swapped.replace('bin','item')))
        self.assertIsNone(r.canonical('api-brief','f(a, eval(b))'))
        self.assertEqual(r.canonical('transfer-schema','NO_CALL'),r.DECLINE)

    def test_early_stop_matches_full_vote(self):
        for n in (3,4):
            for row in product((None,r.DECLINE,('x',),('y',)),repeat=n):
                expected = next((p for p in row if p is not None and row.count(p)>n//2),None)
                result,used = r.vote(row)
                self.assertEqual(result,expected)
                if used < n:
                    self.assertIsNotNone(result)
                    self.assertGreater(row[:used].count(result),n//2)
        self.assertEqual(r.vote([None,None,r.DECLINE,r.DECLINE]),(None,4))

    def test_correlated_error(self):
        votes = self.report['votes']
        blind = votes['migration']['decisions']['route']
        self.assertEqual(blind['status'],'wrong_positive')
        self.assertTrue(blind['preserves_values'])
        self.assertFalse(blind['preserves_bindings'])
        self.assertEqual(votes['migration']['missed_by_all'],['route'])
        self.assertEqual(votes['inventory']['first_two_reuse_then_fresh']['calls'],26)
        self.assertEqual(votes['inventory']['any_correct'],12)
        self.assertEqual(votes['transfer']['missed_by_all'],['new_limit'])
        self.assertNotIn('all_reuse',votes['transfer'])

    def test_selection_does_not_consult_test_grades(self):
        ports = self.report['transfer_checks']
        self.assertEqual(ports['inventory']['selected'],'transfer-compact')
        self.assertEqual(ports['migration']['paired'],dict(single_only=3,neither=1))
        a = deepcopy(self.archive)
        tr = self.report['votes']['transfer']
        # Changing held labels must not affect the inventory choice.
        for key in tr['arms']:
            a.jobs[key] = [replace(j,grade='pass' if key.endswith('schema') else 'missed_call')
                           for j in a.jobs[key]]
        port = r.transfer_check(a,tr,self.report['votes']['inventory']['arms'],tr['arms'],12)
        self.assertEqual(port['selected'],'transfer-compact')
        self.assertEqual(port['correct'],0)


if __name__=='__main__':
    unittest.main()
