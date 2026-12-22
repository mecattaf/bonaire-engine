# SPDX-License-Identifier: GPL-3.0-only
import unittest

from references.loyal_memory import harness_chain as h


def call(name, **args):
    fields = '\n'.join(f'<parameter={key}>\n{value}\n</parameter>' for key,value in args.items())
    return f'<tool_call>\n<function={name}>\n{fields}\n</function>\n</tool_call>'


class ChainTest(unittest.TestCase):
    def test_strict_evidence(self):
        for p in h.PROJECTS:
            if p.decline:
                self.assertEqual(h.advance(p,0,'NO_CALL'),('pass',None))
                self.assertEqual(h.advance(p,0,call('read',file_path='a'))[0],'extra_call')
                continue
            self.assertNotEqual(h.advance(p,0,h.expected(p))[0],'pass')
            self.assertIsNone(h.advance(p,0,call('grep',pattern=p.marker,path='wrong'))[1])
            grade, tool = h.advance(p,0,call('grep',pattern=p.marker,path=p.scope))
            self.assertEqual(grade,'grep')
            if len(p.matches) == 1:
                path,line,code = p.matches[0]
                self.assertNotIn(code,h.start(p)+tool[2])
                self.assertNotEqual(h.advance(p,1,h.expected(p))[0],'pass')
                for first, count in ((line,1),(line+2,1),(line,4)):
                    self.assertEqual(h.advance(p,1,call('read',file_path=path,offset=first,limit=count)),
                                     ('read_range',None))
                for first,count in ((line+1,1),(line,2),(line-1,3)):
                    grade, tool = h.advance(p,1,call('read',file_path=path,offset=first,limit=count))
                    self.assertEqual(grade,'read')
                    self.assertIn(f'{line+1}: {code}',tool[2])
                self.assertEqual(h.advance(p,2,h.expected(p)),('pass',None))
            else:
                self.assertEqual(h.advance(p,1,h.expected(p)),('pass',None))

    def test_twins_only_diverge_after_read(self):
        a,b = h.PROJECTS[:2]
        self.assertEqual(h.start(a),h.start(b))
        search = call('grep',pattern=a.marker,path=a.scope)
        self.assertEqual(h.advance(a,0,search),h.advance(b,0,search))
        self.assertEqual(h.advance(a,2,h.expected(b)),('answer',None))
        self.assertEqual(h.advance(b,2,h.expected(a)),('answer',None))

    def test_socket_and_turn_limit(self):
        p = h.PROJECTS[0]
        path,line,_ = p.matches[0]
        oracle = [call('grep',pattern=p.marker,path=p.scope),
                  call('read',file_path=path,offset=line+1,limit=1),h.expected(p)]
        class Tokenizer:
            def decode(self, ids, skip_special_tokens):
                return oracle[ids[0]]
        def encode(messages):
            return [len(messages)//2]
        run = h.play(p,encode,Tokenizer(),lambda ids: (ids+[248046],{}))
        self.assertEqual([x['grade'] for x in run['turns']],['grep','read','pass'])
        cut = h.play(p,encode,Tokenizer(),lambda ids: ([0]*64,{}))
        self.assertEqual((len(cut['turns']),cut['grade']),(1,'truncated'))
