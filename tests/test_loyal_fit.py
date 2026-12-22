# SPDX-License-Identifier: GPL-3.0-only
"""No model dependency or external tool use for the gradient and split checks."""
import unittest
import numpy as np

from references.loyal_memory import fit_data as data, fit_mixer as fit
from references.loyal_memory.effort import CASES


class FitPilot(unittest.TestCase):
    def test_reverse_never_used_for_fit(self):
        self.assertNotIn('reverse', data.design()['splits'])
        forward = [c for c in data.cases('test') if c.tool]
        reverse = data.cases('reverse')
        self.assertEqual(len(reverse), 8)
        for a,b in zip(forward,reverse,strict=True):
            self.assertEqual((a.key,a.tool),(b.key,b.tool))
            key = 'limit' if a.tool == 'read' else 'pattern'
            x, y = str(dict(a.args)[key]), str(dict(b.args)[key])
            self.assertNotEqual(x,y)
            self.assertLess(a.question.index(y),a.question.index(x))
            self.assertLess(b.question.index(x),b.question.index(y))

    def test_depth_checked_at_every_step(self):
        from references.loyal_memory.effort import check_depth
        for name, depth in [('t1',40),('t2',56),('t3',72)]:
            rows = [dict(unique_total=5300+i*depth*8) for i in range(4)]
            self.assertEqual(check_depth(rows,name), depth)
            rows[1]['unique_total'] += 1
            with self.assertRaises(ValueError):
                check_depth(rows,name)

    def test_splits(self):
        parts = [data.cases(s) for s in ('train','dev','test')]
        self.assertEqual(list(map(len,parts)), [32,16,16])
        projects = set()
        for cases in parts:
            names = {c.key.split('_')[0] for c in cases}
            self.assertFalse(names & projects)
            projects |= names
            self.assertEqual(len(names)*4,len(cases))
            self.assertEqual(sum(bool(c.tool) for c in cases),len(cases)//2)
        questions = [c.question for group in parts+[CASES] for c in group]
        self.assertEqual(len(questions),len(set(questions)))
        self.assertEqual(data.plan(),'ff9a4ca98ecb421612db3f56583b9d2a722548b5b695e0f9ec0d06c4d8284bd2')

    def test_gradient_each_factor(self):
        rng = np.random.default_rng(411)
        x = rng.standard_normal((5,12))
        labels = np.array([3,5,4,0,1])
        base = [rng.standard_normal(shape) for shape in [(7,12),(12,7),(9,3)]]
        terms = [rng.standard_normal(shape)*.1 for shape in [(2,12),(7,2),(2,7),(12,2)]]
        loss, _, grad, _ = fit.loss_grad(x,labels,base,terms)
        for f, g in zip(terms,grad,strict=True):
            step = 1e-5
            v = rng.standard_normal(f.shape)
            f += step*v
            plus = fit.loss_grad(x,labels,base,terms,False)[0]
            f -= 2*step*v
            minus = fit.loss_grad(x,labels,base,terms,False)[0]
            f += step*v
            self.assertAlmostEqual((plus-minus)/(2*step),float((v*g).sum()),places=8)
        updated = [f-1e-3*g for f,g in zip(terms,grad,strict=True)]
        self.assertLess(fit.loss_grad(x,labels,base,updated,False)[0],loss)

    def test_no_candidate_for_worse_dev(self):
        base = dict(correct=8,false_calls=1,other=0,loss=1.)
        self.assertFalse(fit.eligible(base,base))
        for change in (dict(correct=7),dict(false_calls=2),dict(other=1)):
            self.assertFalse(fit.eligible(base,dict(base,loss=.9,**change)))
        self.assertTrue(fit.eligible(base,dict(base,loss=.7)))

    def test_initialization_and_layout(self):
        x = np.arange(32,dtype='f').reshape(2,16)
        weights = [np.full(shape,.01,dtype='f') for shape in [(5,16),(16,5)]]
        values = fit.initialize(*weights)
        self.assertEqual(sum(v.size for v in values),2*fit.RANK*(16+5))
        self.assertTrue(all(v.dtype == np.float32 for v in values))
        for w,a,b in zip(weights,values[::2],values[1::2],strict=True):
            self.assertTrue(np.all(b==0) and np.any(a!=0))
            data_in = x[:,:w.shape[1]]
            np.testing.assert_array_equal(fit.project(data_in,w,a,b),data_in@w.T)


class DecisionTests(unittest.TestCase):
    def test_strict_and_default(self):
        from references.loyal_memory import effort
        c = data.cases('test')[0]
        def call(offset):
            fields = ''.join(f'<parameter={k}>\n{v}\n</parameter>\n'
                             for k,v in c.args+(('offset',offset),))
            return '<tool_call>\n<function=read>\n'+fields+'</function>\n</tool_call>'
        self.assertEqual(effort.score(c,call(1)), 'fields')
        self.assertEqual(effort.score(c,call(1),allow_defaults=True), 'pass')
        self.assertNotEqual(effort.score(c,call(2),allow_defaults=True), 'pass')

    def test_completed_work_denominator(self):
        from references.loyal_memory import effort_compare as ec
        row = dict(output=51, grade='pass', needs_call=True, prompt=405, peak_kib=1,
                   expert_bytes=850688, think_including_close=0)
        failure = dict(row,output=512,grade='capped_thinking',think_including_close=512)
        longer = dict(row,output=97,think_including_close=46)
        result = ec.totals([row,failure,longer])
        self.assertEqual((result['passed'],result['passed_within_64']), (2,1))
        self.assertEqual(result['output_per_pass'],330)
        self.assertEqual(result['expert_bytes_per_pass'],1276032)
        self.assertIsNone(ec.totals([failure])['output_per_pass'])
