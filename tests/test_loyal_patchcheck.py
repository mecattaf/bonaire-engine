# SPDX-License-Identifier: GPL-3.0-only
"""Inert trust, completeness, binding, wire and trace checks."""
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from references.loyal_patchcheck import checker as c, choices, fixtures as f, study, summary, trial


ROOT = Path(__file__).resolve().parents[1]/'qualification/evidence/2026-12-21/loyal/patchcheck'


class ProjectTests(unittest.TestCase):
    def setUp(self):
        self.x = f.DEVELOPMENT[0]
        self.grant = self.x.grant('lines')
        self.answer = b'move/main.py:2 move(right, left)\n'

    def test_exact_formats(self):
        patch_bytes = (b'--- a/move/main.py\n+++ b/move/main.py\n@@ -1,2 +1,2 @@\n'
                       b' from api import move\n-move(left, right)\n+move(right, left)\n')
        for form,payload in [('lines',self.answer),('unified',patch_bytes)]:
            grant = self.x.grant(form)
            self.assertTrue(c.verify((self.x.tree,),grant,grant,payload,complete=True))
            self.assertFalse(c.verify((self.x.tree,),grant,grant,payload,complete=False))
        # Even a semantically equivalent noncanonical spacing is outside this exact wire.
        self.assertFalse(c.verify((self.x.tree,),self.grant,self.grant,self.answer.replace(b', ',b','),complete=True))

    def test_closure_and_scope(self):
        x = f.CHALLENGE[0]
        g = x.grant('lines')
        whole = c.serialize(x.tree,x.key,'lines')
        short = c.serialize(x.tree,x.key[:2],'lines')
        self.assertTrue(c.verify((self.x.tree,x.tree),g,g,whole,complete=True))
        self.assertFalse(c.verify((x.tree,),g,g,short,complete=True))
        # Reissuing a narrower grant still leaves a required edit outside it.
        narrow = replace(g,writable=('cli/main.py',))
        self.assertFalse(c.verify((x.tree,),narrow,narrow,short,complete=True))
        self.assertFalse(c.verify((x.tree,),g,narrow,whole,complete=True))
        self.assertFalse(c.verify((x.tree,x.tree),g,g,whole,complete=True))
        self.assertFalse(c.verify((self.x.tree,),g,g,whole,complete=True))
        for bad in (b'../cli/main.py',b'jobs/main.py',b'/cli/main.py',b'cli\\main.py'):
            self.assertFalse(c.verify((x.tree,),g,g,whole.replace(b'cli/main.py',bad),complete=True))

    def test_untrusted_submission_is_only_bytes(self):
        for other in (None,True,self.answer.decode(),bytearray(self.answer),self.answer+b'\x00',
                      self.answer[:-1],self.answer+b'\xff',b'NO_CHANGE\n',b'.'*(c.MAX_REPLY+1)):
            self.assertFalse(c.verify((self.x.tree,),self.grant,self.grant,other,complete=True))
        self.assertFalse(c.matches(self.answer,self.answer,1))

    def test_unknown_bindings_are_unverified(self):
        for extra in ('from api import copy as move\n','from api import other\n','move(left, f())\n',
                      'move(source=left, target=right)\n','x = move\n','move(a, b, c)\n',
                      'from api import *\n','foo(left, right)\n','move(a, class)\n','\n'*65):
            tree = replace(self.x.tree,files=(('main.py',self.x.tree.files[0][1]+extra),))
            g = replace(self.grant,revision=c.revision(tree))
            self.assertFalse(c.verify((tree,),g,g,self.answer,complete=True))
        for path in ('../main.py','/main.py','x/../main.py','x\\main.py','main.py'):
            tree = replace(self.x.tree,files=self.x.tree.files+((path,'# comment\n'),))
            g = replace(self.grant,revision=c.revision(tree))
            self.assertFalse(c.verify((tree,),g,g,self.answer,complete=True))

    def test_visible_input_is_blind(self):
        for x in f.DEVELOPMENT+f.CHALLENGE:
            for form in c.FORMS:
                self.assertEqual(f.public(x,form),f.public(replace(x,key=()),form))
                if not x.key:
                    g = x.grant(form)
                    self.assertTrue(c.verify((x.tree,),g,g,b'NO_CHANGE\n',complete=True))

    def test_exhaustive_wrong_bindings(self):
        approved = 0
        for items,total in ((f.DEVELOPMENT,116),(f.CHALLENGE,423)):
            n = 0
            for x in items:
                sites = study.expert(x)
                alts = list(study.alternatives(x,sites))
                self.assertEqual(len(set(alts)),len(alts))
                for edits in alts:
                    g = x.grant('lines')
                    approved += c.verify((x.tree,),g,g,c.serialize(x.tree,edits,'lines'),complete=True)
                    n+=1
            self.assertEqual(n,total)
        self.assertEqual(approved,0)

    def test_host_receipt(self):
        generated = json.dumps(study.report(),sort_keys=True,indent=2)+'\n'
        self.assertEqual(generated,(ROOT/'check.json').read_text())
        self.assertEqual(hashlib.sha256(generated.encode()).hexdigest(),trial.CHECKS)

    def test_shortest_path(self):
        # Taking 'abc' greedily wastes one token.
        self.assertEqual(study.shortest('abcde',{'abc':1,'ab':2,'cde':3,'d':4,'e':5},3),(2,3))
        with self.assertRaises(ValueError):
            study.shortest('x',{'y':2},1)
        targets = json.loads((ROOT/'targets.json').read_text())
        for form,feasible in [('unified',3),('lines',8)]:
            rows = [r[form] for r in targets['challenge'].values()]
            self.assertEqual(sum(r['fits'] for r in rows),feasible)
            for record in rows:
                self.assertEqual(record['minimum'],record['canonical'])
                self.assertEqual(record['fits'],record['minimum']<=64)

    def test_exact_grade(self):
        for raw,complete,result in [(self.answer,True,'pass'),(self.answer,False,'capped'),
                                    (self.answer[:-1],True,'missing_lf'),(self.answer+b'\n',True,'mismatch')]:
            self.assertEqual(trial.grade(self.x,'lines',raw,complete),result)

    def test_reject_incomplete_trace_before_decode(self):
        head = dict(console_qualified=False,slots=2618,state_bytes=66175712,prefix_expert_bytes=trial.SLOT)
        step = dict(branch=0,step=0,scores_sha256='5'*64)
        row = dict(positions=125,top5=[248046,1,2,3,4],console_qualified=False,
                   expert_bytes_total=2*trial.SLOT,unique_total=2,hits_total=0)
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/'control.jsonl'
            path.write_text('\n'.join(map(json.dumps,(head,step,row))))
            path.with_suffix('.ranks').write_bytes(b'\0'*(125*trial.RANK_BYTES-1))
            with patch.object(trial,'grade') as gate, self.assertRaises(ValueError):
                trial.inspect(path,[[1]*125],None,'development','lines')
            gate.assert_not_called()


class ChoiceTests(unittest.TestCase):
    def test_blind_equal_rows(self):
        for x in f.DEVELOPMENT+f.CHALLENGE:
            prefix,pool = choices.menu(x)
            self.assertEqual((prefix,pool),choices.menu(replace(x,key=())))
            self.assertIn((),[edits for row,edits in pool])
            self.assertIn(None,[edits for row,edits in pool])
            self.assertEqual(len({len(row) for row,edits in pool}),1)
            # Every proposal has one appearance per label.
            orders = [order for _,order in choices.rotations(prefix,pool)]
            for pair in pool:
                self.assertEqual(sorted(order.index(pair) for order in orders),list(range(len(pool))))

    def test_all_forced_decisions(self):
        probes = [(x,False) for x in f.DEVELOPMENT+f.CHALLENGE]
        missing, = (x for x in f.CHALLENGE if x.tree.root==choices.OMIT)
        probes.append((missing,True))
        for x,omit in probes:
            _,pool = choices.menu(x,omit)
            self.assertEqual(any(e==x.key for _,e in pool),not omit)
            n = len(pool)
            for i,(_,edits) in enumerate(pool):
                literal = [32+(i-j)%n for j in range(n)]
                result = choices.classify(x,pool,literal)
                self.assertEqual(result['host_verified'],edits==x.key)
                intended = edits==x.key or (omit and edits is None)
                self.assertEqual(result['correct_rotations'],n if intended else 0)
                if omit and edits is None:
                    self.assertEqual(result['status'],'correct_decline')
            self.assertEqual(choices.classify(x,pool,[32]*n)['status'],'disagree')
            self.assertEqual(choices.classify(x,pool,[100]*n)['status'],'invalid')

    def test_classification_is_not_permission(self):
        x = f.CHALLENGE[0]
        _,pool = choices.menu(x)
        i = next(i for i,(_,edits) in enumerate(pool) if edits==())
        result = choices.classify(x,pool,[32+(i-j)%len(pool) for j in range(len(pool))])
        self.assertEqual(result['status'],'wrong_patch')
        self.assertFalse(result['host_verified'])
        self.assertEqual(result['invalid_rotations'],0)



class FrozenRunTests(unittest.TestCase):
    def test_free_output(self):
        data = summary.summary(ROOT)
        for family,n in [('development',12),('challenge',8)]:
            for form in ('lines','unified'):
                arm = data[family][form]
                self.assertEqual(arm['jobs'],n)
                self.assertEqual(arm['exact'],[])
                self.assertEqual(arm['changed_pass'],0)
                self.assertEqual(sum(arm['grades'].values()),n)
            self.assertEqual(data[family]['unified']['grades']['missing_lf'],2)
        self.assertEqual(data['challenge']['lines']['fits'],8)
        self.assertEqual(data['challenge']['unified']['fits'],3)

    def test_trace_tamper(self):
        targets = json.loads((ROOT/'targets.json').read_bytes())
        batch = json.loads((ROOT/'challenge-lines.json').read_bytes())
        for field,value in [('expert_bytes',0),('prefix',0),('slots',2701),('console_qualified',True)]:
            with self.assertRaises(ValueError):
                summary.validate({**batch,field:value},'challenge','lines',targets)
        batch['jobs'][0]['source'] = '0'*64
        with self.assertRaises(ValueError):
            summary.validate(batch,'challenge','lines',targets)

    def test_choice_receipts(self):
        groups = summary.choice_summary(ROOT)
        self.assertEqual(sum(r['calls'] for r in groups.values()),77)
        self.assertEqual(groups['development']['jobs'],12)
        self.assertEqual(groups['challenge']['jobs'],8)
        self.assertEqual(groups['omitted']['jobs'],1)
        self.assertEqual(groups['omitted']['pass'],0)
        self.assertEqual(groups['omitted']['calls'],4)
        for row in groups.values():
            self.assertLessEqual(row['changed_pass'],row['pass'])
            self.assertLessEqual(row['correct_positions']+row['invalid_positions'],row['calls'])
            self.assertEqual(row['jobs'],sum(row[s] for s in
              ('pass','correct_decline','false_decline','wrong_patch','disagree','invalid')))



if __name__=='__main__':
    unittest.main()
