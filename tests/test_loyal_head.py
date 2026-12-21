"""Offline checks for the native Loyal Q3_K vocabulary projection."""
import hashlib
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
HEAD = ROOT / 'kernels/loyal-head'
VM = ROOT / 'kernels/loyal-head-linux-vm'
PROOF = ROOT / 'qualification/evidence/2026-12-21/loyal'
CPU = ROOT / 'references/loyal_dense_io'
sys.path.insert(0, str(ROOT / 'tools/compile'))
from compile_bundle import interface_for
from pkrn import Bundle, verify_manifest


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class HeadKernel(unittest.TestCase):
    def test_wave_map(self):
        # Pack by GGML groups of sixteen, then read the same columns by
        # half-wave. Every group sees all 64 scales and all 8 quant codes.
        for seed in range(64):
            p = bytearray(108)
            expected = []
            for g in range(16):
                scale = (seed + 13*g) % 64
                p[96 + g % 8] |= (scale & 15) << (4 * (g // 8))
                p[104 + g % 4] |= (scale >> 4) << (2 * (g // 4))
                for i in range(16):
                    code = (i + g + seed) % 8
                    col = 16*g + i
                    p[col % 32] |= (code >> 2) << (g // 2)
                    p[32 + 32*(g // 8) + col % 32] |= (code & 3) << (g & 6)
                    expected.append((scale - 32) * (code - 4))
            got = [None] * 256
            for lane in range(32):
                side = lane >> 4
                for j in range(4):
                    low = p[96 + 2*j + side]
                    high = p[104 + 2*(j & 1) + side] >> (j & 2)
                    s0 = ((low & 15) | ((high & 3) << 4)) - 32
                    s1 = ((low >> 4) | (high & 48)) - 32
                    q0 = ((p[32 + lane] >> (2*j)) & 3) - (0 if p[lane] & (1 << j) else 4)
                    q1 = ((p[64 + lane] >> (2*j)) & 3) - (0 if p[lane] & (16 << j) else 4)
                    got[32*j + lane] = s0 * q0
                    got[128 + 32*j + lane] = s1 * q1
            self.assertEqual(got, expected)

    def test_native_abi_and_vm(self):
        m = json.loads((HEAD / 'manifest.json').read_text())
        original = (HEAD / 'kernels.bin').read_bytes()
        verify_manifest(Bundle.parse(original), m)
        self.assertEqual(m['source_sha256'], digest(HEAD / 'head.cl'))
        self.assertEqual(m['target'], 'gfx704')
        self.assertEqual(m['audit']['forbidden_instruction_count'], 0)
        k, = m['kernels']
        self.assertEqual(k['name'], 'loyal_q3k_head')
        self.assertEqual(k['interface'], interface_for(k['name']))
        self.assertEqual(k['interface'], 'linear.output/q3_k/f32.loyal-6gb')
        self.assertEqual(k['wavefront_size'], 64)
        self.assertEqual(k['local_dims'], [64, 1, 1])
        self.assertEqual(k['scratch_bytes'], 0)
        self.assertEqual(k['lds_allocation_bytes'], 0)
        self.assertEqual(k['kernarg_size'], 24)
        self.assertEqual([(a['offset'], a['size'], a['type_name']) for a in k['kernarg_schema']],
                         [(0, 8, 'u8*'), (8, 8, 'float*'), (16, 8, 'float*')])
        atc = json.loads((VM / 'adaptation.json').read_text())
        self.assertEqual(atc['source_bundle_sha256'], digest(HEAD / 'kernels.bin'))
        self.assertEqual(atc['bundle_sha256'], digest(VM / 'kernels.bin'))
        expected = bytearray(original)
        self.assertEqual(len(atc['literal_text_offsets']), 6)
        for offset in atc['literal_text_offsets']:
            index = len(original) - m['text_bytes'] + offset + 3
            self.assertEqual(expected[index], 1)
            expected[index] = 0
        self.assertEqual(expected, (VM / 'kernels.bin').read_bytes())
        for folder, src in [('head-audit', HEAD), ('head-vm-audit', VM)]:
            proof = json.loads((PROOF / folder / 'receipt.json').read_text())
            self.assertEqual(proof['bundle_sha256'], digest(src / 'kernels.bin'))
            self.assertEqual(proof['status'], 'pass')
            self.assertTrue(proof['roundtrip_byte_exact'])
            self.assertFalse(proof['console_qualified'])

    def test_full_vocabulary(self):
        manifest = HEAD / 'lab/manifest.json'
        lab = json.loads(manifest.read_text())
        report = json.loads((HEAD / 'lab/receipt.json').read_text())
        cpu = json.loads((CPU / 'result.json').read_text())
        self.assertEqual(lab['target'], 'gfx1151')
        self.assertEqual(lab['wavefront_size'], 64)
        self.assertEqual(lab['source_sha256'], digest(HEAD / 'head.cl'))
        self.assertEqual(report['kernel_sha256'], lab['source_sha256'])
        self.assertEqual(report['check_sha256'], digest(HEAD / 'check_hip.py'))
        self.assertEqual(report['lab_manifest_sha256'], digest(manifest))
        self.assertEqual(report['dense_io_sha256'], digest(CPU / 'verify.py'))
        self.assertEqual(report['ggml_revision'], cpu['llama_cpp_revision'])
        self.assertEqual(report['ggml_sha256'], cpu['ggml_base_sha256'])
        self.assertFalse(report['console_qualified'])
        self.assertFalse(report['inference_supported'])
        self.assertFalse(report['timing_measured'])
        original, chips = report['cases']
        self.assertEqual(original['model_sha256'], cpu['model_sha256'])
        self.assertEqual(chips['model_sha256'],
                         '29d7703ed9cdf4e2a8bafc42e838972a6fe6179dbdcacd0dfdad39c1af8092cf')
        for field in ('head_sha256', 'normalized_input_sha256', 'logits_sha256'):
            self.assertEqual(original[field], chips[field])
        for case in report['cases']:
            self.assertEqual((case['rows'], case['width']), (248320, 5120))
            self.assertEqual(case['bytes'], case['rows'] * case['width'] // 256 * 110)
            self.assertEqual(case['matching_top10'], cpu['matching_top10'])
            self.assertTrue(0 <= case['nmse'] <= 1e-7)
            self.assertTrue(0 <= case['max_abs'] < 1e-5)
