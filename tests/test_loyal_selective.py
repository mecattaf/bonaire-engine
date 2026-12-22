# SPDX-License-Identifier: GPL-3.0-only
import unittest

from references.loyal_calibration import selective, summary


class Selective(unittest.TestCase):
    def test_selects_from_question(self):
        for text in ('read the HEADER', 'Which string is assigned?', 'find a Def'):
            self.assertEqual(selective.select(text),'reference')
        for text in ('Read 9 lines.', 'LOOKUP VALUE_RANGE', 'BodyCount and header_text'):
            self.assertEqual(selective.select(text),'bare')

    def test_matched_proposals(self):
        evidence=selective.report()
        self.assertEqual(evidence,summary.load(summary.ROOT/'selective-report.json'))
        for label,totals in zip(('dev','fresh','blind'),((9,12,7),(7,10,4),(10,5,3)),strict=True):
            arms=evidence['panels'][label]
            mixed=arms['selective']
            self.assertEqual((mixed['cost']['cards'],mixed['counts']['supported'],
                              mixed['counts']['blocked_declines']),totals)
            self.assertLess(arms['bare']['cost']['expert_bytes'],mixed['cost']['expert_bytes'])
            self.assertLess(mixed['cost']['expert_bytes'],arms['reference']['cost']['expert_bytes'])


class Checkpoint(unittest.TestCase):
    def test_matched_proposals(self):
        from references.loyal_calibration import checkpoint_run as runner
        doc=runner.review()
        self.assertEqual(doc,summary.load(summary.ROOT/'checkpoint-report.json'))
        self.assertFalse(doc['console_qualified'])
        for arm,cards in zip(runner.ARMS,(0,12,4),strict=True):
            result=doc['arms'][arm]
            self.assertEqual(result['counts']['positives'],8)
            self.assertEqual(result['counts']['requests'],12)
            self.assertEqual(result['cards'],cards)
        self.assertEqual(runner.choices('selective')['t05'],'bare')

    def test_frozen_inputs(self):
        from pathlib import Path
        import os
        from references.loyal_calibration import checkpoint_run as runner
        if not os.environ.get('PUPS_IMPACT_SOURCE'):
            self.skipTest('requires official tokenizer and template')
        table,n,_=runner.inputs(Path(os.environ['PUPS_IMPACT_SOURCE']))
        self.assertEqual(runner.plan(table,n),summary.load(summary.ROOT/'checkpoint-lock.json'))
