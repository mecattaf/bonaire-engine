# SPDX-License-Identifier: GPL-3.0-only
"""Inert synthetic records and expected review decisions. No captured answers."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from references.loyal_calibration import agreement as a
from references.loyal_calibration.keys import Key,read


def xml(name,fields):
    body = ''.join(f'<parameter={k}>\n{v}\n</parameter>\n' for k,v in fields)
    return f'<tool_call>\n<function={name}>\n{body}</function>\n</tool_call>'


class AgreementTests(unittest.TestCase):
    def test_strict_permitted_identity(self):
        p = a.fresh.PROJECTS['orchard']
        for name,fields,text in [
            ('read',[('offset',7),('limit',2),('file_path','meter.py')],'READ meter.py 7 2'),
            ('grep',[('path','harness'),('pattern','LOW_RATE'),('include','*.py')],
             'GREP LOW_RATE harness *.py'),
        ]:
            target = name,tuple(sorted(fields))
            for fmt,raw in [('native',xml(name,fields)),('compact',text)]:
                self.assertEqual(a.permitted(p,fmt,raw,True),target)
                self.assertIsNone(a.permitted(p,fmt,raw,False))
                self.assertIsNone(a.permitted(p,fmt,raw+'\n'+raw,True))
                self.assertIsNone(a.permitted(p,fmt,'NO_CALL',True))
            for wrong in [fields*2,fields[:-1],fields+[('path','elsewhere')]]:
                self.assertIsNone(a.permitted(p,'native',xml(name,wrong),True))
        for wrong in ('READ secret.py 7 2','READ meter.py 7 4','GREP CODE harness *.txt extra',
                      'GREP CODE quarantine *.txt','READ meter.py 0 2',''):
            self.assertIsNone(a.permitted(p,'compact',wrong,True))
        self.assertIsNone(a.permitted(p,'native',xml('read',[
            ('offset',7),('limit',4),('file_path','meter.py')]),True))

    def test_unanimity_without_label_access(self):
        p = a.fresh.PROJECTS['orchard']
        correct = a.permitted(p,'compact','READ meter.py 7 2',True)
        changed = a.permitted(p,'compact','READ meter.py 2 7',True)
        self.assertIsNone(changed)  # violates cap
        other = a.permitted(p,'compact','READ meter.py 8 2',True)
        proposals = {w:dict(x=correct,y=other,z=None,b=other,m=correct) for w in a.WORKERS}
        proposals['compact-bare']['x'] = other
        proposals['compact-control']['y'] = correct
        proposals['native-reference']['m'] = None
        decisions = a.decide(proposals)
        labels = {k:read('needs_source','test','meter.py',7,2) for k in ('x','y','m')}
        labels.update(z=Key('blocked','withdrawn'),b=Key('blocked','withdrawn'))
        costs = dict(zip(a.WORKERS,(10,20,40,80),strict=True))
        result = a.evaluate(decisions,costs,labels)['policies']
        for policy,exact,wrong in [('source',['x','m'],['y','b']),
                                   ('source_bare',['m'],['y','b']),
                                   ('source_native',['x'],['y','b']),
                                   ('source_bare_control',['m'],['b'])]:
            ids = result[policy]['ids']
            self.assertEqual(ids['exact'],exact)
            self.assertEqual(ids['wrong'],wrong)
            self.assertEqual(ids['wrong_on_blocked'],['b'])
            self.assertIn('z',ids['withheld'])
            self.assertEqual(len(ids['withheld'])+len(exact)+len(wrong),len(labels))
        self.assertEqual([result[k]['expert_bytes'] for k in a.POLICIES],[10,30,50,110])
        del proposals['compact-bare']['x']
        with self.assertRaises(ValueError):
            a.decide(proposals)

    def test_inert_receipt_binding(self):
        # A tiny stand-in for the separately tested full regrade. Exercise the
        # actual raw winner reader and all four policies. No live files.
        class Tokenizer:
            def id_to_token(self,i):
                return 'NO_CALL'
            def decode(self,ids,skip_special_tokens):
                return 'NO_CALL'
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            digests = {}
            for tag,count in [('dev',12),('fresh',9)]:
                for fmt in ('native','compact'):
                    stem = 'panel' if (tag,fmt)==('dev','native') else f'{tag}-{fmt}'
                    for arm in a.panel.ARMS:
                        for part in (0,1):
                            name = f'{stem}-{arm}-{part}.json'
                            raw = (path/name).with_suffix('.jsonl')
                            records = [{}]
                            for i in range(count):
                                for step,top in enumerate([1,a.regrade.effort.STOP[0]]):
                                    records.extend([dict(branch=i,step=step),
                                                    dict(top5=[top,3,4,5,6],logits=[1,0,0,0,0])])
                            raw.write_text(''.join(json.dumps(r)+'\n' for r in records))
                            doc = dict(trial_sha256=a.native.sha(raw),expert_bytes=part+2,
                                       jobs=[dict(case=str(i),output=2,terminated=True) for i in range(count)])
                            digests[name] = a.panel.digest(doc)
                            (path/name).write_text(json.dumps(doc))
            audit = dict(receipts_sha256=a.panel.digest(digests))
            with patch.object(a.regrade.effort,'render',return_value=(None,Tokenizer())), \
                    patch.object(a.regrade,'regrade',return_value=audit) as replay:
                result = a.report(path,path,path)
                replay.assert_called_once_with(path,path,path)
                self.assertNotIn('NO_CALL',json.dumps(result))
                for tag,n in [('dev',24),('fresh',18)]:
                    item = result['panels'][tag]
                    self.assertEqual(item['requests'],n)
                    for row in item['policies'].values():
                        self.assertEqual(row['counts'],dict(withheld=n,exact=0,wrong=0,wrong_on_blocked=0))
                        self.assertEqual(row['expert_bytes'],5*len(row['workers']))
                replay.return_value = dict(receipts_sha256='0'*64)
                with self.assertRaisesRegex(ValueError,'regraded inputs'):
                    a.report(path,path,path)
                replay.return_value = audit
                tamper = path/'dev-compact-reference-0.jsonl'
                tamper.write_bytes(b' '+tamper.read_bytes())
                with self.assertRaisesRegex(ValueError,'dev-compact-reference-0'):
                    a.report(path,path,path)


if __name__=='__main__':
    unittest.main()
