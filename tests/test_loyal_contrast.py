# SPDX-License-Identifier: GPL-3.0-only
from dataclasses import asdict
import os
from pathlib import Path
import unittest

from references.loyal_calibration import contrast as c, panel, summary


def load(key):
    return summary.load(summary.ROOT/(key+'.json'))


class Contrast(unittest.TestCase):
    @unittest.skipUnless(os.environ.get('PUPS_IMPACT_SOURCE'),'requires official tokenizer and template')
    def test_rendered_inputs(self):
        self.assertEqual(c.locks(Path(os.environ['PUPS_IMPACT_SOURCE'])),load('contrast-lock'))

    def test_follow_up(self):
        locks=load('contrast-lock')
        self.assertEqual(panel.digest(locks),c.LOCK)
        report=load('contrast-report')
        self.assertFalse(report['console_qualified'])
        self.assertEqual(report['plan_sha256'],c.LOCK)
        self.assertEqual(set(locks),set(c.STUDIES))
        studies=report['studies']
        self.assertEqual(len(studies),6)
        for label,experiment in studies.items():
            name,fmt,arm=label.split('-') if '-' in label else (label,'compact','reference')
            data,rule=c.design(name)
            lock=locks[name]
            self.assertEqual(lock['cases_sha256'],panel.digest([asdict(q) for q in data.CASES]))
            self.assertEqual(lock['keys_sha256'],panel.digest([asdict(data.KEYS[q.key]) for q in data.CASES]))
            self.assertEqual(lock['rule_sha256'],c.compact.e.digest(rule.encode()))
            spec=lock['inputs'][fmt+'-'+arm]
            n=spec['prefix']
            inputs=[]
            rows={}
            expert=predictions=0
            prefixes=set()
            for part in (0,1):
                doc=load(f'{name}-{fmt}-{arm}-{part}')
                self.assertFalse(doc['console_qualified'])
                self.assertEqual((doc['panel'],doc['format'],doc['arm'],doc['part']),(name,fmt,arm,part))
                self.assertEqual((doc['shared'],doc['plan'],doc['binary']),(n,panel.digest(lock),lock['binary']))
                self.assertEqual(doc['slots'],panel.plan()['slots'])
                self.assertEqual(len(doc['jobs']),9)
                prefixes.add(doc['prefix_rank_sha256'])
                total=doc['prefix_expert_bytes']
                for i,row in enumerate(doc['jobs'],part*9):
                    key=data.CASES[i].key
                    self.assertEqual(row['case'],key)
                    self.assertEqual(row['group'],data.KEYS[key].group)
                    self.assertEqual(row['prompt'],spec['lengths'][i])
                    inputs.append(row['prompt_sha256'])
                    hidden=row['group']=='needs_source' and arm!='reference'
                    rows[key]=summary.outcome(row,hidden,fmt)
                    total+=row['prompt_bytes']+row['decode_bytes']
                    self.assertEqual(total,row['total_bytes'])
                    predictions+=row['output']
                self.assertEqual(total,doc['expert_bytes'])
                expert+=total
            self.assertEqual(len(prefixes),1)
            self.assertEqual(panel.digest(inputs),spec['ordered_sha256'])
            self.assertEqual(experiment['outcomes'],rows)
            self.assertEqual(experiment['counts'],summary.counts(data,rows,arm))
            self.assertEqual(experiment['cost'],dict(expert_bytes=expert,predictions=predictions,
                             prompt_positions=sum(spec['lengths'])-16*n,prefix=n))
        original=summary.report()['panels']['fresh']['compact']['arms']['reference']['outcomes']
        for name in ('revised','amended'):
            self.assertEqual(report['comparisons'][name],
                             summary.compare(c.fresh,original,studies[name]['outcomes']))
        self.assertEqual(report['comparisons']['blind'],summary.compare(c.design('blind')[0],
                         studies['blind']['outcomes'],studies['contrast']['outcomes']))
