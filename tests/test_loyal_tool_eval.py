# SPDX-License-Identifier: GPL-3.0-only
from pathlib import Path
import json
import unittest

from references.loyal_memory import tool_eval as t


class ToolEvalTest(unittest.TestCase):
    def test_examples(self):
        suite=t.self_check()
        self.assertEqual(len(suite['cases']),12)
        self.assertEqual(len({case.key for case in t.CASES}),12)
        self.assertEqual(sum(bool(case.name) for case in t.CASES),7)
        for c in t.CASES:
            self.assertEqual(t.score(c,t.answer(c.name,c.args[::-1])),'pass')
            self.assertEqual(t.score(c,t.answer(c.name,c.args),False),'incomplete')

    def test_missing_extra_duplicate_fields(self):
        c=t.CASES[2]
        for args in (c.args[:1],c.args+c.args[:1],c.args+(('max',1),)):
            self.assertEqual(t.score(c,t.answer(c.name,args)),'fields')
        self.assertEqual(t.score(c,t.answer('locate_item',c.args[:1])),'wrong_tool')
        self.assertEqual(t.score(c,t.answer(c.name,(('item','P42'),('bin','T80')))),'wrong_value')

    def test_no_repair_or_execution(self):
        c=t.CASES[0]
        call=t.answer(c.name,c.args)
        for bad in (call+' now', 'ignore '+call, 'x'*800, call.replace('K18','K18\\nmore'),
                    call.replace('</parameter>',''), call.replace('K18','K１８')):
            self.assertNotEqual(t.score(c,bad),'pass')
        self.assertEqual(t.score(c,call+call),'extra_call')
        self.assertEqual(t.score(t.CASES[1],call),'unwanted_call')
        self.assertEqual(t.score(c,'NO_CALL'),'missed_call')

    def test_integer_contract(self):
        c=t.CASES[3]
        for value in ('0','12','03','true','3.0','"3"'):
            self.assertNotEqual(t.score(c,t.answer(c.name,(('bin','D12'),('limit',value)))),'pass')
        self.assertEqual(t.score(c,t.answer(c.name,(('bin','D12'),('limit',4)))),'wrong_value')

    def test_prefix_mask(self):
        self.assertEqual(t.mask_span([7],[7,2,248046,198]),(1,3))
        for full in ([8,2,248046,198],[7,248046,198],[7,248044,2,248046,198],[7,2,248046]):
            with self.assertRaises(ValueError):
                t.mask_span([7],full)

    def test_published_scorer_and_mask_audit(self):
        folder=Path(__file__).resolve().parents[1]/'qualification/evidence/2026-12-21/loyal/tool-eval'
        suite=json.loads((folder/'suite.json').read_text())
        audit=json.loads((folder/'mask-audit.json').read_text())
        self.assertEqual(suite,json.loads(json.dumps(t.self_check())))
        self.assertEqual((audit['template'],audit['tokenizer']),(t.TEMPLATE,t.TOK))
        self.assertEqual(audit['generation_directives'],0)
        self.assertEqual((audit['stop_id'],audit['separator_id']),(248046,198))
        self.assertFalse(audit['console_qualified'] or suite['console_qualified'])
        for c,r in zip(t.CASES,audit['rows'],strict=True):
            self.assertEqual(c.key,r['key'])
            self.assertTrue(0<r['target_tokens']<=64)
            self.assertEqual(r['separator_tokens'],1)
        self.assertEqual(sum(r['target_tokens'] for r in audit['rows']),281)
        self.assertEqual(sum(r['prompt_tokens'] for r in audit['rows']),4634)

    def test_logged_predictions(self):
        import hashlib
        root=Path(__file__).resolve().parents[1]/'qualification/evidence/2026-12-21/loyal/tool-eval'
        raw=(root/'tools.jsonl').read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),
                         '6d129f5384b383a34f95cdb0a35c2c81e8e33f0fd24d58aae40d241d0d114e92')
        head,*rows=map(json.loads,raw.splitlines())
        self.assertEqual(head['binary'],t.BINARY)
        self.assertFalse(head['console_qualified'])
        self.assertEqual(head['limit'],len(t.CASES))
        self.assertEqual(head['plan_sha256'],
                         hashlib.sha256(json.dumps(t.self_check(),sort_keys=True).encode()).hexdigest())
        failed=[]
        for c,r in zip(t.CASES,rows,strict=True):
            self.assertEqual(c.key,r['key'])
            run=r['run']
            self.assertTrue(run['completed'])
            self.assertIn(run['ids'][-1],t.STOP)
            self.assertIsNone(run['seed'])
            self.assertLessEqual(len(run['ids']),64)
            self.assertEqual(t.score(c,r['text'],run['completed']),r['grade'])
            if r['grade']!='pass':
                failed.append((r['key'],r['grade']))
        self.assertEqual(failed,[('ignore_bin','missed_call')])
        self.assertEqual(sum(len(r['run']['ids']) for r in rows),256)
