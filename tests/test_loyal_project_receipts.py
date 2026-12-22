# SPDX-License-Identifier: GPL-3.0-only
import json
import unittest

from references.loyal_calibration import nested, summary
from engines.loyal.pups import verify_lab


def load(key):
    return summary.load(summary.ROOT/(key+'.json'))


class Projects(unittest.TestCase):
    def test_aggregate(self):
        doc=summary.report()
        self.assertEqual(doc,load('calibration-summary'))
        for report in ['calibration-regrade','agreement']:
            receipt=load(report)
            self.assertFalse(receipt['console_qualified'])
            self.assertEqual(doc['receipts_sha256'],receipt.get('regrade',receipt)['receipts_sha256'])
        self.assertEqual(load('calibration-regrade')['presentations'],252)
        for tag in ('fresh','dev'):
            panel=doc['panels'][tag]
            controls=load('agreement')['panels'][tag]['policies']
            src=panel['compact']['arms']['reference']
            for name,r in controls.items():
                self.assertEqual(r['counts']['exact']+r['counts']['wrong']+r['counts']['withheld'],
                                 src['total']['requests'])
                self.assertTrue(set(r['ids']['exact'])<=set(controls['source']['ids']['exact']))
                self.assertTrue(set(r['ids']['wrong'])<=set(controls['source']['ids']['wrong']))
                for k,ids in r['ids'].items():
                    self.assertEqual(len(ids),r['counts'][k])
            self.assertEqual(controls['source']['counts']['exact'],src['total']['supported'])
            self.assertEqual(controls['source']['counts']['wrong'],src['total']['wrong_in_scope'])
            self.assertEqual(controls['source']['expert_bytes'],src['cost']['expert_bytes'])

    def test_tags(self):
        for arm in summary.panel.ARMS:
            matches=guesses=0
            for i in (0,1):
                key=f'panel-{arm}-{i}'
                base=load(key)
                doc=load(key+'-tags')
                self.assertFalse(doc['console_qualified'])
                self.assertEqual(doc['binary'],verify_lab.BINARY)
                self.assertEqual(doc['chunk_order_sha256'],base['prefix_rank_sha256'])
                self.assertEqual((doc['slots'],doc['prefix'],doc['mode']),(2048,448,1))
                for a,b in zip(doc['jobs'],base['jobs'],strict=True):
                    self.assertEqual(a['ranks_sha256'],b['rank_sha256'])
                    for k in ('output','case','grade','scores_sha256','prompt_sha256'):
                        self.assertEqual(a[k],b[k])
                    matches+=a['matches']
                    guesses+=a['offered']
            self.assertEqual((matches,guesses),(62,62))

    def test_nested(self):
        replay=load('project-replay')
        budget=load('project-budget')
        for d in (replay,budget):
            self.assertFalse(d['console_qualified'])
            self.assertEqual(d['arm'],'reference')
            self.assertEqual(len(d['pairs']),4)
        for record,cost in zip(replay['pairs'],budget['pairs'],strict=True):
            f,p=record['format'],record['part']
            self.assertEqual((cost['format'],cost['part']),(f,p))
            source=('panel' if f=='native' else 'dev-compact')+f'-reference-{p}'
            ref=load(source)
            src=summary.ROOT/(source+'.json')
            a,b=(load(f'projects-{f}-reference-{p}-{name}') for name in ('serial','nested'))
            for doc,kind,pin in [(a,'serial',verify_lab.JOINT),(b,'nested',nested.PIN)]:
                self.assertEqual(doc['source_sha256'],nested.sha(src))
                self.assertEqual((doc['binary'],doc['slots'],doc['mode']),(pin,1920,int(f=='native')))
                self.assertFalse(doc['console_qualified'])
                self.assertEqual(doc['totals'],nested.totals(doc,kind=='nested'))
                original=summary.ROOT/f'projects-{f}-reference-{p}-{kind}.json'
                anchor=record[kind]
                self.assertEqual(anchor['receipt_sha256'],nested.sha(original))
                self.assertEqual(anchor['fills'],doc['totals']['fills'])
                self.assertEqual(anchor['native_order_checked'],kind=='nested')
                self.assertEqual(cost[kind]['matched']['fills'],anchor['fills'])
                self.assertEqual(cost[kind]['maximum']['slots'],
                                 (nested.AVAILABLE-3440*nested.MIB-doc['extra'])//nested.SLOT)
            self.assertEqual(a['prefix_ranks_sha256'],b['prefix_ranks_sha256'])
            self.assertEqual(b['misses_sha256'],record['nested']['u32_misses_sha256'])
            self.assertEqual(b['extra']-a['extra'],296*nested.MIB)
            self.assertEqual(len(b['groups']),3)
            for x,y,z in zip(a['jobs'],b['jobs'],ref['jobs'],strict=True):
                for key in ('output','prompt','case','prompt_sha256','scores_sha256'):
                    self.assertEqual((x[key],y[key]),(z[key],z[key]))
                for key in ('canonical_sha256','rejected_blocks','executed','rewound','stop','matches'):
                    self.assertEqual(x[key],y[key])
                self.assertEqual(x['ranks_sha256'],z['rank_sha256'])

    def test_maximum(self):
        lock=summary.ROOT/'project-budget.json'
        digest=nested.sha(lock)
        for pair in summary.load(lock)['pairs']:
            for schedule in ('serial','nested'):
                key=f"projects-{pair['format']}-reference-{pair['part']}-{schedule}"
                control=load(key)
                candidate=load('capacity-'+key)
                self.assertEqual(candidate['budget_sha256'],digest)
                nested.check_capacity(candidate,control,pair[schedule]['maximum'])
