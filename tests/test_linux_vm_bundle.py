import hashlib
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/compile'))
from linux_vm_bundle import transform


class LinuxVMAdaptation(unittest.TestCase):
    def source(self, name):
        data = (ROOT / 'kernels' / name / 'kernels.bin').read_bytes()
        audit = {'loyal-graph-index': 'graph-index-audit', 'loyal-graph-state': 'graph-state-audit', 'loyal-graph': 'graph-audit', 'loyal-router': 'router-audit', 'loyal': 'expert-audit', 'loyal-activation': 'act-audit', 'loyal-fused': 'fused-audit', 'loyal-dense': 'dense-audit', 'loyal-head': 'head-audit'}
        folder = (ROOT / 'qualification/evidence/2026-12-21/loyal' / audit[name] if name in audit
                  else ROOT / 'qualification/evidence/2026-12-04/direct-isa/results' / name)
        assembly = subprocess.check_output(['zstd', '-dc', str(folder / 'disassembly.s.zst')], text=True)
        return data, assembly

    def test_exact_published_variants(self):
        for name, count in [('diagnostic', 8), ('garlic-control', 495), ('loyal', 8), ('loyal-activation', 4), ('loyal-fused', 2), ('loyal-dense', 6), ('loyal-head', 6), ('loyal-graph-state', 55), ('loyal-graph-index', 11), ('loyal-router', 6), ('loyal-graph', 14)]:
            with self.subTest(name=name):
                original, assembly = self.source(name)
                actual, receipt = transform(original, assembly)
                expected = (ROOT / 'kernels' / (name + '-linux-vm') / 'kernels.bin').read_bytes()
                self.assertEqual(actual, expected)
                self.assertEqual(len(receipt['literal_text_offsets']), count)
                self.assertEqual(receipt['bundle_sha256'], hashlib.sha256(expected).hexdigest())
                self.assertFalse(receipt['arithmetic_instructions_changed'])

    def test_modified_source_rejected(self):
        original, assembly = self.source('diagnostic')
        broken = original[:-1] + bytes([original[-1] ^ 1])
        with self.assertRaisesRegex(ValueError, 'exact pinned'):
            transform(broken, assembly)

    def test_unbound_disassembly_rejected(self):
        original, assembly = self.source('diagnostic')
        with self.assertRaises(ValueError):
            transform(original, assembly.replace('be8703ff 0100f000', 'be8703ff 0000f000', 1))


if __name__ == '__main__':
    unittest.main()
