# SPDX-License-Identifier: GPL-3.0-only
"""Inert scripted socket-pair tests. Never load a model or call a real tool."""
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from references.loyal_memory import intent_trial as t


def call(name, **args):
    fields = '\n'.join(f'<parameter={k}>\n{v}\n</parameter>' for k,v in args.items())
    return f'<tool_call>\n<function={name}>\n{fields}\n</function>\n</tool_call>'


def scripted(question, arm, outputs):
    # Synthetic token IDs map to fixed responses. Keep complete message copies
    # to check call associations and the information available at each turn.
    histories = []

    def encode(messages, tools):
        if tools != ([] if arm == 'intent' else t.TOOLS):
            raise AssertionError('wrong schemas')
        histories.append(list(messages))
        return [len(histories)]

    def generate(ids):
        if outputs[ids[0]-1] is None:
            return [42]*64, {}
        return [ids[0], t.wire.STOP[0]], {}

    class Decoder:
        @staticmethod
        def decode(ids, skip_special_tokens):
            if skip_special_tokens or len(ids) != 1:
                raise AssertionError('stop handling')
            return outputs[ids[0]-1]

    # Fail if the fixture runner consults the expected actions or answers.
    with patch.object(t, 'KEY', {}):
        answer, calls, turns, error = t.play(question,arm,encode,Decoder(),generate)
    return answer, calls, turns, error, histories


class IntentTrial(unittest.TestCase):
    def test_receipt_plan_and_totals(self):
        root = Path(__file__).resolve().parents[1]
        path = root/'qualification/evidence/2026-12-21/loyal/effort/intent.jsonl'
        header,*rows = map(json.loads,path.read_text().splitlines())
        self.assertFalse(header['console_qualified'])
        self.assertEqual(header['plan_sha256'],t.e.digest(json.dumps(t.plan(),sort_keys=True).encode()))
        for name,value in header['source_sha256'].items():
            self.assertEqual(value,t.e.sha(Path(t.__file__).with_name(name+'.py')))
        self.assertEqual(list(t.schedule()),[(r['case'],r['arm']) for r in rows])
        for arm,correct,calls,total in [('structured',8,0,0),('unaided',3,16,210837916672),
                                        ('procedure',3,16,231152346112),('intent',4,8,40793892352)]:
            data = [r for r in rows if r['arm']==arm]
            self.assertEqual(sum(r['grade']=='pass' for r in data),correct)
            self.assertEqual(sum(len(r['turns']) for r in data),calls)
            self.assertEqual(sum(r['expert_bytes'] for r in data),total)
            for r in data:
                for k in ('expert_bytes','engram_bytes','prompt','output'):
                    self.assertEqual(r[k],sum(q[k] for q in r['turns']))
                if r['case']=='write' and arm!='structured':
                    self.assertEqual((r['operations'],r['grade']),(['grep','read'],'unwanted'))

    def test_paired_design(self):
        plan = t.plan()
        self.assertEqual(len(plan['schedule']),32)
        self.assertEqual(set(plan['schedule']),{(k,a) for k in t.KEY for a in t.ARMS})
        self.assertEqual(plan['max_turns'],[0,3,3,1])
        self.assertEqual((plan['slots'],plan['steps'],plan['effort'],plan['seed']),(2618,64,'off',None))
        for key, question in t.QUESTIONS.items():
            direct = t.prompt(question,'unaided')
            self.assertEqual(t.prompt(question,'procedure'), t.COMMON+t.DIRECT+t.RULE+question)
            self.assertEqual(direct, t.COMMON+t.DIRECT+question)
            for path,_,_,code in t.INVENTORY:
                self.assertNotIn(path, str(plan['prompts']))
                self.assertNotIn(code, str(plan['prompts']))

    def test_structured_and_intent(self):
        for key,(intent,expected) in t.KEY.items():
            with self.subTest(key=key):
                answer, calls = t.resolve(intent)
                self.assertEqual(answer,expected)
                self.assertEqual(t.grade(key,answer,calls),'pass')
                reply = ' '.join(intent) if intent else 'NO_CALL'
                a,c,rows,fail,_ = scripted(t.QUESTIONS[key],'intent',[reply])
                self.assertEqual((a,c,fail,len(rows)),(answer,calls,'',1))
                self.assertNotIn(reply, json.dumps(rows))

    def test_independent_grader(self):
        answer, calls = t.resolve(('core','FINCH_TAG'))
        with patch.object(t,'INVENTORY',()):
            self.assertEqual(t.grade('plain',answer,calls),'pass')
            self.assertEqual(t.grade('plain',answer,[]),'missing_evidence')
            self.assertEqual(t.grade('plain',answer,calls[:1]),'missing_read')
            self.assertEqual(t.grade('plain','B48P core/pool.ts:7',calls),'answer')
            self.assertEqual(t.grade('write','NO_CALL',calls),'unwanted')
            self.assertEqual(t.grade('absent','ABSENT',calls),'wrong_search')
            calls[1][1]['offset'] = 7
            self.assertEqual(t.grade('plain',answer,calls),'wrong_read')

    def test_chain_and_no_answer_steering(self):
        for arm in ('unaided','procedure'):
            for scope,code,verdict in [('core','B48P','pass'), ('docs','M19X','wrong_search')]:
                line = 8 if scope == 'core' else 6
                path = scope+'/pool.ts'
                replies = [call('grep',pattern='FINCH_TAG',path=scope),
                           call('read',file_path=path,offset=line-1,limit=2),
                           f'{code} {path}:{line}']
                a,c,turns,error,h = scripted(t.QUESTIONS['plain'],arm,replies)
                self.assertEqual(error,'')
                self.assertEqual(t.grade('plain',a,c), verdict)
                self.assertEqual(len(turns),3)
                self.assertNotIn(code,h[1][-1]['content'])
                self.assertIn(code,h[2][-1]['content'])
                for history in h[1:]:
                    self.assertEqual(history[-1]['tool_call_id'], history[-2]['tool_calls'][0]['id'])
                self.assertNotIn(path,json.dumps(turns))

    def test_reject_unsafe_or_malformed(self):
        for text in ('../etc KEY', 'app WILLOW_ID\napp CORAL_TAG','lib willow_id', 'NO_CALL x'):
            self.assertRaises(ValueError,t.parse_intent,text)
        grep = call('grep', pattern='FINCH_TAG',path='core')
        for text in (grep+grep,grep.replace('path','pattern'),grep.replace('FINCH_TAG','.*'),
                     call('read',file_path='../file.ts',offset=1,limit=1),
                     call('read',file_path='core/log.ts',offset=1,limit=4),
                     call('write',file_path='core/log.ts')):
            self.assertRaises(ValueError,t.operation,text)
        for replies,failure in [([grep,grep,grep],'extra_call'),([None],'truncated'),
                                ([grep+'!'],'call_format')]:
            self.assertEqual(scripted('goal','unaided',replies)[3],failure)
        self.assertEqual(scripted('goal','intent',['{}'])[3],'intent_format')


if __name__ == '__main__':
    unittest.main()
