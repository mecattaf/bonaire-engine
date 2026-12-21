# SPDX-License-Identifier: GPL-3.0-only
"""Check all archived position and route statistics without model weights."""
import json
import unittest

import numpy as np

from references.loyal_pair import propagate as probe

EV = probe.lexical.lx.EV
ROOT = EV/'propagation'
REPORT = json.loads((ROOT/'summary.json').read_text())


class PropagationTest(unittest.TestCase):
    def test_archive_plot(self):
        self.assertEqual(probe.chart(REPORT)+'\n',(ROOT/'layers.svg').read_text())

    def test_exact_control_detects_signed_zero_and_dtype(self):
        x = np.asarray([0.],dtype='f4')
        probe.same(x,x.copy(),'identical')
        for other in (-x,x.astype('f8'),x[None]):
            with self.assertRaises(ValueError):
                probe.same(x,other,'different')

    def test_kv_accounting_uses_fp16_bits(self):
        x = np.ones((3,2,256),dtype='f2')
        y = x.copy()
        y[1,0,:10] += 1
        stats = probe.kv(x,y)
        self.assertEqual(stats['changed'],10)
        self.assertEqual(stats['changed_positions'],1)
        with self.assertRaises(ValueError):
            probe.kv(x.astype('f4'),y)

    def test_top_and_distribution_changes(self):
        scores = np.asarray([[7.,6.,5.,4.,3.,1.],[9.,8.,7.,6.,5.,4.]],dtype='f4')
        changed = scores.copy()
        changed[1,-1] = 10
        a,b = probe.gather(scores,changed)
        self.assertEqual(a['tv'],0)
        self.assertEqual(a['overlap'],5)
        self.assertFalse(a['top1_changed'])
        self.assertGreater(b['tv'],0)
        self.assertEqual(b['overlap'],4)
        self.assertTrue(b['top1_changed'])
        self.assertEqual(b['published']['ids'][0],5)

    def test_inputs_and_every_top_five(self):
        self.assertEqual(probe.digest(EV/'lexical/study.json'),probe.PIN)
        previous = json.loads((EV/'lexical/study.json').read_text())
        self.assertEqual(set(REPORT['prompts']),set(probe.FEED))
        for name,result in REPORT['prompts'].items():
            self.assertEqual(result['rows_sha256'],previous['prompts'][name]['rows_sha256'])
            file = ROOT/(name+'.jsonl')
            self.assertEqual(result['records_sha256'],probe.digest(file))
            rows = [json.loads(s) for s in file.read_text().splitlines()]
            self.assertEqual([r['position'] for r in rows],list(range(54)))
            self.assertEqual(result['top1_changes'],sum(r['top1_changed'] for r in rows))
            for row in rows:
                a,b = [row[k]['ids'] for k in ('original_rows','published')]
                self.assertEqual(len(set(a)),5)
                self.assertEqual(len(set(b)),5)
                self.assertEqual(row['top1_changed'],a[0]!=b[0])
                self.assertEqual(row['overlap'],len(set(a)&set(b)))
                self.assertLessEqual(row['tv'],1.)
                self.assertGreaterEqual(row['tv'],0.)
                self.assertGreaterEqual(row['kl'],0.)
            for metric in ('tv','kl'):
                self.assertAlmostEqual(result[metric]['mean'],np.mean([r[metric] for r in rows]))

    def test_every_expert_decision_and_kv_counts(self):
        for name,result in REPORT['prompts'].items():
            rows = [json.loads(s) for s in (ROOT/(name+'.jsonl')).read_text().splitlines()]
            ranks = []
            for key in ('original_rows','published'):
                ids = np.asarray([r[key+'_experts'] for r in rows])
                self.assertEqual(ids.shape,(54,40,8))
                self.assertTrue(0<=ids.min()<=ids.max()<256)
                self.assertTrue(np.all(np.diff(np.sort(ids),axis=-1)>0))
                self.assertEqual(probe.sha(ids.astype('u1')),result[key+'_routes_sha256'])
                ranks.append(ids)
            a,b = ranks
            np.testing.assert_array_equal(a[:,0],b[:,0])
            self.assertEqual(result['layers'][0]['residual']['relative_l2'],0.)
            for index,layer in enumerate(result['layers']):
                x,y = a[:,index],b[:,index]
                overlap = probe.forward.overlap(x,y)
                self.assertEqual(layer['changed_sets'],np.count_nonzero(overlap<8))
                self.assertEqual(layer['top1_changes'],np.count_nonzero(x[:,0]!=y[:,0]))
                self.assertEqual(layer['order_changes'],np.count_nonzero((x!=y).any(1)))
                self.assertEqual(layer['common_ids'],overlap.sum())
                self.assertEqual(bool(layer['kv']),index%4==3)
            for field in ('top1_changes','changed_sets','order_changes','common_ids'):
                self.assertEqual(result['routes'][field],sum(l[field] for l in result['layers']))
            for name in ('k','v'):
                self.assertEqual(result['kv'][name]['elements'],10*54*2*256)
                for key in ('changed','changed_positions'):
                    actual = sum(l['kv'][name][key] for l in result['layers'] if l['kv'])
                    self.assertEqual(actual,result['kv'][name][key])
