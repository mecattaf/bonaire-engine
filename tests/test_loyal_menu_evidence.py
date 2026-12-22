# SPDX-License-Identifier: GPL-3.0-only
"""Recheck decisions from stored first IDs, menu identities and letter scores."""
import json
from pathlib import Path
import unittest

from references.loyal_memory import intent_choices as ic, intent_stress as stress

ROOT = Path(__file__).resolve().parents[1]/'qualification/evidence/2026-12-21/loyal/effort'


class MenuEvidence(unittest.TestCase):
    def assert_decision(self, row, menu):
        self.assertEqual(row['order'],list(menu))
        choices = ic.choose(menu,row['token'],row['letter_logits'])
        self.assertEqual(choices,{k:row[k] for k in choices})
        self.assertTrue(0<row['prompt']<16384)
        self.assertRegex(row['prompt_sha256'],r'^[0-9a-f]{64}$')
        self.assertRegex(row['scores_sha256'],r'^[0-9a-f]{64}$')
        self.assertGreater(row['expert_bytes'],0)

    def test_paired(self):
        header,*cases=map(json.loads,(ROOT/'intent-choices.jsonl').read_text().splitlines())
        self.assertFalse(header['console_qualified'])
        self.assertEqual(header['labels_sha256'],ic.digest(ic.LABELS))
        self.assertEqual([r['case'] for r in cases],[*ic.QUESTIONS,*ic.HELD])
        for name,digest in header['source_sha256'].items():
            self.assertEqual(ic.e.sha(Path(ic.__file__).with_name(name+'.py')),digest)
        for case in cases:
            key=case['case']
            gold,menu=ic.LABELS[key],ic.MENUS[key]
            self.assertEqual(case['expected'],gold)
            rows=case['presentations']
            for row,order in zip(rows,[menu,ic.rotate(menu)],strict=True):
                self.assert_decision(row,order)
            for mode in ('literal','forced'):
                self.assertEqual(ic.evaluate(rows,menu,ic.approved(menu),gold,mode),case[mode])
            for k in ('expert_bytes','prompt','engram_bytes'):
                self.assertEqual(sum(r[k] for r in rows),case[k])
        held=[r['literal'] for r in cases if r['split']=='held']
        for k,n in [('first',12),('rotated',9),('paired',9)]:
            self.assertEqual(sum(r[k].startswith('correct_') for r in held),n)

    def test_order_and_removal(self):
        for _,k,arm,menu,gold in stress.scheduled():
            ic.approved(menu)
            self.assertIn(gold,menu)
            if arm=='removed':
                self.assertNotIn(ic.LABELS[k],menu)
                self.assertEqual(gold,ic.NONE)
            for h in menu:
                self.assertEqual(sorted(x.index(h) for x in stress.rotations(menu)),list(range(len(menu))))
        same=stress.evaluate([dict(literal='p74')]*3,ic.NONE)
        self.assertEqual((same['complete'],same['pair_wrong_lookup']),('unwanted',3))
        invalid=stress.evaluate([dict(literal=None)]*3,ic.NONE)
        self.assertEqual((invalid['pair_agree'],invalid['complete']),(0,'unstable'))

    def test_stress(self):
        base=ROOT/'intent-choices.jsonl'
        prev={r['case']:r['presentations'] for r in map(json.loads,base.read_text().splitlines()[1:])}
        h,*cases=map(json.loads,(ROOT/'intent-stress.jsonl').read_text().splitlines())
        self.assertFalse(h['console_qualified'])
        self.assertEqual(h['schedule_sha256'],ic.digest(list(stress.scheduled())))
        self.assertEqual(h['reference_sha256'],ic.e.sha(base))
        self.assertEqual(h['driver_sha256'],ic.e.sha(Path(stress.__file__)))
        for r,(split,key,arm,menu,gold) in zip(cases,stress.scheduled(),strict=True):
            self.assertEqual((r['split'],r['case'],r['arm']),(split,key,arm))
            rows=r['presentations']
            if arm=='original':
                self.assertEqual(rows[:2],prev[key])
            for row,order in zip(rows,stress.rotations(menu),strict=True):
                self.assert_decision(row,order)
            for name,val in stress.evaluate(rows,gold).items():
                self.assertEqual(r[name],val)
        self.assertEqual(sum(r['total'] for r in cases),107)
        self.assertEqual([r['case'] for r in cases if r['complete']=='unwanted'],['marker'])
        self.assertEqual([r['case'] for r in cases if r['pair_wrong_lookup']],['plain','moved','marker'])
        for split,arm,n in [('design','original',7),('held','original',8),
                            ('design','removed',2),('held','removed',3)]:
            self.assertEqual(sum(r['complete'].startswith('correct_') for r in cases
                                 if r['arm']==arm and r['split']==split),n)
