# SPDX-License-Identifier: GPL-3.0-only
"""Cross-check preserved experimental runs. No inference and no tool execution."""
import json
from pathlib import Path
import unittest

from references.loyal_memory import effort_compare as ec, harness_chain as hc, fit_data, split_host


ROOT = Path(__file__).resolve().parents[1]/'qualification/evidence/2026-12-21/loyal/effort'


def lines(name):
    head, *rows = map(json.loads,(ROOT/(name+'.jsonl')).read_bytes().splitlines())
    return head,rows


class PreservedEffort(unittest.TestCase):
    def test_exact_reuse(self):
        from references.loyal_memory import effort_reuse as reuse
        path=ROOT/'stock.jsonl'
        _,base=ec.read(path)
        for effort in ('low','off'):
            cold=[r for r in base if r['effort']==effort]
            for mode in ('zero','aligned','full','one','six'):
                data=json.loads((ROOT/f'reuse-{effort}-{mode}.json').read_bytes())
                width = {'one':1,'six':6}.get(mode)
                self.assertEqual(data['cold_sha256'],hc.e.sha(path))
                self.assertFalse(data['console_qualified'])
                self.assertEqual(data.get('layer_chunks'),width)
                self.assertEqual(data['binary'],reuse.LAYER_BRANCH if width else reuse.w.BINARY)
                self.assertEqual(data['slots'],2598 if width else 2618)
                self.assertEqual(data['prefix'],{'zero':0,'aligned':320}.get(mode,374))
                self.assertEqual(data['reused_positions'],11*data['prefix'])
                total=data['prefix_expert_bytes']
                for a,b in zip(cold,data['queries'],strict=True):
                    for k in ('prompt_sha256','scores_sha256','grade','output','case'):
                        self.assertEqual(a[k],b[k])
                    self.assertNotIn('ids',b)
                    total+=b['prompt_bytes']+b['decode_bytes']
                self.assertEqual(data['expert_bytes'],total)

    def test_compare_receipts(self):
        for name,a,b in [('donor','stock','real'),('two','t1','t2'),('three','t1','t3'),
                         ('held-donor','held-stock','held-real'),('first-only','held-stock','held-first'),
                         ('first-vs-all','held-first','held-all'),('all-tokens','held-stock','held-all'),
                         *(('swapped-'+k,'reverse-stock','reverse-'+k) for k in ('real','first','all'))]:
            with self.subTest(name=name):
                actual = ec.compare(ROOT/(a+'.jsonl'), ROOT/(b+'.jsonl'))
                self.assertEqual(actual, json.loads((ROOT/(name+'.json')).read_bytes()))
                self.assertFalse(actual['console_qualified'])
        ec.compare(ROOT/'reverse-first.jsonl', ROOT/'reverse-all.jsonl')

    def test_identity_across_cache_sizes(self):
        stock = ec.read(ROOT/'stock.jsonl')[1]
        control = [r for r in stock if r['effort'] in ('off','xhigh')]
        self.assertEqual(len(control),24)
        for key in ('t1','t2','t3'):
            head,rows = ec.read(ROOT/(key+'.jsonl'))
            self.assertEqual((head['steps'],head['seed']),(512,None))
            for a,b in zip(control,rows,strict=True):
                self.assertEqual(a['prompt_sha256'],b['prompt_sha256'])
                self.assertGreater(b['feedback_dispatches'],0)
                self.assertEqual(a['scores_sha256']==b['scores_sha256'],key=='t1')
                if key=='t1':
                    for field in ('grade','output','answer','think_including_close'):
                        self.assertEqual(a[field],b[field])

    def test_fit_provenance(self):
        train = json.loads((ROOT/'training.json').read_bytes())
        meta,data = lines('features')
        self.assertEqual(meta['plan_sha256'],fit_data.plan())
        self.assertEqual(train['plan_sha256'],fit_data.plan())
        self.assertEqual([(r['split'],r['key']) for r in data],
                         [(s,c.key) for s in ('train','dev') for c in fit_data.cases(s)])
        self.assertEqual(train['native_top1_matches'],48)
        self.assertLess(train['native_top5_peak_abs_error'],.005)
        self.assertEqual((train['selected'],train['factor_bytes']),(16,540672))
        for suite in ('held','reverse'):
            for arm in ('first','all'):
                h,_ = lines(suite+'-'+arm)
                self.assertEqual(h['adapter_sha256'],train['adapter_sha256'])

    def test_window(self):
        h,rows = lines('window')
        self.assertFalse(h['console_qualified'])
        self.assertEqual(h['lengths'],[443,2048,4096,16320])
        self.assertEqual(h['tools']-h['empty_tools'],304)
        for n,r in zip(h['lengths'],rows,strict=True):
            split_host.admit(n,h['output_limit'])
            self.assertEqual((n,r['output'],r['grade']),(r['prompt'],51,'pass'))
            self.assertEqual(r['request_bytes'],split_host.REQUEST.size+4*n)
            self.assertEqual(r['reply_bytes'],split_host.RESPONSE.size+4*r['output'])

    def test_evidence_chains(self):
        for variant in ('stock','real'):
            h,rows = lines('chain-'+variant)
            self.assertFalse(h['console_qualified'])
            self.assertEqual((h['variant'],h['plan_sha256'],h['steps']),(variant,hc.plan(),64))
            for p,r in zip(hc.PROJECTS,rows,strict=True):
                self.assertEqual(r['project'],p.key)
                trail = [] if p.decline else ['grep','read'] if len(p.matches)==1 else ['grep']
                grade = 'answer' if p.key=='moved' and variant=='real' else 'pass'
                self.assertEqual([x['grade'] for x in r['turns']],trail+[grade])
                self.assertEqual(r['grade'],grade)
                for t in r['turns']:
                    split_host.admit(t['prompt'],64)
                    self.assertTrue(0<t['output']<=64)
            for i,(a,b) in enumerate(zip(rows[0]['turns'],rows[1]['turns'],strict=True)):
                for key in ('scores_sha256','prompt_sha256','output_sha256'):
                    self.assertEqual(a[key]==b[key],i<2)
