"""CPU checks for the pinned PKRN, source-matched lab receipt and integer decoder."""
import hashlib
import json
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
KERNEL = ROOT / 'kernels/loyal'
ACTIVATION = ROOT / 'kernels/loyal-activation'
sys.path.insert(0, str(ROOT / 'tools/compile'))
from compile_bundle import interface_for
from pkrn import Bundle, verify_manifest


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class LoyalKernel(unittest.TestCase):
    def test_build_and_abi(self):
        manifest = json.loads((KERNEL / 'manifest.json').read_text())
        bundle = Bundle.parse((KERNEL / 'kernels.bin').read_bytes())
        verify_manifest(bundle, manifest)
        self.assertEqual(manifest['source_sha256'], digest(KERNEL / 'pups.cl'))
        self.assertEqual(manifest['audit']['forbidden_instruction_count'], 0)
        expected = {'loyal_gate_up': 0, 'loyal_down': 0, 'loyal_fwht': 4096}
        self.assertEqual({k.name for k in bundle.kernels}, set(expected))
        for record in manifest['kernels']:
            name = record['name']
            fwht = name == 'loyal_fwht'
            self.assertEqual(record['interface'], interface_for(name))
            self.assertIn('/loyal-v2/', record['interface'])
            self.assertEqual(record['scratch_bytes'], 0)
            self.assertEqual(record['declared_lds_bytes'], expected[name])
            self.assertEqual(record['local_dims'], [256 if fwht else 64, 1, 1])
            self.assertEqual(record['wavefront_size'], 64)
            self.assertEqual(record['kernarg_size'], 28 if fwht else 56)
            signature = [(arg['offset'], arg['size'], arg['value_kind']) for arg in record['kernarg_schema']]
            pointers = [(8*i, 8, 'global_buffer') for i in range(3 if fwht else 7)]
            self.assertEqual(signature, pointers + ([(24, 4, 'by_value')] if fwht else []))

    def test_activation_abi(self):
        manifest = json.loads((ACTIVATION / 'manifest.json').read_text())
        bundle = Bundle.parse((ACTIVATION / 'kernels.bin').read_bytes())
        verify_manifest(bundle, manifest)
        self.assertEqual(manifest['source_sha256'], digest(ACTIVATION / 'activation.cl'))
        self.assertEqual(manifest['audit']['forbidden_instruction_count'], 0)
        expected = {'loyal_silu_up': 2, 'loyal_mix': 3}
        self.assertEqual({k.name for k in bundle.kernels}, set(expected))
        for rec in manifest['kernels']:
            count = expected[rec['name']]
            self.assertEqual(rec['interface'], interface_for(rec['name']))
            self.assertIn('/loyal-v2/', rec['interface'])
            self.assertEqual(rec['scratch_bytes'], 0)
            self.assertEqual(rec['declared_lds_bytes'], 0)
            self.assertEqual(rec['local_dims'], [256, 1, 1])
            self.assertEqual(rec['wavefront_size'], 64)
            self.assertEqual(rec['kernarg_size'], 8 * count)
            self.assertEqual([(a['offset'], a['value_kind']) for a in rec['kernarg_schema']],
                             [(8*i, 'global_buffer') for i in range(count)])

    def test_all_byte_pairs_and_phases(self):
        source = (KERNEL / 'pups.cl').read_text()
        constants = re.findall(r'\(phase == (\d)\) \* (\d+)u', source)
        self.assertEqual(len(constants), 5)
        for phase in range(5):
            power = 3**phase
            reciprocal = (2**24 + power - 1) // power
            self.assertEqual(constants[phase], (str(phase), str(reciprocal)))
            for value in range(243**2):
                # The last quartet can end inside its first byte. In those
                # phases the shader repeats the low byte, never reading past it.
                packed = value if phase >= 2 else value % 243 * 244
                got = (((packed << 8) * reciprocal) >> 32) % 81
                self.assertEqual(got, (value // power) % 81)

    def test_actual_weight_lab_binding(self):
        native = json.loads((KERNEL / 'manifest.json').read_text())
        path = KERNEL / 'lab/manifest.json'
        lab = json.loads(path.read_text())
        receipt = json.loads((KERNEL / 'lab/receipt.json').read_text())
        self.assertEqual(receipt['lab_manifest_sha256'], digest(path))
        self.assertEqual(receipt['check_sha256'], digest(KERNEL / 'check_hip.py'))
        self.assertFalse(receipt['console_qualified'])
        activation = ACTIVATION / 'lab/manifest.json'
        self.assertEqual(receipt['activation_manifest_sha256'], digest(activation))
        am = json.loads(activation.read_text())
        self.assertEqual(am['source_sha256'], digest(ACTIVATION / 'activation.cl'))
        self.assertEqual(am['target'], 'gfx1151')
        self.assertEqual(am['wavefront_size'], 64)
        self.assertEqual(am['feature_defines'], [])
        self.assertEqual(len(receipt['routes']), 8)
        self.assertEqual(sum(receipt['routes']), 1)
        for op, count in (('silu_up', 4096), ('mix', 2048)):
            self.assertEqual(receipt[op]['elements'], count)
            self.assertTrue(0 <= receipt[op]['nmse'] <= 1e-10)
        self.assertEqual(lab['source_sha256'], native['source_sha256'])
        self.assertEqual(lab['target'], 'gfx1151')
        self.assertEqual(lab['wavefront_size'], 64)
        self.assertEqual(lab['feature_defines'], [])
        self.assertEqual(len(set(receipt['experts'])), 8)
        for size in (512*2048, 1024*2048):
            self.assertEqual({i * size % 5 for i in receipt['experts']}, set(range(5)))
        counts = {case['kernel']: case['gemv']['elements'] for case in receipt['cases']}
        self.assertEqual(counts, {'loyal_gate_up': 8192, 'loyal_down': 16384})
        for case in receipt['cases']:
            for op in ('fwht', 'gemv'):
                self.assertTrue(0 <= case[op]['nmse'] <= 1e-10)


if __name__ == '__main__':
    unittest.main()
