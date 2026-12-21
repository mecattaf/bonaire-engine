# SPDX-License-Identifier: GPL-3.0-only
from dataclasses import replace
import re
import unittest

from references.loyal_memory import procedure as p


class ProcedureTest(unittest.TestCase):
    def test_literal_keys_match_independent_bindings(self):
        for case in p.CASES:
            out = p.deterministic(case)
            self.assertEqual(out, case.expected)
            self.assertEqual(p.grade(case, out, True), 'pass')
            self.assertEqual(p.grade(case, out.replace(', ', ',\t'), True), 'pass')
            self.assertEqual(p.grade(case, case.call(case.args), True),
                             'pass' if case.old==case.new else 'order')
        corrupted = replace(p.CASES[0], expected='move(left, right)')
        self.assertEqual(p.grade(corrupted, p.deterministic(corrupted), True), 'order')

    def test_binding_guard(self):
        case = p.CASES[0]
        for bad in (dict(new='source source'), dict(old='x x',new='x x'),
                    dict(args='one'), dict(args='x y z'), dict(args='f() y'),
                    dict(args='x[0] y'), dict(name='a.b')):
            with self.assertRaises((ValueError,TypeError)):
                p.deterministic(replace(case,**bad))

    def test_strict_output(self):
        case = p.CASES[0]
        for text in ['move(right, left);', 'move(right, left) # comment',
                     'move(right, left)\nignore', 'move(\nright,left)',
                     'move(left, right)', 'move(right,left,extra)', 'move(right,right)',
                     'other(right,left)', 'move(right,extract())', 'move(right,léft)',
                     '`move(right,left)`', 'move(right, left)'+(' '*340), '']:
            self.assertNotEqual(p.grade(case,text,True),'pass')
        self.assertEqual(p.grade(case,case.expected,False),'incomplete')

    def test_same_facts_disjoint_example(self):
        names = set(re.findall(p.NAME, p.GUIDE.split('Example\n')[1]))
        self.assertEqual(len(p.CASES), 12)
        self.assertEqual(sum(c.new==c.old for c in p.CASES), 2)
        for case in p.CASES:
            a = p.prompt(case, 'brief')
            b = p.prompt(case, 'procedure')
            self.assertEqual(a,b.replace(p.GUIDE+'\n',''))
            self.assertTrue(names.isdisjoint(re.findall(p.NAME,case.expected)))
            if case.old!=case.new:
                self.assertNotIn(case.expected,b)
            self.assertEqual(a, p.prompt(replace(case,expected='unseen'), 'brief'))

    def test_plan_and_pairing(self):
        design = p.design(lambda text:[1, 2, len(text)])
        rows = []
        for i,r in enumerate(design['runs']):
            self.assertEqual(r['arm'],p.ARMS[((i//2)+i)%2])
            row = dict(name=r['name'], arm=r['arm'], grade='pass' if i%2 else 'order',
                       run=dict(prompt=3, ids=[1,2], expert_bytes=8, engram_bytes=4,
                                load_ms=9,prompt_ms=10,decode_ms=11))
            rows.append(row)
        s = p.summary(rows)
        self.assertEqual(len(s['pairs']['brief_only']),6)
        self.assertEqual(len(s['pairs']['procedure_only']),6)
        self.assertEqual(s['totals']['brief']['emitted_ids'],24)
        with self.assertRaises(ValueError):
            p.summary(rows[:-1])
        with self.assertRaises(ValueError):
            p.summary(rows+[rows[-1]])

    def test_published_pairs(self):
        import json
        from pathlib import Path
        root = Path(__file__).resolve().parents[1]/'qualification/evidence/2026-12-21/loyal/procedure'
        design = json.loads((root/'design.json').read_text())
        rows = [json.loads(line) for line in (root/'calls.jsonl').read_text().splitlines()]
        summary = json.loads((root/'summary.json').read_text())
        self.assertEqual(p.sha(root/'design.json'), summary['plan_sha256'])
        self.assertEqual(p.sha(root/'calls.jsonl'), summary['rows_sha256'])
        self.assertFalse(design['console_qualified'] or summary['console_qualified'])
        cases = {c.name:c for c in p.CASES}
        for plan,row in zip(design['runs'],rows,strict=True):
            c = cases[row['name']]
            run = row['run']
            self.assertEqual((row['name'],row['arm']), (plan['name'],plan['arm']))
            self.assertEqual(p.prompt(c,row['arm']), plan['prompt'])
            self.assertEqual(plan['sha256'], run['prompt_sha256'])
            self.assertEqual(plan['tokens'],run['prompt'])
            self.assertEqual(run['completed'],run['ids'][-1] in p.STOP)
            self.assertEqual(p.grade(c,row['text'],run['completed']),row['grade'])
        for key,value in p.summary(rows).items():
            self.assertEqual(summary[key],value)
        baseline = summary['deterministic']
        self.assertEqual(baseline['outputs'],[c.expected for c in p.CASES])
        self.assertEqual(baseline['passed'],len(p.CASES))

    def test_prefix_boundaries(self):
        from references.loyal_memory.procedure_warm import boundary
        prefix=list(range(166))
        self.assertEqual(boundary([prefix+[1],prefix+[2]]),(166,128))
        self.assertEqual(boundary([[1]*65,[1]*64+[2]]),(64,64))
        self.assertEqual(boundary([[1]*64,[1]*65]),(64,0))
        self.assertEqual(boundary([[1],[2]]),(0,0))
        with self.assertRaises(ValueError):
            boundary([[1],[]])

    def test_branch_rejects_changed_scores_or_ids(self):
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        from references.loyal_memory import procedure_warm as w
        control=dict(ids=[12,248046],scores_sha256='a'*64,prompt_sha256='b'*64)
        group=[([1]*64+[i],dict(name=str(i),run=control,grade='pass')) for i in [3,4]]
        with tempfile.TemporaryDirectory() as d:
            for changed in [dict(scores_sha256='d'*64),dict(ids=[11,248046])]:
                result=dict(queries=[dict(control,**changed),dict(control)])
                with patch.object(w,'trial',return_value=result):
                    with self.assertRaisesRegex(ValueError,'changed answer'):
                        w.batch(group,Path(d))

    def test_published_warm_replay(self):
        import json
        from pathlib import Path
        from references.loyal_memory import procedure_warm as w
        root = Path(__file__).resolve().parents[1]/'qualification/evidence/2026-12-21/loyal/procedure'
        cold = [json.loads(row) for row in (root/'calls.jsonl').read_text().splitlines()]
        self.assertEqual(p.sha(root/'calls.jsonl'), w.COLD)
        self.assertEqual(p.sha(root/'design.json'), w.PLAN)
        for name, prefixes in [('warm', (64,128)), ('zero', (0,0))]:
            data = json.loads((root/(name+'.json')).read_text())
            self.assertFalse(data['console_qualified'])
            self.assertTrue(data['continuous'])
            self.assertEqual((data['binary'], data['plan_sha256'], data['cold_sha256']),
                             (w.BINARY,w.PLAN,w.COLD))
            for arm, n in zip(p.ARMS, prefixes, strict=True):
                shared = data[arm]
                group = [r for r in cold if r['arm']==arm]
                queries = shared['queries']
                self.assertEqual(shared['prefix'],n)
                self.assertEqual(shared['slots'],2618)
                self.assertEqual(shared['state_bytes'],66175712)
                self.assertEqual(shared['shared'],64 if arm=='brief' else 166)
                self.assertEqual(shared['reused_positions'],11*n)
                self.assertEqual(shared['prompt_positions'],sum(r['run']['prompt'] for r in group)-11*n)
                self.assertEqual(shared['passed'],sum(r['grade']=='pass' for r in group))
                self.assertEqual(shared['expert_bytes'],shared['prefix_expert_bytes']+
                                 sum(r['prompt_bytes']+r['decode_bytes'] for r in queries))
                self.assertAlmostEqual(shared['total_ms'],shared['prefix_ms']+shared['load_ms']+
                                       sum(q['prompt_ms']+q['decode_ms'] for q in queries),places=3)
                for q,r in zip(queries,group,strict=True):
                    self.assertEqual((q['name'],q['grade']),(r['name'],r['grade']))
                    self.assertEqual(q['positions'],r['run']['prompt'])
                    for field in ('ids','scores_sha256','prompt_sha256'):
                        self.assertEqual(q[field],r['run'][field])
