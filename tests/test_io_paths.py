import io
import copy
from pathlib import Path
import struct
import sys
import unittest
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from references.io_paths import decode_packed_tile, embedding_rows, vocabulary_logits, topk
from references.ptq_codec import repack_numpy, dequantize_block
from references.fwht import transform
from references.verify_io_paths import bind_inventory
from packages.gguf_inventory import Header


class PublishedIoTests(unittest.TestCase):
    def data(self, columns):
        raw = bytearray(bytes(range(256)) * (64 * columns // 128 * 28 // 256))
        self.assertEqual(len(raw), 64 * columns // 128 * 28)
        # Exact half scale patterns include signed zero and subnormals.
        patterns = [0, 0x8000, 1, 0x8001, 0x3c00, 0x0400, 0x3555]
        for i in range(len(raw) // 28):
            struct.pack_into('<H', raw, i * 28 + 26, patterns[i % len(patterns)])
        return bytes(raw)

    def test_direct_layout_decode_matches_scalar_codec_bits(self):
        raw = self.data(1024)
        actual = decode_packed_tile(repack_numpy(raw, 64, 1024), 1024)
        expected = np.array([v for offset in range(0, len(raw), 28)
                             for v in dequantize_block(raw[offset:offset + 28])], dtype=np.float32).reshape(64, 1024)
        self.assertEqual(np.count_nonzero(actual.view('<u4') != expected.view('<u4')), 0)

    def test_embedding_identity_and_inverse_transform(self):
        raw = self.data(4096)
        packed = repack_numpy(raw, 64, 4096)
        record = {'dims': [4096, 64], 'codec': 'PTQ1_0', 'layout': 't1p-tile64-block128-word7-lane64',
                  'row_permutation': None, 'import_action': 'identity', 'offset': 0}
        signs = [1 if i % 2 else -1 for i in range(4096)]
        decoded, output = embedding_rows(io.BytesIO(packed), record, [0, 63], signs)
        for i in range(2):
            expected = np.array(transform(decoded[i].tolist(), signs, inverse=True), dtype=np.float32)
            self.assertEqual(np.count_nonzero(output[i].view('<u4') != expected.view('<u4')), 0)
        for token in [-1, 64, True]:
            with self.assertRaises(ValueError):
                embedding_rows(io.BytesIO(packed), record, [token], signs)

    def test_all_head_rows_and_deterministic_ties(self):
        raw = self.data(1024)
        packed = repack_numpy(raw, 64, 1024)
        record = {'dims': [1024, 64], 'codec': 'PTQ1_0', 'layout': 't1p-tile64-block128-word7-lane64',
                  'row_permutation': None, 'offset': 0}
        x = np.random.default_rng(42).normal(size=(3, 1024)).astype(np.float32)
        actual = vocabulary_logits(io.BytesIO(packed), record, x)
        matrix = np.array([v for offset in range(0, len(raw), 28)
                           for v in dequantize_block(raw[offset:offset + 28])], dtype=np.float64).reshape(64, 1024)
        expected = x.astype(np.float64) @ matrix.T
        error = np.sum((actual - expected) ** 2) / np.sum(expected ** 2)
        self.assertLessEqual(error, 1e-7)
        self.assertEqual(actual.shape, (3, 64))
        self.assertEqual(topk(np.array([1, 2, 2, 0], dtype=np.float32), 3), [1, 2, 0])
        with self.assertRaises(ValueError):
            topk(np.array([np.nan], dtype=np.float32), 1)

    def test_inventory_basis_is_bound_to_archived_header(self):
        def string(value):
            raw = value.encode()
            return struct.pack('<Q', len(raw)) + raw
        header = b'GGUF' + struct.pack('<IQQ', 3, 0, 1)
        header += string('prism.hadamard.sign_values') + struct.pack('<IIQ', 9, 1, 4)
        header += struct.pack('<bbbb', 1, -1, 1, -1)
        header += bytes((-len(header)) % 32)
        inventory = Header(header).inventory(len(header))
        inventory['source'] = {'published_file_bytes': len(header)}
        bind_inventory(inventory, header)
        wrong = copy.deepcopy(inventory)
        wrong['metadata']['prism.hadamard.sign_values'][0] = -1
        with self.assertRaisesRegex(ValueError, 'verified archived source header'):
            bind_inventory(wrong, header)


if __name__ == '__main__':
    unittest.main()
