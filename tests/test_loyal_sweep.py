# SPDX-License-Identifier: GPL-3.0-only
from pathlib import Path
import json
import unittest

from engines.loyal.storage import sweep_lab as lab
from engines.loyal.pups import long_group as g
from engines.loyal.pups.layer_lab import sha, SLOT, MIB, AVAILABLE
from engines.loyal.pups.verify_lab import ARCHIVE


def read(name):
    return json.loads((ARCHIVE/'morning'/f'{name}.json').read_bytes())


class Sweep(unittest.TestCase):
    def test_packets(self):
        d=read('sweep')
        self.assertEqual(d['reference_sha256'],sha(lab.REFERENCE))
        self.assertEqual(d['binary'],lab.PIN)
        self.assertFalse(d['console_qualified'])
        self.assertEqual(d['refusals'],dict(unchanged_history=True,poisoned=True,zeroed=True,reads=8))
        self.assertEqual([(t['n'],t['width'],t['feedback']) for t in d['boundaries']],
                         [(1,128,1),(65,128,1),(129,128,1),(16384,16384,0)])
        _,*original=map(json.loads,lab.REFERENCE.read_bytes().splitlines())
        self.assertEqual(len(original),7)
        for t,ref in zip(d['traces'],original,strict=True):
            for key in ('prompt','kind','trial_sha256','feedback','input_sha256'):
                self.assertEqual(t[key],ref[key])
            baseline,=(q for q in ref['results'] if q['sets']==2048)
            rows=t['results']
            for k in ('feedback_pages','prompt_pages'):
                self.assertEqual(rows[0][k],baseline[k])
            n=t['prompt']
            self.assertEqual([r['width'] for r in rows],sorted({min(n,x) for x in (64,512,2048,8192,n)}))
            for r in rows:
                self.assertEqual(r['packets_sha256'],baseline['packets_sha256'])
                extra=0 if r['width']==64 else r['width']*708
                self.assertEqual(r['transient_payload'],extra)
                self.assertEqual(r['slot_equivalent'],(extra+SLOT-1)//SLOT)
                self.assertLessEqual(extra+MIB,g.gather_charge(n))
                self.assertTrue(0<r['prompt_pages']<=16*n)
                self.assertTrue(0<=r['feedback_pages']<=16*t['feedback'])
            self.assertEqual(rows[-1]['prompt_pages'],min(r['prompt_pages'] for r in rows))
        first=d['traces'][0]['results']
        self.assertEqual({r['prompt_pages']+r['feedback_pages'] for r in first},{5000})
        self.assertEqual(sum(r['results'][-1]['prompt_pages'] for r in d['traces']),273229)

    def test_jaguar(self):
        for name in ('sweep','gather'):
            doc=read(name+'-audit')
            self.assertTrue(doc['passed'])
            binary,=doc['binaries']
            self.assertEqual(binary['binary'],'test-'+name)
            self.assertTrue(binary['passed'])
            self.assertEqual(binary['forbidden'],[])

    def test_graph(self):
        for n in (443,4096,16320):
            graph=read(f'gather-{n}')
            doc=read('sweep')
            t,=(t for t in doc['traces'] if t['prompt']==n)
            final=t['results'][-1]
            self.assertEqual(graph['storage_sha256'],sha(ARCHIVE/'morning/sweep.json'))
            self.assertEqual(graph['prompt_pages'],final['prompt_pages'])
            self.assertEqual(graph['engram_bytes'],4096*(final['prompt_pages']+final['feedback_pages']))
            self.assertEqual(graph['predictions'],t['feedback']+1)
            self.assertEqual(graph['binary'],g.GATHER)
            self.assertFalse(graph['console_qualified'])
            ref=ARCHIVE/f'layer/checked-{n}.json'
            self.assertEqual(graph['source_sha256'],sha(ref))
            check=json.loads(ref.read_bytes())
            for key in ('scores_sha256','raw_ranks_sha256','prompt'):
                self.assertEqual(graph[key],check[key])
            grouped,=(r for r in check['results'] if r['group']==8)
            for key in ('slots','expert_bytes','batches','split_records'):
                self.assertEqual(graph[key],grouped[key])
            reserve=(3440+4+2*((n+63)//64)+104)*MIB+g.gather_charge(n)
            self.assertEqual(graph['charge_bytes'],reserve+graph['slots']*SLOT)
            self.assertLessEqual(max(graph['peak_kib']*1024+432*MIB,graph['charge_bytes']),AVAILABLE)
