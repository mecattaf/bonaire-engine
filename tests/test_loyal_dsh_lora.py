# SPDX-License-Identifier: GPL-3.0-only
"""Public layout tests and optional isolated Strix probe. No hub requests."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

import numpy as np
from references.loyal_memory import dsh_lora as d

EV = d.EVIDENCE / "dsh"


def load(name):
    return json.loads((EV / name).read_bytes())


class DshLoraTests(unittest.TestCase):
    def test_exact_packed_order(self):
        layout = d.layout()
        self.assertEqual(len(layout), 80)
        self.assertEqual(next(iter(layout)), d.PREFIX + "11.self_attn.k_proj.lora_A.weight")
        self.assertEqual(list(layout.values())[-1]["data_offsets"][1]+d.HEADER, d.SIZE)
        self.assertEqual(load("adapter.json")["weights_sha256"], d.WEIGHTS)
        self.assertEqual(load("adapter.json")["scalars"], (d.SIZE-d.HEADER)//4)
        header = dict(__metadata__={"format": "pt"}, **layout)
        self.assertEqual(d.parse(json.dumps(header)), layout)
        for key, value in (("shape", [2048, 32]), ("dtype", "BF16"), ("data_offsets", [4, 262148])):
            bad = dict(header)
            name = next(iter(layout))
            bad[name] = {**header[name], key: value}
            with self.assertRaises(ValueError):
                d.parse(json.dumps(bad))

    def test_projection_energy(self):
        rng = np.random.default_rng(42)
        a, b = rng.normal(size=(32, 96)), rng.normal(size=(64, 32))
        self.assertAlmostEqual(d.energy(a, b)/np.square(2*b@a).sum(), 1.)
        self.assertAlmostEqual((d.energy(a, b[:32])+d.energy(a, b[32:]))/d.energy(a, b), 1.)

    def test_paired_native_receipts(self):
        hashes, reads = {}, {}
        for mode in ("stock", "zero", "real"):
            rows = list(map(json.loads, (EV / (mode+".jsonl")).read_text().splitlines()))
            self.assertEqual(len(rows), 5)
            self.assertEqual(rows[0]["slots"], 2618)
            self.assertEqual(rows[0]["scope"], "Strix lab, synthetic telemetry")
            self.assertEqual([r["positions"] for r in rows[2::2]], [54, 55])
            self.assertEqual([r["top5"][0] for r in rows[2::2]], [292, 271])
            self.assertTrue(all(r["console_qualified"] is False for r in rows[2::2]))
            hashes[mode] = [r["scores_sha256"] for r in rows[1::2]]
            reads[mode] = rows[2]["expert_bytes_total"]
        self.assertEqual(hashes["stock"], hashes["zero"])
        self.assertEqual(reads["stock"], reads["zero"])
        self.assertTrue(all(a != b for a,b in zip(hashes["stock"], hashes["real"], strict=True)))
        self.assertEqual(reads["real"]-reads["stock"], 4*850688)
        self.assertTrue(load("binary.json")["passed"])

    @unittest.skipUnless(os.getenv("PUPS_DSH_FIXTURE"), "requires pinned Strix lab fixture")
    def test_runtime_acceptance_and_rejections(self):
        root = Path(os.environ["PUPS_DSH_FIXTURE"])
        self.assertEqual(d.audit(root), load("adapter.json"))

        def probe(mode, status, **env):
            opts = dict(PUPS_DSH_DIR=str(root), PUPS_DSH_MODE=mode)
            r = subprocess.run([root / "test-pups", "--check"], capture_output=True,
                               env={**opts, **env}, timeout=30)
            self.assertEqual(r.returncode, status, r.stderr)
            if status:
                self.assertEqual(r.stdout, b"")
            else:
                self.assertEqual(json.loads(r.stdout), load(mode+".check.json"))

        probe("zero", 0)
        probe("real", 0)
        probe("maybe", 2)
        probe("real", 2, PUPS_SAVE="disabled")
        probe("real", 40, TEST_HOT="1")
        with tempfile.TemporaryDirectory() as folder:
            config = Path(folder) / "adapter_config.json"
            config.write_bytes(b" "*1149)
            probe("real", 3, PUPS_DSH_DIR=folder)
            config.write_bytes((root / "adapter_config.json").read_bytes())
            with (Path(folder) / "adapter_model.safetensors").open("xb") as fake:
                fake.truncate(d.SIZE)
            probe("real", 3, PUPS_DSH_DIR=folder)
