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
