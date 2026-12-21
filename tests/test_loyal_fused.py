"""Offline ABI, source binding and precomputed Strix comparison."""
import hashlib
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
FUSED = ROOT / 'kernels/loyal-fused'
PROJ = ROOT / 'kernels/loyal'
ACT = ROOT / 'kernels/loyal-activation'
sys.path.insert(0, str(ROOT / 'tools/compile'))
from compile_bundle import interface_for
from pkrn import Bundle, verify_manifest


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class FusedActivation(unittest.TestCase):
    def test_native_abi(self):
        manifest = json.loads((FUSED / 'manifest.json').read_text())
        verify_manifest(Bundle.parse((FUSED / 'kernels.bin').read_bytes()), manifest)
        self.assertEqual(manifest['source_sha256'], digest(FUSED / 'fused.cl'))
        self.assertEqual(manifest['target'], 'gfx704')
        self.assertEqual(manifest['audit']['forbidden_instruction_count'], 0)
        record, = manifest['kernels']
        self.assertEqual(record['name'], 'loyal_silu_fwht')
        self.assertEqual(record['interface'], interface_for(record['name']))
        self.assertEqual(record['interface'], 'activation.silu-mul-fwht/loyal-v2/f32.signed-after-512')
        self.assertEqual(record['scratch_bytes'], 0)
        self.assertEqual(record['declared_lds_bytes'], 4096)
        self.assertEqual(record['wavefront_size'], 64)
        self.assertEqual(record['local_dims'], [256, 1, 1])
        self.assertEqual(record['kernarg_size'], 24)
        self.assertEqual([(a['offset'], a['size'], a['value_kind']) for a in record['kernarg_schema']],
                         [(i, 8, 'global_buffer') for i in (0, 8, 16)])

    def test_same_probe_on_both_paths(self):
        receipt = json.loads((FUSED / 'lab/receipt.json').read_text())
        self.assertFalse(receipt['console_qualified'])
        self.assertFalse(receipt['timing_measured'])
        self.assertEqual(receipt['check_sha256'], digest(FUSED / 'compare_hip.py'))
        self.assertEqual(receipt['control_sha256'], digest(PROJ / 'check_hip.py'))
        control = json.loads((PROJ / 'lab/receipt.json').read_text())
        for key in ('layer', 'experts', 'slots_sha256'):
            self.assertEqual(receipt[key], control[key])
        sources = (PROJ / 'pups.cl', ACT / 'activation.cl', FUSED / 'fused.cl')
        for src, sha in zip(sources, receipt['lab_manifests_sha256'], strict=True):
            path = src.parent / 'lab/manifest.json'
            self.assertEqual(digest(path), sha)
            lab = json.loads(path.read_text())
            self.assertEqual(lab['source_sha256'], digest(src))
            self.assertEqual(lab['target'], 'gfx1151')
            self.assertEqual(lab['wavefront_size'], 64)
            self.assertEqual(lab['feature_defines'], [])
        for name in ('fused_vs_standalone', 'standalone_vs_fp64', 'fused_vs_fp64'):
            self.assertEqual(receipt[name]['elements'], 8 * 512)
            self.assertTrue(0 <= receipt[name]['nmse'] <= 1e-10)
            self.assertTrue(0 <= receipt[name]['max_abs'] <= 1e-5)
