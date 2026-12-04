import hashlib
import io
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from packages.gguf_inventory import Header
from packages.prepare_weights import canonical, digest_file, export, prepare, restored_tensor, verify
from packages import prepare_weights as preparation
from references.ptq_codec import unpack
from references.maple_codec import repack_numpy as maple_repack, unpack as maple_unpack


def string(value):
    raw = value.encode()
    return struct.pack('<Q', len(raw)) + raw


def fixture(path, include_maple=False):
    # Nonzero alignment gaps and trailing bytes make loss of source padding
    # observable. The PTQ tile contains every byte value, including scale bits.
    tensors = [('embedding.weight', [128, 64], 143, bytes(range(256)) * 7),
               ('output_norm.weight', [3], 0, struct.pack('<III', 0x80000000, 0x7f800001, 0x3f800000))]
    if include_maple:
        tensors.append(('blk.0.ffn_gate_exps.weight', [512, 64, 2], 34,
                        bytes(range(256)) * 54))
    header = b'GGUF' + struct.pack('<IQQ', 3, len(tensors), 2)
    header += string('general.architecture') + struct.pack('<I', 8) + string('fixture')
    header += string('tokenizer.chat_template') + struct.pack('<I', 8) + string('{{ exact }}')
    offset, spans = 0, []
    for name, dims, typ, data in tensors:
        header += string(name) + struct.pack('<I', len(dims)) + struct.pack('<' + 'Q' * len(dims), *dims)
        header += struct.pack('<IQ', typ, offset)
        spans.append((offset, data))
        offset = (offset + len(data) + 63) // 32 * 32
    header += b'\xa7' * ((-len(header)) % 32)
    body = bytearray(b'\xd3' * (spans[-1][0] + len(spans[-1][1]) + 13))
    for offset, data in spans:
        body[offset:offset + len(data)] = data
    raw = header + body
    path.write_bytes(raw)
    inventory = Header(raw).inventory(len(raw))
    inventory['source'] = {'repo': 'fixture/exact', 'revision': 'a' * 40, 'file': path.name,
                           'published_sha256': hashlib.sha256(raw).hexdigest(),
                           'published_file_bytes': len(raw), 'whole_file_digest_verified': False}
    return inventory


def rewrite_index(directory, mutate):
    path = directory / 'weights.index.json'
    index = json.loads(path.read_text())
    mutate(index)
    path.write_bytes(canonical(index))
    manifest_path = directory / 'manifest.json'
    manifest = json.loads(manifest_path.read_text())
    manifest['files']['weights.index.json'] = {'bytes': path.stat().st_size, 'sha256': digest_file(path)}
    manifest_path.write_bytes(canonical(manifest))


class PreparedWeightTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='bonaire-prepare-')
        self.root = Path(self.temporary.name)
        self.source = self.root / 'source.gguf'
        self.inventory = fixture(self.source)
        self.output = self.root / 'prepared'

    def tearDown(self):
        self.temporary.cleanup()

    def make(self):
        with mock.patch('socket.gethostname', return_value='strix-coordinator'):
            return prepare(self.source, self.inventory, self.output, 'fixture-model')

    def test_exact_complete_source_reconstruction_and_no_readiness(self):
        receipt = self.make()
        self.assertEqual(receipt['status'], 'pass')
        self.assertTrue(receipt['contains_weights'])
        self.assertFalse(receipt['inference_supported'])
        self.assertEqual(receipt['source_reconstruction']['sha256'], digest_file(self.source))
        self.assertEqual(receipt['source_reconstruction']['bytes'], self.source.stat().st_size)
        self.assertEqual(receipt['tensor_count'], 2)
        self.assertFalse((self.output / 'model.idx').exists())
        self.assertEqual(verify(self.output), receipt)
        index = json.loads((self.output / 'weights.index.json').read_text())
        record = index['tensors'][0]
        packed = (self.output / 'weights.bin').read_bytes()[record['offset']:record['offset'] + record['bytes']]
        # Scalar inverse is independent of the NumPy transform used in prepare.
        self.assertEqual(unpack(packed, 64, 128), bytes(range(256)) * 7)
        self.assertEqual(len(index['source_gaps']), 2)

    def test_source_digest_checked_before_output_creation(self):
        with self.source.open('r+b') as f:
            f.seek(-1, 2)
            f.write(b'\x00')
        with mock.patch('socket.gethostname', return_value='strix-coordinator'):
            with self.assertRaisesRegex(ValueError, 'whole-file'):
                prepare(self.source, self.inventory, self.output, 'fixture-model')
        self.assertFalse(self.output.exists())

    def test_portable_cpu_host_and_existing_output_refused(self):
        # Site command routing is an operator responsibility; community CPU
        # preparation must not depend on Tom's private machine naming.
        with mock.patch('socket.gethostname', return_value='community-workstation'):
            receipt = prepare(self.source, self.inventory, self.output, 'fixture-model')
            self.assertTrue(receipt['contains_weights'])
            with self.assertRaisesRegex(ValueError, 'new and outside'):
                prepare(self.source, self.inventory, self.output, 'fixture-model')

    def test_payload_corruption_rejected(self):
        self.make()
        with (self.output / 'weights.bin').open('r+b') as f:
            f.write(b'\xff')
        with self.assertRaisesRegex(ValueError, 'payload identity'):
            verify(self.output)

    def test_rehashed_truncated_index_cannot_omit_a_source_tensor(self):
        self.make()
        rewrite_index(self.output, lambda i: i['tensors'].pop())
        with self.assertRaisesRegex(ValueError, 'tensor set'):
            verify(self.output)

    def test_rehashed_index_cannot_change_tensor_codec_or_shape(self):
        self.make()
        rewrite_index(self.output, lambda i: i['tensors'][0].update(codec='F16'))
        with self.assertRaisesRegex(ValueError, 'metadata differs'):
            verify(self.output)

    def test_rehashed_index_with_nonbijective_row_map_rejected(self):
        self.make()
        rewrite_index(self.output, lambda i: i['tensors'][0].update(row_permutation=[0] * 64))
        with self.assertRaisesRegex(ValueError, 'bijection|convention import'):
            verify(self.output)

    def test_false_ready_claim_rejected(self):
        self.make()
        p = self.output / 'manifest.json'
        m = json.loads(p.read_text())
        m['inference_supported'] = True
        p.write_bytes(canonical(m))
        with self.assertRaisesRegex(ValueError, 'readiness'):
            verify(self.output)

    def test_head_row_import_inverts_to_original_bits(self):
        # This independently selected map moves whole F32 rows, including NaN
        # payloads and signed zeros; no floating-point decoding is permitted.
        raw = bytes(range(256)) * 64
        tensor = {'name': 'blk.0.ssm_alpha.weight', 'dims': [128, 32], 'codec': 'F32',
                  'ggml_type': 0, 'absolute_offset': 0, 'bytes': len(raw)}
        descriptor = {'linear_key_heads': 16, 'linear_value_heads': 32,
                      'linear_key_dim': 128, 'linear_value_dim': 128,
                      'hadamard_block': 4096,
                      'conventions': {'hadamard_gdn_v_grouped_metadata': True}}
        output = io.BytesIO()
        record = export(io.BytesIO(raw), tensor, descriptor, output)
        self.assertNotEqual(record['row_permutation'], list(range(32)))
        with restored_tensor(io.BytesIO(output.getvalue()), record, self.root) as restored:
            self.assertEqual(restored.read(), raw)

    def test_maple_codec_is_distinct_and_scalar_inverse_exact(self):
        raw = bytes(range(256)) * 54
        packed = maple_repack(raw, 128, 512)
        self.assertEqual(maple_unpack(packed, 128, 512), raw)
        self.assertNotEqual(packed, raw)
        with self.assertRaises(ValueError):
            maple_repack(bytes(64 * 54), 64, 256)

    def test_complete_maple_expert_tensor_reconstructs(self):
        self.inventory = fixture(self.source, include_maple=True)
        receipt = self.make()
        self.assertEqual(receipt['tensor_count'], 3)
        index = json.loads((self.output / 'weights.index.json').read_text())
        record = next(t for t in index['tensors'] if t['codec'] == 'TQ1_0')
        self.assertEqual(record['dims'], [512, 64, 2])
        self.assertEqual(record['layout'], 'maple-tq1-t1i-tile64-qs-qh-scale')
        self.assertEqual(receipt['source_reconstruction']['sha256'], digest_file(self.source))

    def test_rehashed_unknown_layout_is_rejected(self):
        self.make()
        rewrite_index(self.output, lambda i: i['tensors'][1].update(layout='unsupported-layout'))
        with self.assertRaisesRegex(ValueError, 'layout'):
            verify(self.output)

    def test_rehashed_import_claim_without_descriptor_is_rejected(self):
        self.make()
        rewrite_index(self.output, lambda i: i['tensors'][1].update(import_action='qualifies-everything'))
        with self.assertRaisesRegex(ValueError, 'convention import'):
            verify(self.output)

    def test_rehashed_header_identity_claim_is_checked(self):
        self.make()
        rewrite_index(self.output, lambda i: i.update(source_header_sha256='0' * 64))
        with self.assertRaisesRegex(ValueError, 'header identity'):
            verify(self.output)

    def test_negative_gap_is_rejected_before_io(self):
        self.make()
        rewrite_index(self.output, lambda i: i['source_gaps'][0].update(bytes=-1))
        with self.assertRaisesRegex(ValueError, 'payload extent'):
            verify(self.output)

    def test_duplicate_json_claim_is_rejected(self):
        self.make()
        p = self.output / 'manifest.json'
        data = p.read_text()
        p.write_text(data.replace('"inference_supported": false',
                                  '"inference_supported": true, "inference_supported": false'))
        with self.assertRaisesRegex(ValueError, 'duplicate JSON'):
            verify(self.output)

    def test_huge_ternary_tile_refused_before_any_source_read(self):
        tensor = {'name': 'huge.weight', 'dims': [1 << 26, 64], 'codec': 'PTQ1_0',
                  'ggml_type': 143, 'absolute_offset': 0, 'bytes': (1 << 26) // 128 * 28 * 64}
        # A fake source proves that no allocation/read is attempted for the
        # huge tensor. The row/tile budget must be checked before hashing it.
        source = mock.Mock()
        with self.assertRaisesRegex(ValueError, 'staging budget'):
            export(source, tensor, None, io.BytesIO())
        source.read.assert_not_called()

    def test_source_change_during_run_cannot_publish(self):
        loaded = dict(preparation.LOADED_TOOL_SOURCES)
        changed = dict(loaded)
        changed['packages/prepare_weights.py'] = '0' * 64
        with mock.patch.object(preparation, 'source_closure', side_effect=[loaded, changed]):
            with self.assertRaisesRegex(ValueError, 'changed during'):
                prepare(self.source, self.inventory, self.output, 'fixture-model')
        self.assertFalse(self.output.exists())


if __name__ == '__main__':
    unittest.main()
