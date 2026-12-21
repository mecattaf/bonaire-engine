"""Small trace tests and cross-checks of the guarded Jaguar experiments."""

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np

from engines.loyal.pups.lab import write_inputs
from engines.loyal.pups.replay import batches, measure

EV = Path(__file__).resolve().parents[1] / "qualification/evidence/2026-12-21/loyal"
NATIVE = EV / "native"


class RankTest(unittest.TestCase):
    def test_trace_order_and_corruption(self):
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            sample = [{"chunk": 2}, {"positions": 3}, {"positions": 4}]
            (folder / "x.results").write_text("".join(json.dumps(x) + "\n" for x in sample))
            rows = np.tile(np.arange(256, dtype=np.uint8), (160, 1))
            rows[80] = rows[80, ::-1]
            rows.tofile(folder / "x.ranks")
            trace, steps, _ = batches(folder, "x")
            self.assertEqual(steps, 1)
            self.assertEqual([x.shape[1] for x in trace], [2, 1, 1])
            self.assertEqual(trace[1][0, 0, 0], 255)
            rows[80, 0] = 0
            rows.tofile(folder / "x.ranks")
            with self.assertRaises(ValueError):
                batches(folder, "x")
            rows[:-1].tofile(folder / "x.ranks")
            with self.assertRaises(ValueError):
                batches(folder, "x")

    def test_no_repeated_io_for_resident_routes(self):
        one = np.tile(np.arange(256, dtype=np.uint8), (40, 1, 1))
        prompt = np.repeat(one, 64, axis=1)
        for policy in ("lru", "admit", "segmented", "global-decay", "hybrid"):
            stats = measure([prompt, prompt, one, one], 2, 320, policy)
            self.assertEqual(stats["prompt_misses"], 320, policy)
            self.assertEqual(stats["decode_misses"], 0, policy)
        with self.assertRaises(ValueError):
            measure([one], 0, 320, "admit")

    def test_four_roles(self):
        measured = json.loads((NATIVE / "measured.json").read_text())
        final = json.loads((NATIVE / "final.json").read_text())
        self.assertFalse(final["console_qualified"])
        self.assertEqual(final["totals"]["prompt"] + final["totals"]["decode"], 788)
        self.assertEqual(final["totals"]["input_reads"], 450)
        for role, run in final["roles"].items():
            for field in ("top5_sha256", "logits_sha256", "ranks_sha256"):
                for policy in ("lru", "admit", "segmented"):
                    self.assertEqual(run[field], measured["roles"][role][policy][field])
            for field in ("prompt_experts", "decode_experts"):
                self.assertEqual(run[field], measured["roles"][role]["admit"][field])

    def test_handoff_prompt_integrity(self):
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            write_inputs(folder, EV)
            manifest = (NATIVE / "SHA256SUMS").read_text()
            for item in ("coding.u32", "one.u32"):
                digest = hashlib.sha256((folder / item).read_bytes()).hexdigest()
                self.assertIn(f"{digest}  {item}\n", manifest)
        self.assertFalse(
            json.loads((NATIVE / "transfer-native.json").read_text())["console_qualified"]
        )
        self.assertTrue(json.loads((NATIVE / "recall-native.json").read_text())["exact_digits"])
