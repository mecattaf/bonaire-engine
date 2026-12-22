# SPDX-License-Identifier: GPL-3.0-only
"""Rank-eight file layout and control tests for the isolated Strix mixer."""
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest

EV = Path(__file__).resolve().parents[1] / "qualification/evidence/2026-12-21/loyal"


def synthetic():
    """Reconstruct mixer_probe.cpp's synthetic 'both' factors without a model."""
    def pair(inputs, outputs, seed):
        def sign():
            nonlocal seed
            seed ^= (seed << 13) & 0xffffffff
            seed ^= seed >> 17
            seed ^= (seed << 5) & 0xffffffff
            return 1 if seed & 1 else -1
        for j in range(8):
            for i in range(inputs):
                yield (int(i == j) if i < 8 else sign()) / (64 if inputs == 8192 else 16)
        for i in range(outputs):
            for j in range(8):
                yield (int(i == j) if i < 8 else sign()) / 16
    return struct.pack("<135168f", *pair(8192, 256, 17), *pair(256, 8192, 23))


class MixerLabTests(unittest.TestCase):
    def test_control_receipts(self):
        earlier = json.loads((EV / "mixer/check.json").read_bytes())
        lab = json.loads((EV / "mixer_lab/controls.json").read_bytes())
        self.assertEqual(len(synthetic()), 540672)
        self.assertEqual(sha256(synthetic()).hexdigest(), lab["synthetic_sha256"])
        self.assertEqual(lab["feature_sha256"], earlier["terminal_sha256"])
        self.assertEqual(lab["feature_mode"], "0600")
        self.assertEqual(lab["feature_bytes"], 8192*4)
        self.assertEqual(lab["slots"], 2618)
        self.assertEqual(lab["prompt_sha256"], earlier["prompt_sha256"])
        self.assertFalse(lab["console_qualified"])
        for arm in ("capture", "zero"):
            self.assertEqual(lab["scores"][arm], earlier["baseline_sha256"])
        self.assertEqual(lab["scores"]["synthetic"], earlier["controls"]["both"]["scores_sha256"])
        for arm, expected in lab["scores"].items():
            path = EV / "mixer_lab" / (arm+".jsonl")
            header, scores, step = map(json.loads, path.read_text().splitlines())
            self.assertEqual(header["scope"], lab["scope"])
            self.assertEqual(header["slots"], lab["slots"])
            self.assertEqual(step["positions"], 54)
            self.assertFalse(step["console_qualified"])
            self.assertEqual(scores["scores_sha256"], expected)

    @unittest.skipUnless(os.getenv("PUPS_MIXER_FIXTURE"), "requires isolated mixer probe")
    def test_rejections_before_model(self):
        binary = Path(os.environ["PUPS_MIXER_FIXTURE"]) / "test-pups"

        def denied(mode, status=3, lease="mock", steps="1", **env):
            opts = dict(PUPS_SLOTS="2618", PUPS_MIXER_MODE=mode)
            r = subprocess.run([binary, "missing", "missing", lease, "missing", steps],
                               env={**opts, **env}, timeout=10, capture_output=True)
            self.assertEqual(r.returncode, status, r.stderr)
            self.assertEqual(r.stdout, b"")
            self.assertNotIn(b"invalid prompt length", r.stderr)
            return r.stderr

        denied("zero", status=2, lease="live")
        denied("zero", status=40, TEST_HOT="1")
        denied("zero", PUPS_SLOTS="2701")
        denied("zero", PUPS_SAVE="disabled")
        denied("zero", PUPS_LOOP="1")
        denied("zero", PUPS_DSH_MODE="real")
        denied("zero", PUPS_FEATURE_PATH="ignored")
        denied("capture")
        denied("real")
        denied("unknown")
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "f32"
            denied("capture", steps="2", PUPS_FEATURE_PATH=str(p))
            self.assertFalse(p.exists())
            raw = synthetic()
            p.write_bytes(raw)
            denied("capture", PUPS_FEATURE_PATH=str(p))
            self.assertEqual(p.read_bytes(), raw)
            self.assertIn(b"checksum", denied("real", PUPS_MIXER_PATH=str(p), PUPS_MIXER_SHA="0"*64))
            for bad in (raw[:-4], raw+b"\0"*4, struct.pack("<f", float("nan"))+raw[4:],
                        struct.pack("<f", float("inf"))+raw[4:]):
                p.write_bytes(bad)
                denied("real", PUPS_MIXER_PATH=str(p), PUPS_MIXER_SHA=sha256(bad).hexdigest())
            link = Path(d) / "target"
            p.write_bytes(raw)
            link.symlink_to(p)
            denied("capture", PUPS_FEATURE_PATH=str(link))
            denied("real", PUPS_MIXER_PATH=str(link), PUPS_MIXER_SHA=sha256(raw).hexdigest())
