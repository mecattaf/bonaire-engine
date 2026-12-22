# SPDX-License-Identifier: GPL-3.0-only
import unittest
import hashlib
import json
from pathlib import Path
import numpy as np
from engines.loyal.pups import layer_lab as lab
from engines.loyal.pups import layer_candidate as fixed, layer_memory as memory
from engines.loyal.pups import group_lab, recycle_lab, layer_code, first_touch
from engines.loyal.storage import row_layer

ROOT = Path(__file__).resolve().parents[1]/'qualification/evidence/2026-12-21/loyal/layer'


class LayerEvidence(unittest.TestCase):
    def test_retired_chunks_during_generation(self):
        baseline=json.loads((ROOT/'recycled.json').read_bytes())['results']
        for n in (443,4096,16320):
            before,=(r for r in baseline if r['prompt']==n)
            for arm in ('layer','recycle'):
                data=json.loads((ROOT/f'{arm}-{n}.json').read_bytes())
                self.assertFalse(data['console_qualified'])
                self.assertEqual((data['arm'],data['prompt']),(arm,n))
                self.assertEqual(data['shape_refused_before_load'],arm=='recycle')
                for k in ('check_sha256','scores_sha256','raw_ranks_sha256','slots'):
                    self.assertEqual(data[k],before[k])
                self.assertEqual(data['expert_bytes'],before['expert_bytes' if arm=='recycle' else 'old_expert_bytes'])
                self.assertEqual([r['after_output'] for r in data['readings']],[1,11,26,41])
                for r in data['readings']:
                    self.assertGreaterEqual(r['Rss'],r['Anonymous'])
                    self.assertGreater(r['Anonymous'],0)
                    self.assertGreater(r['collection_ns'],0)

    def test_verified_row_capacity(self):
        path=ROOT/'row-capacity.jsonl'
        head,*rows=map(json.loads,path.read_text().splitlines())
        self.assertFalse(head['console_qualified'])
        self.assertEqual(len(rows),7)
        code=json.loads((ROOT/'code.json').read_bytes())['cases']
        table={}
        for r in rows:
            n=r['prompt']
            if r['kind']=='code':
                case,=(c for c in code if c['prompt']==n)
                self.assertEqual(case['prompt_sha256'],r['input_sha256'])
                ref=case['results'][0]
                eng=ref['engram_bytes']
            else:
                doc=json.loads((ROOT/f'check-{n}.json').read_bytes())
                self.assertEqual(doc['input_sha256'],r['input_sha256'])
                ref=doc['results'][0]
                eng=ref['eng_bytes']
            self.assertEqual(ref['trial_sha256'],r['trial_sha256'])
            self.assertEqual(len({x['packets_sha256'] for x in r['results']}),1)
            for x,sets in zip(r['results'],[0,2048,8192,32768,65536],strict=True):
                self.assertEqual((x['sets'],x['bytes']),(sets,145*sets))
                self.assertEqual(x['slot_charge'],(max(0,145*sets-296960)+lab.SLOT-1)//lab.SLOT)
                self.assertLessEqual(x['feedback_pages'],r['feedback']*16)
                if sets==2048:
                    self.assertEqual((x['prompt_pages']+x['feedback_pages'])*4096,eng)
            table[n]=(r['results'][2],eng)
        wider=json.loads((ROOT/'row-layer.json').read_bytes())
        self.assertEqual(wider['capacity_sha256'],lab.sha(path))
        self.assertFalse(wider['console_qualified'])
        self.assertEqual(wider['binary'],row_layer.BINARY)
        for r,n in zip(wider['results'],[443,3306,4096],strict=True):
            group,original=table[n]
            self.assertEqual(r['prompt'],n)
            self.assertEqual(r['slots_before']-r['slots_after'],group['slot_charge'])
            self.assertEqual(r['engram_bytes'],4096*(group['prompt_pages']+group['feedback_pages']))
            self.assertEqual(r['saved'],original+r['old_expert_bytes']-r['engram_bytes']-r['expert_bytes'])
            if n==3306:
                base=code[0]['results'][1]
                self.assertEqual(base['raw_rank_sha256'],r['raw_ranks_sha256'])
            else:
                doc=json.loads((ROOT/f'check-{n}.json').read_bytes())
                base,=(z for z in doc['results'] if z['name']=='layer')
                self.assertEqual(base['raw_ranks_sha256'],r['raw_ranks_sha256'])
            self.assertEqual(base['expert_bytes'],r['old_expert_bytes'])
            self.assertEqual(base['scores_sha256'],r['scores_sha256'])

    def reference(self, row):
        path = ROOT/f"check-{row['prompt']}.json"
        self.assertEqual(row['check_sha256'],hashlib.sha256(path.read_bytes()).hexdigest())
        ref, = (r for r in json.loads(path.read_bytes())['results'] if r['name']=='layer')
        for field in ('scores_sha256','raw_ranks_sha256','feedback'):
            self.assertEqual(row[field],ref[field])
        return ref

    def test_group_passes_at_equal_capacity(self):
        counts = json.loads((ROOT/'projection-counts.json').read_bytes())['traces']
        for n,widths in [(443,[1,8]),(4096,[1,2,4,8]),(16320,[1,8])]:
            doc=json.loads((ROOT/f'checked-{n}.json').read_bytes())
            self.assertFalse(doc['console_qualified'])
            self.assertEqual((doc['prompt'],doc['binary']),(n,group_lab.BINARY))
            ref=self.reference(doc)
            replay,=(r for r in counts if r['prompt']==n)
            self.assertEqual(len(set(r['expert_bytes'] for r in doc['results'])),1)
            for width,row in zip(widths,doc['results'],strict=True):
                plan=replay['groups'][str(width)]
                self.assertEqual(row['group'],width)
                self.assertEqual(row['slots'],1920 if n==16320 else 2048)
                self.assertEqual(row['group_bytes'],(12*width+8)*lab.MIB)
                self.assertLessEqual(row['slots']*lab.SLOT+row['group_bytes']+
                                     ref['extra_bytes']+3440*lab.MIB,lab.AVAILABLE)
                self.assertEqual(row['prefill_fills'],ref['cold_floor'])
                self.assertEqual(row['batches'],plan['decode_passes'])
                self.assertEqual(row['expert_bytes'],(row['prefill_fills']+row['decode_fills'])*lab.SLOT)

    def test_reuse_dead_chunks(self):
        doc=json.loads((ROOT/'recycled.json').read_bytes())
        self.assertFalse(doc['console_qualified'])
        self.assertEqual(doc['binary'],recycle_lab.BINARY)
        for n,row in zip([443,2048,4096,16320],doc['results'],strict=True):
            ref=self.reference(row)
            self.assertEqual(row['prompt'],n)
            self.assertEqual(row['slots'],ref['slots'])
            self.assertEqual(row['decode_slots'],recycle_lab.capacity(n,ref['slots']))
            self.assertEqual(row['retired_chunks'],ref['chunks'])
            for name in ('expert_bytes','decode_fills'):
                self.assertEqual(row['old_'+name],ref[name])
            self.assertEqual(row['prefill_fills'],ref['cold_floor'])
            self.assertEqual(row['expert_bytes'],(row['prefill_fills']+row['decode_fills'])*lab.SLOT)
        for n,want in [(25,512),(26,513),(51,513),(52,514),(65,514),(16384,1024)]:
            self.assertEqual(recycle_lab.capacity(n,512),want)
        self.assertEqual(recycle_lab.capacity(16384,4090),4096)
        with self.assertRaises(ValueError):
            recycle_lab.capacity(16385,512)

    def test_cold_faults(self):
        h,*rows=map(json.loads,(ROOT/'first-touch.jsonl').read_text().splitlines())
        self.assertFalse(h['console_qualified'])
        self.assertEqual(h['source_sha256'],lab.sha(Path(first_touch.__file__)))
        self.assertEqual(set(h['binaries']),{'zero','deferred'})
        self.assertEqual(len(rows),12)
        for arm in h['binaries']:
            cases=[r for r in rows if r['arm']==arm]
            self.assertEqual([r['fault'] for r in cases],['pressure','short','corrupt','','',''])
            for r in cases:
                self.assertEqual(r['exit'],{'pressure':40,'short':3,'corrupt':3,'':0}[r['fault']])
                self.assertEqual(r['prediction'],not r['fault'])
        for n,size in [(1,4),(443,2)]:
            cases=[r for r in rows if r['prediction'] and r['prompt']==n]
            self.assertEqual(len(cases),size)
            for key in ('scores_sha256','ranks_sha256'):
                self.assertEqual(len({r[key] for r in cases}),1)

    def test_repository_prompts(self):
        doc=json.loads((ROOT/'code.json').read_bytes())
        self.assertFalse(doc['console_qualified'])
        self.assertEqual(doc['source_revision'],layer_code.REV)
        self.assertEqual((doc['stock'],doc['layer'],doc['slots']),(lab.BINARY,lab.LAYER,2048))
        for case,n in zip(doc['cases'],[3306,8810,15916],strict=True):
            self.assertEqual(case['prompt'],n)
            self.assertTrue(case['correct'] and case['stopped'])
            a,b=case['results']
            for key in ('rank_sha256','scores_sha256','cold_floor','engram_bytes','chunk_distinct'):
                self.assertEqual(a[key],b[key])
            self.assertEqual(b['prefill_fills'],b['cold_floor'])
            self.assertGreater(a['prefill_fills'],b['prefill_fills'])
            for r in [a,b]:
                self.assertEqual(r['expert_bytes'],lab.SLOT*(r['prefill_fills']+r['decode_fills']))

    def test_loader_pairs(self):
        h,*pairs=map(json.loads,(ROOT/'first-touch-pairs.jsonl').read_text().splitlines())
        self.assertEqual(h['reference_sha256'],lab.sha(ROOT/'first-touch.jsonl'))
        self.assertFalse(h['console_qualified'])
        self.assertEqual(len(pairs),12)
        for i,pair in enumerate(pairs):
            names=['zero','deferred']
            self.assertEqual([r['arm'] for r in pair],names[::-1] if i%2 else names)
            for r in pair:
                self.assertEqual((r['prompt'],r['exit'],r['fault'],r['prediction']),(1,0,'',True))
                self.assertGreater(r['load_ms'],0)
            for key in ('scores_sha256','ranks_sha256'):
                self.assertEqual(pair[0][key],pair[1][key])

    def test_matched_caps_and_floors(self):
        _,*windows = map(json.loads,(ROOT.parent/'effort/window.jsonl').read_text().splitlines())
        projections = json.loads((ROOT/'projection-counts.json').read_text())
        for w,proj in zip(windows,projections['traces'],strict=True):
            n = w['prompt']
            path = ROOT/f'check-{n}.json'
            doc = json.loads(path.read_bytes())
            self.assertFalse(doc['console_qualified'])
            self.assertEqual((doc['stock'],doc['layer']),(lab.BINARY,lab.LAYER))
            self.assertEqual(doc['input_sha256'],w['prompt_sha256'])
            self.assertEqual(doc['traced_rank_rows'],40*(n+50))
            self.assertEqual(proj['check_sha256'],hashlib.sha256(path.read_bytes()).hexdigest())
            rows = {r['name']:r for r in doc['results']}
            cold,layer = rows['cold'],rows['layer']
            normal = rows.get('matched',cold)
            self.assertEqual(normal['slots'],layer['slots'])
            self.assertEqual(layer['chunks'],(n+63)//64)
            self.assertEqual(layer['prefill_fills'],layer['cold_floor'])
            self.assertEqual(proj['ranks_sha256'],layer['ranks_sha256'])
            self.assertEqual(proj['groups']['1']['decode_passes'],layer['chunk_distinct'])
            self.assertEqual(proj['groups']['full']['distinct_in_groups'],layer['cold_floor'])
            self.assertGreater(normal['expert_bytes'],layer['expert_bytes'])
            self.assertGreater(rows['small']['expert_bytes'],normal['expert_bytes'])
            for r in doc['results']:
                self.assertEqual((r['positions'],r['feedback']),(n,50))
                self.assertEqual(r['scores_sha256'],w['scores_sha256'])
                self.assertEqual(r['ranks_sha256'],cold['ranks_sha256'])
                self.assertEqual(r['eng_bytes'],w['engram_bytes'])
                self.assertEqual(r['expert_bytes'],lab.SLOT*(r['prefill_fills']+r['decode_fills']))
                self.assertLessEqual(3440*lab.MIB+r['extra_bytes']+r['slots']*lab.SLOT,lab.AVAILABLE)

    def test_fixed_object_and_minimum(self):
        doc = json.loads((ROOT/'candidate.json').read_text())
        self.assertFalse(doc['console_qualified'])
        self.assertEqual(doc['binaries_and_inputs'],fixed.PINS)
        self.assertEqual(len(doc['refusals']),9)
        self.assertTrue(all(r['exit'] and r['no_prediction'] for r in doc['refusals']))
        for r,n in zip(doc['comparisons'],(1,54,443,16320),strict=True):
            self.assertEqual(r['prompt'],n)
            self.assertEqual(r['slots'],512+(lab.AVAILABLE-memory.threshold(n))//lab.SLOT)
            self.assertTrue(r['printed_top5_match'])
        limits = json.loads((ROOT/'boundaries.json').read_text())
        self.assertFalse(limits['console_qualified'])
        self.assertEqual(limits['private_link'],memory.PRIVATE)
        for r in limits['comparisons']:
            self.assertEqual(r['available'],memory.threshold(r['n'])+r['delta'])
            if r['delta']<0:
                self.assertEqual(r['exit'],3)
            else:
                self.assertEqual(r['exit'],0)
                self.assertEqual(r['slots'],min(4096,512+r['delta']//lab.SLOT))
                self.assertGreater(r['margin_after_reserve'],0)
        with self.assertRaises(ValueError):
            memory.threshold(16385)

    def test_memory_observations(self):
        h,*rows = map(json.loads,(ROOT/'residency.jsonl').read_text().splitlines())
        self.assertEqual(h['private_link'],memory.PRIVATE)
        self.assertFalse(h['console_qualified'])
        self.assertEqual(sorted(r['slots'] for r in rows),[512,2048,2679])
        for r in rows:
            self.assertTrue(r['printed_top5_match'])
            self.assertEqual(r['prefill_fills'],7689)
            self.assertGreater(r['samples'],1)
            self.assertEqual(r['expert_bytes'],lab.SLOT*(7689+r['feedback_fills']))


class LayerReplay(unittest.TestCase):
    def test_partial_chunk_transpose_and_decode_boundary(self):
        for length,width in [(63,1),(64,1),(65,2),(135,2),(2051,8)]:
            data = np.arange((length+4)*40*256,dtype=np.uint32).reshape(length+4,40,256)
            expected = (data + (data//256)*13).astype('uint8')
            groups = [expected[i:min(length,i+width*64)].transpose(1,0,2).reshape(-1,256)
                      for i in range(0,length,width*64)]
            stream = np.concatenate(groups+[expected[length:].reshape(-1,256)])
            np.testing.assert_array_equal(lab.decode(stream,length,width,4),expected)
            with self.assertRaises(ValueError):
                lab.decode(stream[:-1],length,width,4)
            stream[-1,0] = stream[-1,1]
            with self.assertRaises(ValueError):
                lab.decode(stream,length,width,4)

    def test_floor_excludes_feedback_and_repeated_ids(self):
        data = np.broadcast_to(np.arange(256,dtype=np.uint8),(132,40,256)).copy()
        data[64:128] = np.roll(data[64:128],-4,axis=2)
        data[129:] = np.roll(data[129:],-16,axis=2)
        self.assertEqual(lab.counts(data,129,1),(24*40,24*40,12*40))
        self.assertEqual(lab.counts(data,129,2),(24*40,20*40,12*40))
        self.assertEqual(lab.counts(data,129,3),(24*40,12*40,12*40))
