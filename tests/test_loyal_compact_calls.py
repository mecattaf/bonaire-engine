# SPDX-License-Identifier: GPL-3.0-only
from dataclasses import asdict
import hashlib
import json
import os
from pathlib import Path
import unittest

from references.loyal_memory import compact_calls as c, procedure, tool_eval as t

FOLDER = Path(__file__).resolve().parents[1] / 'qualification/evidence/2026-12-21/loyal/tool-eval'


ARMS = ('compact-calls', 'clarified', 'transfer', 'transfer-rule', 'transfer-schema', 'limits')


def fixtures(arm):
    if arm == 'limits':
        return c.LIMITS
    return c.PROBES if arm.startswith('transfer') else t.CASES


def sha(data):
    return hashlib.sha256(data).hexdigest()


class CompactCalls(unittest.TestCase):
    def test_strict_positional_fields(self):
        for case in t.CASES + c.PROBES + c.LIMITS:
            target = ' '.join([case.name] + [str(v) for _, v in case.args]) or 'NO_CALL'
            self.assertEqual(c.grade(case, target), 'pass')
            self.assertEqual(c.grade(case, target, False), 'incomplete')
            self.assertNotEqual(c.grade(case, target + '\nNO_CALL'), 'pass')
        count = t.CASES[2]
        self.assertEqual(c.grade(count, 'stock_count P42 T80'), 'wrong_value')
        for bad in ['stock_count T80', 'stock_count T80  P42', 'stock_count T80 P42 extra',
                    'stock_count T80 P42;', 'stock_count T80 Ｐ42', 'stock_count T80 P42\n#']:
            self.assertNotEqual(c.grade(count, bad), 'pass')
        self.assertEqual(c.grade(t.CASES[3], 'recent_scans D12 03'), 'type_or_range')
        self.assertEqual(c.grade(t.CASES[4], 'locate_item G14'), 'unwanted_call')

    def test_recorded_decisions(self):
        for arm in ARMS:
            with self.subTest(arm=arm):
                head, *rows = map(json.loads, (FOLDER/(arm+'.jsonl')).read_text().splitlines())
                cases = fixtures(arm)
                plan = t.self_check() if cases is t.CASES else [asdict(x) for x in cases]
                self.assertEqual(head['plan_sha256'], sha(json.dumps(plan, sort_keys=True).encode()))
                self.assertFalse(head['console_qualified'])
                self.assertEqual(head['binary'], t.BINARY)
                rule = c.CLARIFIED if arm in ('clarified', 'transfer-rule', 'limits') else c.CONTRACT
                if arm == 'transfer-schema':
                    rule = dict(rule=t.RULE, tools=t.TOOLS)
                self.assertEqual(head['contract'], rule)
                for case, row in zip(cases, rows, strict=True):
                    self.assertEqual(row['key'], case.key)
                    run = row['run']
                    self.assertTrue(run['completed'])
                    self.assertIn(run['ids'][-1], t.STOP)
                    self.assertLessEqual(len(run['ids']), 64)
                    self.assertIsNone(run['seed'])
                    grade = t.score if arm == 'transfer-schema' else c.grade
                    self.assertEqual(grade(case, row['text'], run['completed']), row['grade'])

    def test_prefix_replay(self):
        for arm, warm in [('tools', 'warm-tools'), ('compact-calls', 'warm-compact'),
                          ('clarified', 'warm-clarified')]:
            data = json.loads((FOLDER/(warm+'.json')).read_bytes())
            raw = (FOLDER/(arm+'.jsonl')).read_bytes()
            self.assertEqual(data['cold_sha256'], sha(raw))
            self.assertFalse(data['console_qualified'])
            self.assertEqual(data['arm'], arm)
            _, *rows = map(json.loads, raw.splitlines())
            batch = data['warm']
            self.assertEqual(batch['prefix'], batch['shared']//64*64)
            self.assertEqual(batch['reused_positions'], batch['prefix']*(len(rows)-1))
            self.assertEqual(batch['prompt_positions'] + batch['reused_positions'],
                             sum(r['run']['prompt'] for r in rows))
            self.assertEqual(batch['passed'], sum(r['grade'] == 'pass' for r in rows))
            total = batch['prefix_expert_bytes']
            for row, query in zip(rows, batch['queries'], strict=True):
                for key in ('ids', 'scores_sha256', 'prompt_sha256'):
                    self.assertEqual(query[key], row['run'][key])
                self.assertEqual(query['name'], row['key'])
                self.assertEqual(query['grade'], row['grade'])
                total += query['prompt_bytes'] + query['decode_bytes']
            self.assertEqual(batch['expert_bytes'], total)

    @unittest.skipUnless(os.getenv('PUPS_IMPACT_SOURCE'), 'needs pinned tokenizer and template')
    def test_rendered_transcripts(self):
        source = Path(os.environ['PUPS_IMPACT_SOURCE'])
        encode, tok = c.render(source)
        for arm in (*ARMS, 'tools'):
            head, *rows = map(json.loads, (FOLDER/(arm+'.jsonl')).read_text().splitlines())
            cases = fixtures(arm)
            if arm in ('tools', 'transfer-schema'):
                schema, _ = t.prompts(source)
            for case, row in zip(cases, rows, strict=True):
                ids = schema(case) if arm in ('tools', 'transfer-schema') else encode(head['contract'] + case.question)
                self.assertEqual(procedure.fingerprint(ids), row['run']['prompt_sha256'])
                self.assertEqual(len(ids), row['run']['prompt'])
                text = tok.decode(row['run']['ids'][:-1], skip_special_tokens=False)
                self.assertEqual(text, row['text'])
