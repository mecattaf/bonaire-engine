import math
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from engines.qwen35.conventions import *
from packages.build_descriptor import descriptor


class ConventionTests(unittest.TestCase):
    def test_sign_fold_trap(self):
        # Prism graph's F32 alpha/beta read `cur` directly; Hadamard input
        # transformation occurs only for folded PTQ weight projections.
        import numpy as np
        rng=np.random.default_rng(10)
        x=rng.standard_normal(4096).astype(np.float32)
        w=rng.standard_normal((32,4096)).astype(np.float32)
        signs=rng.choice([-1,1],4096).astype(np.float32)
        expected=w.astype(np.float64)@x.astype(np.float64)
        original_input=x.copy()
        signed_input=x*signs
        self.assertTrue(np.array_equal(w.astype(np.float64)@original_input.astype(np.float64),expected))
        self.assertGreater(np.max(np.abs(w.astype(np.float64)@signed_input.astype(np.float64)-expected)),1)
        self.assertTrue(np.array_equal((w*signs).astype(np.float64)@signed_input.astype(np.float64),expected))

    def test_l2_zero_and_near_zero(self):
        self.assertEqual(l2_prism([0,0],1e-6),[0,0])
        self.assertEqual(l2_prism([1e-9,0],1e-6),[0.001,0])
        self.assertAlmostEqual(l2_prism([3,4],1e-6)[0],0.6)

    def test_grouping_all_heads_once(self):
        for nh in (32,48):
            indices=tiled_to_grouped_indices(16,nh)
            self.assertEqual(sorted(indices),list(range(nh)))
            self.assertEqual([i%16 for i in indices], [k for k in range(16) for _ in range(nh//16)])
            with self.assertRaises(ValueError): import_v_order(indices,16,nh,already_grouped=True)

    def test_descriptors_from_actual_inventories(self):
        import json
        for filename,package,layers,ratio,mtp in (
            ('bonsai-9b.json','ternary-bonsai-2-9b',32,4,0),
            ('ornith-9b.json','ornith-1.5-9b',32,4,1),
            ('bonsai-27b.json','bonsai-2.5-27b',64,6,0)):
            inventory=json.loads((ROOT/'packages/inventories'/filename).read_text())
            d=descriptor(inventory,package)
            self.assertEqual((d['trunk_layers'],d['gqa_ratio'],d['mtp_layers']),(layers,ratio,mtp))
            self.assertEqual(d['head_rows'],248320)
            self.assertEqual(int(d['full_attention_mask'],16).bit_count(),layers//4)
            self.assertTrue(validate_conventions(d['conventions']))
            self.assertFalse(d['mtp_enabled'])


if __name__=='__main__':unittest.main()
