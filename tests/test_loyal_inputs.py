"""Offline byte-preservation tests for the pinned Pups vocabulary split."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from engines.loyal.inputs import CODES, FILES, ROWS, SCALES, _check, _write, prepare
from engines.loyal.plan import INPUT_ROW, INPUT_TABLE, REVISION


class InputSplitTests(unittest.TestCase):
    def test_roundtrip_and_corruption(self):
        scales, codes = SCALES*3, CODES*3
        buf = bytes((i*13+i//17) % 256 for i in range(2*(scales+codes)))
        # Published plane order is head scales, input scales, head codes, input codes.
        tables = [((buf, i*scales, scales), (buf, 2*scales+i*codes, codes)) for i in range(2)]
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            _write(path, tables, 3)
            _check(path, tables, 3)
            self.assertEqual((path / FILES[0]).read_bytes(), buf[:scales]+buf[2*scales:2*scales+codes])
            for i in range(3):
                row = (path / FILES[1]).read_bytes()[INPUT_ROW*i:INPUT_ROW*(i+1)]
                self.assertEqual(row[:SCALES], buf[scales+SCALES*i:scales+SCALES*(i+1)])
                self.assertEqual(row[SCALES:], buf[2*scales+codes+CODES*i:2*scales+codes+CODES*(i+1)])
                self.assertEqual((path / FILES[2]).read_bytes()[32*i:32*(i+1)], hashlib.sha256(row).digest())
            for name in FILES:
                orig = (path / name).read_bytes()
                for bad in (orig[:-1], orig+b'\0', bytes([orig[0] ^ 1])+orig[1:]):
                    (path / name).write_bytes(bad)
                    with self.assertRaises(ValueError):
                        _check(path, tables, 3)
                (path / name).write_bytes(orig)

    def test_no_output_from_changed_manifest(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            (folder / 'SHA256SUMS').write_bytes(b'unpinned')
            out = folder / 'output'
            with self.assertRaisesRegex(ValueError, 'checksum manifest'):
                prepare(folder, out)
            self.assertFalse(out.exists())

    def test_real_receipt(self):
        root = Path(__file__).resolve().parents[1]
        r = json.loads((root / 'qualification/evidence/2026-12-21/loyal/index/inputs.json').read_text())
        self.assertEqual(r['revision'], REVISION)
        self.assertTrue(r['source_roundtrip'])
        self.assertEqual(r['verified_rows'], ROWS)
        self.assertEqual(r['head_scale_bytes'], SCALES * ROWS)
        self.assertEqual(r['head_code_bytes'], CODES * ROWS)
        self.assertEqual(r['file_bytes'], dict(zip(FILES, (INPUT_TABLE, INPUT_TABLE, 32 * ROWS))))
        self.assertEqual(r['sha256'], {
            'head.bin': 'a6db948ba7cb1d5dccaba63ca3efbef44b07e0ecb86dad3c565a6e5acc0ebd92',
            'inputs.bin': '5e8e8fa0c5325ca672b653294ced6aa6bced749bc0739af3d565a96754de5f05',
            'inputs.sha256': '36710076c3c52cd532bfbf5c78f7599aa5ea65aee3fddcd5a14cfcc3224239b0',
        })
        self.assertFalse(r['inference_supported'])
        self.assertFalse(r['console_qualified'])
