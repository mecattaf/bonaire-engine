# SPDX-License-Identifier: GPL-3.0-only
"""Standalone bridge checks. Only the optional test needs the public checkpoint."""
import json
import os
from pathlib import Path
import tempfile
import unittest

import numpy as np

from references.loyal_memory import bridge as b


EVIDENCE = (Path(__file__).resolve().parents[1] /
            "qualification/evidence/2026-12-21/loyal/bridge/check.json")


def zeros():
    return {k: np.broadcast_to(np.float32(0), shape) for k, shape in b.schema().items()}


class BridgeTests(unittest.TestCase):
    def test_trained_slots(self):
        self.assertEqual(b.slots(1, 2), (0, 0))
        self.assertEqual(b.slots(1, 3), (0, 1))
        self.assertEqual(b.slots(2, 3), (1, 0))
        for pair in [(0, 1), (0, 2), (2, 2), (3, 3), (1, 4), (True, 2)]:
            with self.assertRaises(ValueError):
                b.slots(*pair)

    def test_invalid_weights(self):
        weights = zeros()
        self.assertEqual(len(weights), 46)
        self.assertEqual(sum(v.size for v in weights.values()), 12812288)
        with self.assertRaises(ValueError):
            b.Bridge({})
        weights["workspace_entry.entry_a"] = weights["workspace_entry.entry_a"].T
        with self.assertRaises(ValueError):
            b.Bridge(weights)
        with tempfile.TemporaryDirectory() as work:
            fake = Path(work)/"fake"
            fake.write_bytes(b"bad")
            with self.assertRaises(ValueError):
                b.pinned(fake, 3, b.CONFIG)

    def test_zero_and_guards(self):
        mod = b.Bridge(zeros())
        x, old = b.synthetic()
        np.testing.assert_array_equal(mod.entry(x, old, 1, 3), x)
        for layer in b.MIXERS:
            np.testing.assert_array_equal(mod.mix(layer, x, old, 2, 3), x)
        with self.assertRaises(ValueError):
            mod.mix(14, x, old, 1, 3)
        for bad in (x.astype(np.float64), x.reshape(2, -1), x[:1], x*np.nan):
            with self.assertRaises(ValueError):
                mod.entry(bad, old, 1, 3)

    def test_per_stream_and_horizon(self):
        weights = zeros()
        key = "workspace_entry.g_state_rem"
        table = weights[key].copy()
        table[1, 2, :] = np.arctanh(.25)
        weights[key] = table
        key = "cross_pass_mixers.23.dkappa_pass"
        table = weights[key].copy()
        table[1, 0, :] = np.arctanh(-.5)
        weights[key] = table
        mod = b.Bridge(weights)
        x = np.ones(b.SHAPE, dtype=np.float32)
        old = -x
        expected = x.copy()
        expected[2] = .5
        np.testing.assert_allclose(mod.entry(x, old, 1, 3), expected, atol=1e-6)
        np.testing.assert_array_equal(mod.entry(x, old, 1, 2), x)
        expected = x.copy()
        expected[0] = .5
        np.testing.assert_allclose(mod.mix(23, x, old, 2, 3), expected, atol=1e-6)
        np.testing.assert_array_equal(mod.mix(23, x, old, 1, 3), x)

    def test_receipt(self):
        report = json.loads(EVIDENCE.read_bytes())
        self.assertEqual((report["config_sha256"], report["weights_sha256"]), (b.CONFIG, b.WEIGHTS))
        self.assertFalse(report["console_qualified"])
        self.assertEqual(report["payload_bytes"], 51249152)
        checks = report["results"]
        self.assertEqual([(r["total"], r["extra_pass"], r["before_layer"]) for r in checks],
                         [(t, p, l) for t, p in ((2, 1), (3, 1), (3, 2))
                          for l in (12, 15, 19, 23, 27)])
        for row in checks:
            self.assertLess(row["max_abs_error"], 1e-5)
            self.assertGreater(row["relative_l2_change"], 0)

    @unittest.skipUnless(os.environ.get("PUPS_BRIDGE_DIR"), "requires pinned FP32 bridge")
    def test_published(self):
        root = Path(os.environ["PUPS_BRIDGE_DIR"])
        mod = b.Bridge.load(root/"ckpt_best.json", root/"ckpt_best.safetensors")
        expected = json.loads(EVIDENCE.read_bytes())
        report = b.audit(mod)
        for a, e in zip(report["results"], expected["results"], strict=True):
            self.assertAlmostEqual(a["relative_l2_change"], e["relative_l2_change"], places=6)
        x, old = b.synthetic()
        keep = x.copy(), old.copy()
        # A change in the other batch item cannot affect an independent token.
        np.testing.assert_allclose(mod.entry(x[0], old[0], 1, 3),
                                   mod.entry(x, old, 1, 3)[0], rtol=0, atol=1e-5)
        np.testing.assert_array_equal(x, keep[0])
        np.testing.assert_array_equal(old, keep[1])
