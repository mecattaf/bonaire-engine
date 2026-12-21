"""Offline ABI, ordering and lab receipt checks for the Pups top-eight router."""
import hashlib
import json
from pathlib import Path
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
KERNEL = ROOT / 'kernels/loyal-router'
sys.path.insert(0, str(ROOT / 'tools/compile'))
from compile_bundle import interface_for
from pkrn import Bundle, verify_manifest


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class RouterTests(unittest.TestCase):
    def test_router_abi(self):
        manifest = json.loads((KERNEL / 'manifest.json').read_text())
        verify_manifest(Bundle.parse((KERNEL / 'kernels.bin').read_bytes()), manifest)
        self.assertEqual(manifest['source_sha256'], digest(KERNEL / 'router.cl'))
        self.assertEqual(manifest['audit']['forbidden_instruction_count'], 0)
        record, = manifest['kernels']
        self.assertEqual(record['name'], 'loyal_router')
        self.assertEqual(record['interface'], interface_for('loyal_router'))
        self.assertEqual(record['interface'], 'moe.router/loyal-v2/f32.top8')
        self.assertEqual(record['scratch_bytes'], 0)
        self.assertEqual(record['declared_lds_bytes'], 1120)
        self.assertEqual(record['local_dims'], [256, 1, 1])
        self.assertEqual(record['wavefront_size'], 64)
        self.assertEqual(record['kernarg_size'], 32)
        self.assertEqual([(a['offset'], a['size'], a['type_name']) for a in record['kernarg_schema']],
                         [(0, 8, 'uint*'), (8, 8, 'uint*'), (16, 8, 'float*'), (24, 8, 'uint*')])

    def test_order_across_exponents(self):
        raw = [sign | exponent << 23 | mantissa for sign in [0x80000000, 0]
               for exponent in range(255) for mantissa in (0, 1, 0x7fffff)]
        def key(x):
            mag = x & 0x7fffffff
            return 0x80000000 + (-mag if x >> 31 else mag)
        self.assertEqual(sorted(raw, key=key),
                         sorted(raw, key=lambda x: struct.unpack('<f', struct.pack('<I', x))[0]))

    def test_strix_receipt(self):
        path = KERNEL / 'lab/manifest.json'
        meta = json.loads(path.read_text())
        receipt = json.loads((KERNEL / 'lab/receipt.json').read_text())
        self.assertEqual(meta['target'], 'gfx1151')
        self.assertEqual(meta['source_sha256'], digest(KERNEL / 'router.cl'))
        self.assertEqual(meta['wavefront_size'], 64)
        self.assertEqual(meta['feature_defines'], [])
        self.assertEqual(receipt['lab_manifest_sha256'], digest(path))
        self.assertEqual(receipt['check_sha256'], digest(KERNEL / 'check_hip.py'))
        self.assertEqual(receipt['logits_sha256'],
                         '8e01a688f4ee5bd3ecbcd1e0bf220bbe1d126ccc735f5f9a600aad5f94fccc83')
        self.assertEqual(receipt['real_layers'], 40)
        self.assertEqual(receipt['synthetic_valid'], 132)
        self.assertEqual(receipt['rejected'], 15)
        self.assertTrue(receipt['exact_ordered_ids'])
        for field in ('synthetic_max_abs', 'real_max_abs'):
            self.assertTrue(0 <= receipt[field] <= 5e-7)
        self.assertFalse(receipt['console_qualified'])
