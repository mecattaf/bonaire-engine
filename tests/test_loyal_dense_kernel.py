"""Offline checks for the original Loyal 6GB dense kernels."""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DENSE = ROOT / 'kernels/loyal-dense'
VM = ROOT / 'kernels/loyal-dense-linux-vm'
PROOF = ROOT / 'qualification/evidence/2026-12-21/loyal'
sys.path.insert(0, str(ROOT / 'tools/compile'))
from compile_bundle import interface_for
from pkrn import Bundle, verify_manifest

spec = importlib.util.spec_from_file_location('loyal_dense_check', DENSE / 'check_hip.py')
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


class DenseKernel(unittest.TestCase):
    def test_wave_map_all_codes(self):
        # Each byte position sees all 256 codes. Host-emulate the two halves
        # of a wave independently of the row decoder in the GPU checker.
        raw = np.empty((256, 54), dtype='u1')
        raw[:, :52] = np.arange(256, dtype='u1')[:, None] + np.arange(52, dtype='u1')
        raw[:, 52:].view('<f2')[:, 0] = np.resize([1, -0.5, 0, 2**-24], 256)
        ref = check.decode(raw)
        got = np.full_like(ref, np.nan)

        def digit(q, n):
            value = (q.astype(np.int32) * 3**n) % 256
            return ((value * 3 // 256) - 1).astype(np.float32)

        for lane in range(32):
            a = raw[:, lane]
            b = raw[:, 32 + lane % 16]
            c = raw[:, 32 + lane if lane < 16 else 48 + lane % 4]
            values = [digit(a, i) for i in range(5)]
            values += [digit(b, lane // 16), digit(b, 2 + lane // 16),
                       digit(c, 4 if lane < 16 else (lane - 16) // 4)]
            got[:, lane::32] = np.stack(values, axis=1) * raw[:, 52:].view('<f2')
        np.testing.assert_array_equal(got.view(np.uint32), ref.view(np.uint32))

    def test_native_abi_and_vm(self):
        m = json.loads((DENSE / 'manifest.json').read_text())
        original = (DENSE / 'kernels.bin').read_bytes()
        verify_manifest(Bundle.parse(original), m)
        self.assertEqual(m['source_sha256'], check.digest(DENSE / 'dense.cl'))
        self.assertEqual(m['target'], 'gfx704')
        self.assertEqual(m['audit']['forbidden_instruction_count'], 0)
        self.assertEqual({k['name'] for k in m['kernels']}, {'loyal_tq1_mv', 'loyal_h1024'})
        for k in m['kernels']:
            h = k['name'] == 'loyal_h1024'
            self.assertEqual(k['interface'], interface_for(k['name']))
            self.assertIn('loyal', k['interface'])
            self.assertEqual(k['wavefront_size'], 64)
            self.assertEqual(k['scratch_bytes'], 0)
            self.assertEqual(k['local_dims'], [256 if h else 64, 1, 1])
            self.assertEqual(k['declared_lds_bytes'], 8192 if h else 0)
            self.assertEqual(k['kernarg_size'], 24 if h else 28)
            args = [(8*i, 8, 'global_buffer') for i in range(3)]
            self.assertEqual([(a['offset'], a['size'], a['value_kind']) for a in k['kernarg_schema']],
                             args if h else args + [(24, 4, 'by_value')])
        atc = json.loads((VM / 'adaptation.json').read_text())
        adapted = (VM / 'kernels.bin').read_bytes()
        self.assertEqual(atc['source_bundle_sha256'], hashlib.sha256(original).hexdigest())
        self.assertEqual(atc['bundle_sha256'], hashlib.sha256(adapted).hexdigest())
        expected = bytearray(original)
        self.assertEqual(len(atc['literal_text_offsets']), 6)
        for offset in atc['literal_text_offsets']:
            index = len(original) - m['text_bytes'] + offset + 3
            self.assertEqual(expected[index], 1)
            expected[index] = 0
        self.assertEqual(expected, adapted)
        for folder, data in [('dense-audit', original), ('dense-vm-audit', adapted)]:
            proof = json.loads((PROOF / folder / 'receipt.json').read_text())
            self.assertEqual(proof['bundle_sha256'], hashlib.sha256(data).hexdigest())
            self.assertEqual(proof['status'], 'pass')
            self.assertTrue(proof['roundtrip_byte_exact'])
            self.assertFalse(proof['console_qualified'])

    def test_real_matrix_coverage(self):
        manifest = DENSE / 'lab/manifest.json'
        lab = json.loads(manifest.read_text())
        report = json.loads((DENSE / 'lab/receipt.json').read_text())
        self.assertEqual(lab['target'], 'gfx1151')
        self.assertEqual(lab['wavefront_size'], 64)
        self.assertEqual(lab['source_sha256'], check.digest(DENSE / 'dense.cl'))
        self.assertEqual(report['kernel_sha256'], lab['source_sha256'])
        self.assertEqual(report['check_sha256'], check.digest(DENSE / 'check_hip.py'))
        self.assertEqual(report['lab_manifest_sha256'], check.digest(manifest))
        self.assertEqual(report['gguf_sha256'], check.ORIGINAL)
        self.assertEqual(report['transformed_tensors'], 400)
        self.assertFalse(report['console_qualified'])
        self.assertFalse(report['inference_supported'])
        self.assertEqual({(x['width'], x['rows']) for x in report['cases']},
                         {(5120, 1024), (5120, 6144), (5120, 10240), (5120, 12288),
                          (5120, 17408), (6144, 5120), (17408, 5120)})
        for case in report['cases']:
            self.assertEqual(case['rotation_bit_mismatches'], 0)
            self.assertEqual(case['bytes'], case['rows'] * case['width'] // 256 * 54)
            self.assertTrue(0 <= case['nmse'] <= 1e-10)
            self.assertLess(case['max_abs'], 1e-5)
