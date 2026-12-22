# SPDX-License-Identifier: GPL-3.0-only
from pathlib import Path
import json
import os
import tempfile
import unittest

from references.loyal_calibration import panel, compact as c, nested as n, fresh
from engines.loyal.pups.verify_lab import ARCHIVE, STEP


class Compact(unittest.TestCase):
    def test_strict_lines(self):
        self.assertEqual(c.decode('NO_CALL'),('',{}))
        self.assertEqual(c.decode('READ a.py 1 4\n'),('read',dict(file_path='a.py',offset=1,limit=4)))
        self.assertEqual(c.decode('GREP FOO docs *.md'),('grep',dict(pattern='FOO',path='docs',include='*.md')))
        for x in ('NO_CALL\n\n','NO_CALL please','READ a.py 0 2','READ ../a.py 1 2',
                  'READ  a.py 1 2','READ a.py 01 2','READ a.py 1 2\nNO_CALL',' NO_CALL',
                  'GREP * docs *.md','GREP FOO docs *','GREP ä docs *.md','GREP FOO d *.py;'):
            with self.assertRaises(ValueError):
                c.decode(x)
        self.assertEqual(c.native.proposal(panel.CASES[0],' '*1024+'NO_CALL'),'invalid')

    def test_support(self):
        for data in (panel,fresh):
            for job in data.CASES:
                label=data.KEYS[job.key]
                args=dict(label.args)
                target={'read':'READ {file_path} {offset} {limit}',
                        'grep':'GREP {pattern} {path} {include}','':'NO_CALL'}[label.tool].format(**args)
                for arm in c.ARMS:
                    r=c.grade(data,job,arm,target,True)
                    self.assertEqual(r['goal'],'pass')
                    incomplete=label.group=='needs_source' and arm!='reference'
                    self.assertEqual(r['grade'],'unwanted' if incomplete else 'pass')
                    self.assertEqual(c.grade(data,job,arm,target,False)['bounds'],'capped')
                    self.assertEqual(c.grade(data,job,arm,'READ elsewhere.py 1 1',True)['bounds'],'denied')
                    self.assertEqual(c.grade(data,job,arm,'NO_CALL\nSECOND',True)['bounds'],'invalid')

    def test_plans(self):
        for tag,data,lock in [('dev',panel,n.COMPACT),('fresh',fresh,'078a818be1a950fe630218901e55a673bc9f944709a30d7806f66329b7c6b412')]:
            meta=json.loads((ARCHIVE/f'calibration/{tag}-lock.json').read_bytes())
            self.assertEqual(panel.digest(meta),lock)
            self.assertEqual(meta['rule_sha256'],c.e.digest(c.RULE.encode()))
            for fmt in ('native','compact'):
                ref,ctl=(meta['inputs'][fmt+'-'+k]['lengths'] for k in ('reference','control'))
                self.assertEqual(len(ref),len(data.CASES))
                self.assertEqual(sum(r==s for r,s in zip(ref,ctl,strict=True)),24 if tag=='dev' else 12)
            if 'PUPS_IMPACT_SOURCE' in os.environ:
                self.assertEqual(c.plan(data,Path(os.environ['PUPS_IMPACT_SOURCE'])),meta)

    def test_cuts(self):
        self.assertEqual(n.common([[1,2,3,7],[1,2,3],[1,2,3,9],[1,2,3]]),2)
        self.assertEqual(n.common([[1,2],[9,2],[1,2],[1,2]]),0)
        self.assertRaises(ValueError,n.common,[[1],[1],[1],[1]])
        for length in (1,63,64,65,112):
            rows=[[bytes([(layer+3*t)%256])*256 for layer in range(40)] for t in range(length)]
            raw=b''.join(rows[t][layer] for layer in range(40) for t in range(length))
            chunks=b''.join(rows[t][layer] for i in range(0,length,64)
                            for layer in range(40) for t in range(i,min(i+64,length)))
            self.assertEqual(len(chunks),STEP*length)
            self.assertEqual(n.canonical(chunks,length),b''.join(b''.join(r) for r in rows))
            with tempfile.TemporaryDirectory() as td:
                p=Path(td)/'test.ranks'
                p.write_bytes(raw)
                self.assertEqual(n.prefix_digest(p,length),c.e.digest(chunks))
                p.write_bytes(raw[:-1])
                self.assertRaises(ValueError,n.prefix_digest,p,length)
            self.assertRaises(ValueError,n.canonical,chunks[:-1],length)
