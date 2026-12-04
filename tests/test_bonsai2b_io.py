#!/usr/bin/env python3
"""Small independent checks before the actual-weight tied I/O protocol."""
import io
import copy
import json
from pathlib import Path
import sys
import unittest
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from references.io_paths_v2 import transform_v2, tied_embedding_rows, tied_head_inputs, tied_vocabulary_logits
from references.bonsai2b_io_oracle import scalar_transform, dense_transform, final_norm
from references.ptq_codec import repack_numpy
from references.verify_bonsai2b_io import validate_v2_inventory


def nmse(a, b):
    a, b = np.asarray(a, dtype=np.float64), np.asarray(b, dtype=np.float64)
    return float(np.sum((a-b)**2)/max(float(np.sum(b*b)), 1e-30))


class Bonsai2BIO(unittest.TestCase):
    def test_tied_v2_admission_has_separate_boundaries(self):
        actual = json.loads((ROOT / 'packages/inventories/bonsai-2b-ptq.json').read_text())
        validate_v2_inventory(actual)
        for field, value in [('prism.hadamard.version', 1), ('prism.hadamard.block_size', 4096),
                             ('prism.hadamard.tied_output', False)]:
            bad = copy.deepcopy(actual)
            bad['metadata'][field] = value
            with self.assertRaises(ValueError):
                validate_v2_inventory(bad)
        bad = copy.deepcopy(actual)
        bad['tensors'].append(dict(name='output.weight'))
        with self.assertRaises(ValueError):
            validate_v2_inventory(bad)

    def test_transform_basis_and_sign_order(self):
        rng = np.random.default_rng(20261204)
        for width in (2048, 6144):
            x = rng.normal(size=width).astype(np.float32)
            signs = rng.choice((-1, 1), size=width).tolist()
            for inverse in (False, True):
                got = transform_v2(x, signs, inverse=inverse)
                np.testing.assert_array_equal(got.view('<u4'), scalar_transform(x, signs, inverse=inverse).view('<u4'))
                self.assertLess(nmse(got, dense_transform(x, signs, inverse=inverse)), 1e-7)
            self.assertGreater(nmse(transform_v2(x, signs), transform_v2(x, signs, inverse=True)), .1)
        with self.assertRaises(ValueError):
            transform_v2([0] * 4096, [1] * 4096)
        with self.assertRaises(ValueError):
            transform_v2([0] * 2048, [0] * 2048)

    def test_tile_boundary_and_token_rejection(self):
        rng = np.random.default_rng(2082)
        # Two complete tiles, enough to cross the 63/64 boundary without a full model.
        raw = rng.integers(0, 256, size=(128, 16, 28), dtype=np.uint8)
        raw[:, :, 26:28] = np.asarray([0x00, 0x38], dtype=np.uint8)
        payload = repack_numpy(raw.tobytes(), 128, 2048)
        record = dict(name='token_embd.weight', dims=[2048, 248320], codec='PTQ1_0',
                      layout='t1p-tile64-block128-word7-lane64', row_permutation=None,
                      import_action='source_order', offset=0)
        signs = rng.choice((-1, 1), size=2048).tolist()
        decoded, output = tied_embedding_rows(io.BytesIO(payload), record, [63, 64], signs)
        self.assertEqual(decoded.shape, (2, 2048))
        for i in range(2):
            np.testing.assert_array_equal(output[i].view('<u4'), scalar_transform(decoded[i], signs, inverse=True).view('<u4'))
        for token in (-1, 248320, True):
            with self.assertRaises(ValueError):
                tied_embedding_rows(io.BytesIO(payload), record, [token], signs)
        with self.assertRaises(ValueError):
            tied_embedding_rows(io.BytesIO(payload[:-1]), record, [64], signs)
        with self.assertRaises(ValueError):
            tied_vocabulary_logits(io.BytesIO(), {**record, 'name': 'output.weight'}, [[0]*2048])

    def test_norm_preserves_published_weights(self):
        rng = np.random.default_rng(241)
        x = rng.normal(size=2048).astype(np.float32)
        w = rng.uniform(.7, 1.3, size=2048).astype(np.float32)
        signs = rng.choice((-1, 1), size=2048).tolist()
        norm, rotated = tied_head_inputs(x, w, signs, 1e-6)
        expected = final_norm(x, w, 1e-6)
        self.assertLess(nmse(norm, expected), 1e-7)
        self.assertLess(nmse(rotated, dense_transform(expected, signs)), 1e-7)
        self.assertGreater(nmse(norm, final_norm(x, w+1, 1e-6)), .1)


if __name__ == '__main__':
    unittest.main()
