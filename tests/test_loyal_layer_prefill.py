# SPDX-License-Identifier: GPL-3.0-only
import unittest
import hashlib
import json
from pathlib import Path
import numpy as np
from engines.loyal.pups import layer_lab as lab
from engines.loyal.pups import layer_candidate as fixed, layer_memory as memory

ROOT = Path(__file__).resolve().parents[1]/'qualification/evidence/2026-12-21/loyal/layer'


class LayerEvidence(unittest.TestCase):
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
