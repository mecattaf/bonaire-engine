#!/usr/bin/env python3
"""Small serialization and rejection checks; actual native parity is separate."""
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from packages.gguf_inventory import Header
from references.tokenizer_assets import prepare, read_source, sha


def string(value):
    raw = value.encode()
    return struct.pack('<Q', len(raw)) + raw


def source(root, *, eos=1, template='日本語\n{{ messages }}'):
    values = [('general.architecture', 8, string('qwen35')),
              ('tokenizer.ggml.model', 8, string('gpt2')),
              ('tokenizer.ggml.pre', 8, string('qwen35')),
              ('tokenizer.ggml.tokens', 9, struct.pack('<IQ', 8, 2) + string('a') + string('<|im_end|>')),
              ('tokenizer.ggml.token_type', 9, struct.pack('<IQii', 5, 2, 1, 3)),
              ('tokenizer.ggml.merges', 9, struct.pack('<IQ', 8, 0)),
              ('tokenizer.ggml.eos_token_id', 4, struct.pack('<I', eos)),
              ('tokenizer.chat_template', 8, string(template))]
    raw = struct.pack('<4sIQQ', b'GGUF', 3, 1, len(values))
    raw += b''.join(string(name) + struct.pack('<I', typ) + payload for name, typ, payload in values)
    raw += string('output_norm.weight') + struct.pack('<I Q I Q', 1, 1, 0, 0)
    raw += b'\0' * (-len(raw) % 32)
    inventory = Header(raw).inventory(len(raw) + 4)
    inventory['source'] = dict(repo='example/model', revision='a'*40, file='model.gguf',
                               published_sha256=sha(raw + b'\0'*4), published_file_bytes=len(raw)+4)
    root.mkdir()
    (root/'header.bin').write_bytes(raw)
    (root/'inventory.json').write_text(json.dumps(inventory))
    return root/'inventory.json', root/'header.bin'


class TokenizerAssets(unittest.TestCase):
    def test_exact_record_preservation_and_zero_tensors(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            paths = source(root/'source')
            records, template, _ = read_source(*paths)
            manifest = prepare([paths, paths], root/'output')
            native = (root/'output/tokenizer.gguf').read_bytes()
            parsed = Header(native).inventory(len(native))
            self.assertEqual(parsed['tensor_count'], 0)
            self.assertEqual((root/'output/chat_template.jinja').read_bytes(), template)
            for record in records.values():
                self.assertIn(record, native)
            self.assertFalse(manifest['inference_supported'])
            self.assertFalse(manifest['contains_model_weights'])
            self.assertEqual(len(manifest['sources']), 2)

    def test_differing_sources_cannot_be_merged(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            a, b = source(root/'a'), source(root/'b', eos=0)
            with self.assertRaises(ValueError):
                prepare([a, b], root/'out')
            self.assertFalse((root/'out').exists())

    def test_wrong_archive_and_duplicate_inventory_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            inventory, header = source(root/'source')
            raw = header.read_bytes()
            header.write_bytes(raw[:-1])
            with self.assertRaises(ValueError):
                read_source(inventory, header)
            header.write_bytes(raw)
            text = inventory.read_text()
            inventory.write_text('{"schema_version":1,' + text[1:])
            with self.assertRaises(ValueError):
                read_source(inventory, header)

    def test_existing_directory_is_preserved(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            paths = source(root/'source')
            (root/'out').mkdir()
            (root/'out/marker').write_text('preserve')
            with self.assertRaises(ValueError):
                prepare([paths], root/'out')
            self.assertEqual((root/'out/marker').read_text(), 'preserve')

    def test_license_flag_requires_nonempty_material_for_every_source(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            paths = source(root/'source')
            documents = []
            for i, raw in enumerate((b'', b'fixture licence text')):
                directory = root/f'doc-{i}'
                directory.mkdir()
                (directory/'LICENSE.model.txt').write_bytes(raw)
                evidence = dict(repo='example/model', revision='a'*40, path='LICENSE',
                                bytes=len(raw), sha256=sha(raw))
                (directory/'source-documents.json').write_text(json.dumps(
                    dict(documents={'LICENSE.model.txt': evidence})))
                documents.append(directory)
            manifest = prepare([paths, paths], root/'output', documents)
            self.assertFalse(manifest['license_material_attached'])
            self.assertEqual(len(manifest['license_material_sources']), 1)


if __name__ == '__main__':
    unittest.main()
