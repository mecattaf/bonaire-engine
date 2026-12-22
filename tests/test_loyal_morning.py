# SPDX-License-Identifier: GPL-3.0-only
from io import BytesIO
import itertools
import json
import math
from pathlib import Path
import unittest

from engines.loyal.pups import crossover as c, fixed_group as fg, verify_lab as v, wave_lab as w
from engines.loyal.pups import release_check, reclaim_lab, wave_seam
from engines.loyal.pups.layer_lab import AVAILABLE, MIB, SLOT, sha


def read(key):
    return json.loads((v.ARCHIVE/'morning'/(key+'.json')).read_bytes())


class Experiments(unittest.TestCase):
    def test_orders(self):
        ref=v.ARCHIVE/'layer/check-443.json'
        layer,=(r for r in json.loads(ref.read_bytes())['results'] if r['name']=='layer')
        for design,arms in [('order','ABC'),('stage','BSX'),('optimized','CTZ')]:
            doc=read(design)
            self.assertFalse(doc['console_qualified'])
            self.assertEqual(doc['binaries'],{k:c.PINS[k] for k in arms})
            self.assertEqual(doc['scores_sha256'],layer['scores_sha256'])
            self.assertEqual(doc['source_sha256'],sha(ref))
            rows=doc['runs']
            self.assertEqual([(r['pair'],r['arm']) for r in rows],[(i,a) for i,a,_ in c.schedule(design)])
            self.assertEqual({tuple(r['arm'] for r in rows if r['pair']==i) for i in range(6)},
                             set(itertools.permutations(arms)))
            self.assertEqual(len({r['trial_sha256'] for r in rows}),18)
            for r in rows:
                self.assertEqual(r['slots'],2048)
                self.assertTrue(all(0<r[k]<math.inf for k in ('load_ms','prefill_ms','decode_ms')))
                self.assertEqual(r['extra_bytes'],MIB*(122 if r['arm'] in 'CTZ' else
                                                       0 if r['arm']=='A' else 18))
                self.assertLessEqual(3440*MIB+r['extra_bytes']+r['slots']*SLOT,AVAILABLE)
                if r['arm']!='A':
                    self.assertEqual(r['prompt_bytes'],7689*SLOT)
                    self.assertEqual(r['expert_bytes'],11013*SLOT)

    def test_tiles_and_audits(self):
        rows=list(map(json.loads,(v.ARCHIVE/'morning/tiles.jsonl').read_bytes().splitlines()))
        self.assertEqual(len(rows),14)
        self.assertEqual({(r['width'],r['batch']) for r in rows},
                         set(itertools.product([2048,512],[2,3,4,8,16,32,64])))
        for r in rows:
            self.assertEqual((r['samples'],r['trials'],len(r['us'])),(16,8,4))
            self.assertTrue(all(len(t)==8 and all(0<u<math.inf for u in t) for t in r['us']))
        for key in ('both','exchange','joint','nested','stage','verify','release','wave','tile',
                    'tiled','pups-group-trial','test-group-layer','test-group-memory','reclaim'):
            doc=read(key+'-audit')
            self.assertTrue(doc['passed'])
            binary,=doc['binaries']
            self.assertGreater(binary['decoded_instructions'],0)
            self.assertEqual(binary['forbidden'],[])

    def test_memory(self):
        self.assertRaises(ValueError,fg.reserve,16384)
        self.assertRaises(ValueError,fg.reserve,0)
        self.assertEqual(fg.reserve(64),3466*MIB)
        self.assertEqual(fg.reserve(65),3480*MIB)
        self.assertEqual(fg.reserve(16320),4058*MIB)
        for key in ('one','coding','443','4096','16320'):
            doc=read('fixed-group-'+key)
            self.assertFalse(doc['console_qualified'])
            self.assertTrue(doc['printed_top5_match'])
            self.assertEqual(doc['binaries'],fg.PINS)
            self.assertEqual(doc['reserve'],fg.reserve(doc['prompt']))
            self.assertEqual(doc['slots'],(AVAILABLE-doc['reserve'])//SLOT)
            self.assertLessEqual(432*MIB+1024*doc['peak_kib'],AVAILABLE)
            self.assertEqual((doc['prefill_fills']+doc['decode_fills'])*SLOT,doc['expert_bytes'])
        limits=read('fixed-group-limits')
        self.assertEqual(len(limits['refusals']),11)
        self.assertEqual([r['slots'] for r in limits['positive']],[512,512,513,4096,512,512])
        for r in limits['refusals']+read('refusals')['cases']:
            self.assertTrue(r['no_prediction'])
            self.assertIn(r['exit'],(2,3,40))
        trip=read('fixed-group-trip')
        self.assertEqual(trip['test_binary'],fg.TRIP)
        self.assertTrue(trip['no_prediction'])
        self.assertEqual((trip['exit'],trip['after_verified_batches']),(40,3))

    def test_growth(self):
        guard=read('reclaim-0')
        self.assertEqual(guard['binary'],reclaim_lab.PIN)
        self.assertFalse(guard['console_qualified'])
        self.assertEqual([(r['exit'],r['predictions']) for r in guard['cases']],
                         [(3,0),(3,0),(40,1),(40,1),(3,0),(3,0)])
        self.assertEqual([r['case'] for r in guard['cases'][-2:]],['16321+64','16384+1'])
        traces=json.loads((v.ARCHIVE/'residency/growth.json').read_bytes())['traces']
        self.assertEqual([t['prompt'] for t in traces],[443,4096,16320])
        for t in traces:
            doc=read('reclaim-'+str(t['prompt']))
            self.assertEqual(doc['binary'],reclaim_lab.PIN)
            self.assertFalse(doc['console_qualified'])
            self.assertEqual(doc['predictions'],t['feedback']+1)
            self.assertTrue(doc['wall_ns']>0)
            for k in ('prefill_slots','prefill_fills','scores_sha256','raw_ranks_sha256'):
                self.assertEqual(doc[k],t[k])
            self.assertLessEqual(432*MIB+1024*doc['peak_kib'],AVAILABLE)
            self.assertLessEqual(doc['prefill_peak_kib'],doc['peak_kib'])
            self.assertEqual(doc['new_bytes'],(doc['feedback_slots']-doc['prefill_slots'])*SLOT)
            fixed=read('fixed-group-'+str(t['prompt']))
            for r,key in [(doc,'full'),(fixed,'fixed')]:
                prediction=t['results'][key]
                self.assertEqual(r.get('feedback_slots',r.get('slots')),prediction['decode_slots'])
                self.assertEqual(r.get('feedback_fills',r.get('decode_fills')),prediction['decode_fills'])
                self.assertEqual(r['expert_bytes'],SLOT*(prediction['decode_fills']+t['prefill_fills']))
                self.assertEqual(r['engram_bytes'],doc['engram_bytes'])

    def test_long_tile(self):
        for n,arm in [(4096,'C'),(4096,'T'),(4096,'Z'),(16320,'T')]:
            doc=read(f'long-{n}-{arm}')
            path=v.ARCHIVE/f'layer/checked-{n}.json'
            ref=json.loads(path.read_bytes())
            group,=(r for r in ref['results'] if r['group']==8)
            self.assertEqual(doc['source_sha256'],sha(path))
            self.assertEqual(doc['binary'],c.PINS[arm])
            self.assertFalse(doc['console_qualified'])
            self.assertEqual(doc['predictions'],ref['feedback']+1)
            self.assertEqual(doc['charge_bytes'],fg.reserve(n)+SLOT*doc['slots'])
            self.assertLessEqual(max(doc['charge_bytes'],432*MIB+doc['peak_kib']*1024),AVAILABLE)
            for k in ('scores_sha256','raw_ranks_sha256','prompt'):
                self.assertEqual(doc[k],ref[k])
            for k in ('batches','slots','split_records','expert_bytes'):
                self.assertEqual(doc[k],group[k])

    def test_seam(self):
        failures=read('wave-negative')
        self.assertEqual((failures['wave'],failures['nested']),(w.PIN,wave_seam.nested_pin()))
        self.assertEqual([r['exit'] for r in failures['tests']],[3,3,3,3,40])
        self.assertTrue(all(r['no_prediction'] for r in failures['tests']))
        doc=read('wave-seam')
        serial,forced,wave=(doc[k] for k in ('serial','forced','wave'))
        self.assertFalse(doc['console_qualified'])
        w.check_equivalence(wave,forced)
        self.assertEqual([g['count'] for g in wave['groups']],[4,1])
        self.assertEqual(wave['prefix_ranks_sha256'],serial['prefix_ranks_sha256'])
        self.assertEqual([r['prompt']-wave['prefix'] for r in wave['jobs']],list(wave_seam.TAILS))
        for r,q in zip(serial['jobs'],wave['jobs'],strict=True):
            for k in ('scores_sha256','ranks_sha256','prompt_sha256','positions','stop','output'):
                self.assertEqual(r[k],q[k])
            self.assertEqual(q['rejected_blocks'],1)
            self.assertGreater(q['rewound'],0)
        wave['jobs'][0]['ranks_sha256']='0'*64
        self.assertRaises(ValueError,w.check_equivalence,wave,forced)

    def test_release(self):
        release=read('release')
        path=v.ARCHIVE/'residency/replay.json'
        self.assertEqual(sha(path),release['replay_sha256'])
        replay={p['name']:p for p in json.loads(path.read_bytes())['panels']}
        self.assertEqual(len(release['reports']),6)
        for doc,summary in zip(release['reports'],release['summaries'],strict=True):
            name=doc['panel']
            original=read(name)[doc['mode']]
            model=replay[f"{name}-{doc['mode']}"]
            self.assertEqual(release_check.validate(original,doc,model),summary)
            doc['jobs'][0]['decode']['expert_bytes']+=SLOT
            self.assertRaises(ValueError,release_check.validate,original,doc,model)
        self.assertEqual(sum(r['phases'] for r in release['summaries']),166)
        self.assertEqual(sum(r['improved'] for r in release['summaries']),154)

    def test_wave_replay(self):
        for name,mode in itertools.product(v.SOURCES,(0,1)):
            doc=read(f'wave-{name}-{mode}')
            ref=read(name)[mode]
            w.check_doc(doc,ref)
            doc['jobs'][0]['decode']['expert_bytes']+=SLOT
            self.assertRaises(ValueError,w.check_doc,doc,ref)
            doc['jobs'][0]['decode']['expert_bytes']-=SLOT
            doc['misses_sha256']='0'*64
            self.assertRaises(ValueError,w.check_doc,doc,ref)

    def test_rewind(self):
        block=b''.join(bytes([j*4+t])*256 for j in range(40) for t in range(4))
        replay=b''.join(bytes([j*4+t])*256 for j in range(40) for t in range(2))
        tail,stats=v.checked_blocks(BytesIO(block+replay),[(4,2,2)],3,1)
        self.assertEqual(tail,b''.join(bytes([j*4+t])*256 for t in range(2) for j in range(40)))
        self.assertEqual((stats['matches'],stats['executed'],stats['rewound']),(1,6,2))
        for raw,record in [(block, (4,2,2)),(block+replay,(4,2,0)),(block,(4,0,0)),
                           (block+bytes(len(replay)),(4,2,2)),(block,(10,1,1))]:
            self.assertRaises(ValueError,v.checked_blocks,BytesIO(raw),[record],3,1)
        self.assertRaises(ValueError,v.checked_blocks,BytesIO(block),[(4,4,0)],5,0)
        blocks=[(1,1,0)]*3+[(5,1,1)]+[(1,1,0)]*3
        data=bytes(12*v.STEP)
        self.assertRaises(ValueError,v.checked_blocks,BytesIO(data),blocks,8,3,8)
        self.assertEqual(len(v.checked_blocks(BytesIO(data),blocks,8,3,9)[0]),7*v.STEP)

    def test_wave_layout(self):
        sizes=[1,64,3,7]
        parts=[b''.join(bytes([i*40+l])*256*n for l in range(40)) for i,n in enumerate(sizes)]
        interleaved=b''.join(bytes([i*40+l])*256*n for l in range(40) for i,n in enumerate(sizes))
        self.assertEqual(w.unpack(BytesIO(interleaved),sizes),parts)
        for s in ([],[0],[65],[3]*5,sizes):
            self.assertRaises(ValueError,w.unpack,BytesIO(interleaved[:-1]),s)

    def test_proposal_results(self):
        for name in ('log',*v.SOURCES):
            docs=read(name)
            self.assertEqual(len(docs),5 if name=='log' else 3)
            for i,doc in enumerate(docs):
                self.assertEqual(doc['binary'],v.BINARY)
                self.assertEqual(doc['mode'],i)
                self.assertFalse(doc['console_qualified'])
                self.assertEqual(doc['prefix_ranks_sha256'],docs[0]['prefix_ranks_sha256'])
                for ref,r in zip(docs[0]['jobs'],doc['jobs'],strict=True):
                    self.assertEqual(r['positions'],r['prompt']+r['output']-1)
                    self.assertEqual(r['output']-1,r['blocks']+r['matches'])
                    self.assertEqual(r['executed'],r['blocks']+r['offered']+r['rewound'])
                    for k in ('case','prompt_sha256','scores_sha256','ranks_sha256','positions','stop'):
                        self.assertEqual(ref[k],r[k])
        for n in (4096,16320):
            doc=read(f'verify-{n}-4')
            r,=doc['jobs']
            self.assertEqual((r['matches'],r['rewound'],r['rejected_blocks']),(2,3,1))
            self.assertEqual(r['positions'],n+50)
            ref=json.loads((v.ARCHIVE/f'layer/checked-{n}.json').read_bytes())
            self.assertEqual(r['scores_sha256'],ref['scores_sha256'])
            self.assertEqual(r['ranks_sha256'],ref['raw_ranks_sha256'])
