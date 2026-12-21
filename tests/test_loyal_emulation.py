"""CPU checks for two native expert shader entry points."""
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engines.loyal.prepare import PLANES, SLOT, slices, step_lut
from references.loyal import LEVELS, projections
from references.loyal_kernel import routed
from references.loyal_kernel.check import build, check_projection


@unittest.skipUnless(os.environ.get('BONAIRE_LOYAL_CLANG'), 'set BONAIRE_LOYAL_CLANG for the CPU shim')
class ShaderEmulation(unittest.TestCase):
    def test_wave_reduction_and_multi_slot_indexing(self):
        rng = np.random.default_rng(42)
        with tempfile.TemporaryDirectory() as folder:
            fn = build(Path(folder), os.environ['BONAIRE_LOYAL_CLANG'])
            experts = [0, 63, 65, 130, 196]
            bank = np.full((len(experts), SLOT), 255, dtype=np.uint8)
            for proj, (_, cols, *_) in PLANES.items():
                for slot, expert in zip(bank, experts):
                    (t, _, nt), (s, _, ns), (r, _, nr) = slices(proj, expert)
                    slot[t:t+nt] = rng.integers(0, 243, nt, dtype=np.uint8)
                    slot[s:s+ns].view('<f2')[:] = rng.uniform(0, 0.1, ns // 2)
                    slot[r:r+nr] = rng.integers(0, 256, nr, dtype=np.uint8)
                signs = rng.choice([-1, 1], cols)
                result = check_projection(fn, bank, experts, proj, signs, step_lut(LEVELS), rng)
                self.assertEqual({case['phase'] for case in result}, set(range(5)))
                for case in result:
                    self.assertLess(case['fast']['relative_l2'], 1e-6)
                    self.assertLess(case['fp32']['relative_l2'], 2e-6)
                    self.assertLess(case['bf16']['relative_l2'], 0.01)

    @patch.object(routed, 'LAYERS', 1)
    @patch.object(routed, 'EXPERTS', 8)
    def test_routed_batch_against_weight_side_unpack(self):
        rng = np.random.default_rng(42)
        with tempfile.TemporaryDirectory() as folder:
            cache = Path(folder)
            bank = rng.integers(0, 243, (8, SLOT), dtype=np.uint8)
            assets = {'steps.f32': step_lut(LEVELS).tobytes()}
            for rows, cols, _, offset, _ in PLANES.values():
                size = rows * cols // 128
                scales = bank[:, offset:offset+size].view('<f2')
                scales[:] = rng.uniform(0, 0.02, scales.shape)
                assets[f'signs-{cols}.f32'] = rng.choice([-1, 1], cols).astype('<f4').tobytes()
            assets['slots.sha256'] = b''.join(hashlib.sha256(slot).digest() for slot in bank)
            for name, data in assets.items():
                (cache / name).write_bytes(data)
            bank.tofile(cache / 'experts.bin')
            hashes = {k: hashlib.sha256(v).hexdigest() for k, v in assets.items()}
            (cache / 'receipt.json').write_text(json.dumps(dict(
                revision=routed.REVISION, source_roundtrip=True, sha256=hashes)))
            with self.assertRaises(ValueError):
                routed.Routed(cache)
            with patch.object(routed, 'ASSETS', hashes):
                model = routed.Routed(cache)
            x = rng.standard_normal((2, 2048), dtype=np.float32)
            ids = np.stack([np.arange(8), np.arange(7, -1, -1)])
            weights = np.zeros((2, 8), dtype=np.float32)
            weights[:, 0] = 0.25
            weights[:, 3] = 0.75
            result = model(0, x, ids, weights)
            np.testing.assert_array_equal(result[:1], model(0, x[:1], ids[:1], weights[:1]))

            def reference(e, name, vector):
                rows, cols, *_ = PLANES[name]
                data = [bank[e, start:start+n] for start, _, n in slices(name, e)]
                data[1] = data[1].view('<f2')
                return projections(*data, model.signs[cols], vector,
                                   phase=e * rows * cols % 5)['fp32']

            expected = np.zeros_like(x)
            for i, j in zip(*np.nonzero(weights)):
                e = ids[i, j]
                gate, up = np.split(reference(e, 'gate_up_proj', x[i]), 2)
                h = gate / (1 + np.exp(-gate)) * up
                expected[i] += weights[i, j] * reference(e, 'down_proj', h)
            error = np.linalg.norm(result - expected) / np.linalg.norm(expected)
            self.assertLess(error, 2e-6)
            with self.assertRaises(ValueError):
                model(0, x, ids * 0, weights)
