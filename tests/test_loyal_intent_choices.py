# SPDX-License-Identifier: GPL-3.0-only
"""Inert inputs for the one-position intent selector. No model or tools."""
import json
import unittest
from unittest.mock import patch

from references.loyal_memory import intent_choices as t


class MenuTests(unittest.TestCase):
    def test_inventory(self):
        self.assertEqual((len(t.QUESTIONS),len(t.HELD)), (8,12))
        self.assertTrue(t.QUESTIONS.keys().isdisjoint(t.HELD))
        self.assertEqual(t.QUESTIONS.keys() | t.HELD.keys(), t.MENUS.keys())
        self.assertEqual(t.MENUS.keys(), t.LABELS.keys())
        self.assertEqual(set(map(len,t.MENUS.values())), {2,3,4})
        for name,menu in t.MENUS.items():
            approved = t.approved(menu)
            self.assertIn(t.LABELS[name], menu)
            self.assertEqual(approved | {t.NONE}, set(menu))
            self.assertFalse(t.eligible(t.NONE, menu, approved))
            for j,h in enumerate(menu):
                self.assertEqual(t.rotate(menu)[(j+1)%len(menu)], h)
        for menu in [('p74',), ('p74',t.NONE,'p74'), ('p74','p26'), (t.NONE,'unknown'),
                     ('p74','p26','p35','p53',t.NONE)]:
            with self.assertRaises(ValueError):
                t.approved(menu)

    def test_blind_render(self):
        captured = []
        def encode(messages,tools):
            self.assertEqual(tools, [])
            self.assertEqual([m['role'] for m in messages], ['user'])
            captured.append(messages[0]['content'])
            return [len(captured)]
        def generate(raw):
            self.assertEqual(raw,t.wire.packed([len(captured)]))
            return dict(token=32,letter_logits=[2,1,0,0])
        with patch.object(t,'LABELS',{}):
            for name,q in {**t.QUESTIONS,**t.HELD}.items():
                menu = t.MENUS[name]
                rows = t.paired(q,menu,encode,generate)
                self.assertEqual([r['order'] for r in rows], [menu,t.rotate(menu)])
                self.assertNotEqual(rows[0]['prompt_sha256'],rows[1]['prompt_sha256'])
                for text,row in zip(captured[-2:],rows):
                    self.assertTrue(text.startswith(t.RULE+'\n'+q+'\n'))
                    self.assertTrue(all(h not in text for h in t.READS))
                    self.assertEqual(text.splitlines()[2:],
                        [f'{letter}. {t.READS.get(h,t.NONE)}' for letter,h in zip(t.LETTERS,row['order'])])
        self.assertEqual(len(captured),40)


class DecisionTests(unittest.TestCase):
    def test_two_choices_no_hidden_logits_or_tie_breaks(self):
        menu = t.MENUS['write']
        self.assertEqual(t.choose(menu,35,[1,0,5,6]),dict(literal=None,forced=t.NONE,tie=False))
        self.assertEqual(t.choose(menu,32,[1,1,5,6]),dict(literal=t.NONE,forced=None,tie=True))
        for token,logits in [(True,[1]*4),(t.wire.VOCAB,[1]*4),(32,[1]*3),(32,[1,2,3,float('nan')])]:
            with self.assertRaises(ValueError):
                t.choose(menu,token,logits)

    def test_stale_scope_is_approved_but_wrong(self):
        menu = t.MENUS['scope']
        rows = [t.choose(menu,35,[0,1,2,3]), t.choose(t.rotate(menu),32,[3,2,1,0])]
        for mode in ('literal','forced'):
            for revoke in (False,True):
                live = t.approved(menu) - ({'p81'} if revoke else set())
                verdict = t.evaluate(rows,menu,live,'p16',mode)
                self.assertTrue(verdict['stable'])
                self.assertEqual(verdict['handle'],'p81')
                self.assertEqual(verdict['host_eligible'],not revoke)
                self.assertEqual(verdict['paired'],'wrong_lookup')

    def test_same_letter_fails_rotation(self):
        menu = t.MENUS['write']
        rows = [t.choose(menu,32,[1,0,0,0]),t.choose(t.rotate(menu),32,[1,0,0,0])]
        self.assertEqual(t.evaluate(rows,menu,t.approved(menu),t.NONE,'literal'),
            dict(first='correct_decline',rotated='unwanted',paired='disagree',
                 handle=None,stable=False,host_eligible=False))
        self.assertEqual(t.grade(t.NONE,'p53'),'missed')

    def test_invalid_is_never_an_explicit_decline(self):
        menu = t.MENUS['write']
        rows = [t.choose(menu,99,[1,0,0,0]),t.choose(t.rotate(menu),99,[0,1,0,0])]
        for mode,result in [('literal','invalid'), ('forced','correct_decline')]:
            verdict = t.evaluate(rows,menu,t.approved(menu),t.NONE,mode)
            self.assertEqual(verdict['paired'],result)
            self.assertFalse(verdict['host_eligible'])

    def test_receipt_and_costs(self):
        meta = dict(scope='Strix lab, synthetic telemetry',slots=2618,context=16384,chunk=64,policy=2,load_ms=2)
        event = dict(console_qualified=False,positions=2,top5=[32,33,1,2,3],logits=[8,7,6,5,4],
                     expert_bytes_total=31,engram_bytes_total=41,peak_kib=100,step_ms=1)
        lines = list(map(json.dumps,[meta,dict(letter_logits=[8,7,1,0]),dict(scores_sha256='e'*64),event]))
        raw = '\n'.join(lines).encode()
        def generate(ids):
            return t.parse(raw,len(ids)//4)
        row, = t.split('design',{'write':t.QUESTIONS['write']},lambda messages,tools:[1,2],generate)
        self.assertEqual((row['expert_bytes'],row['engram_bytes'],row['prompt'],row['output']),
                         (62,82,4,2))
        self.assertEqual(row['forced']['paired'],'disagree')
        for bad,count in [(raw,3),('\n'.join(lines[:-1]),2),(raw.replace(b'2618',b'2560'),2),
                          (raw.replace(b'e'*64,b'bad'),2)]:
            with self.assertRaises(ValueError):
                t.parse(bad,count)


if __name__ == '__main__':
    unittest.main()
