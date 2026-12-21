# SPDX-License-Identifier: GPL-3.0-only
"""Independent audit of saved impact v1 results. No branch program required."""
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import tempfile
import unittest

from references.loyal_memory import prepare


ROOT = Path(__file__).resolve().parents[1]/"qualification/evidence/2026-12-21/loyal"
V1_KYTHE = "3d8fef31fb9cadfd61e1d6eb841fd873109c62676d165b7ed4ddde5eee2a713a"
KEYS = {"kythe": ["505", "687", "244", "2518", "2746", "2785", "383", "710"],
        "clang": ["132", "148", "148", "151", "37", "170", "121", "129"]}


class Impact(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw = (ROOT/"impact/impact.jsonl").read_bytes()
        cls.digest = sha256(raw).hexdigest()
        cls.header, *cls.batches = map(json.loads, raw.splitlines())

    def test_pins_and_join_count_correction(self):
        self.assertEqual(self.digest, "204ad894e2e0cd64ed1c7c7167d044d8d890bb07a2660526c63c4171bc2fe1e3")
        self.assertEqual(self.header["binary"], "9df4bd0b987bcd8380c3a7cd57e70ded6aa4cf1f609cf4f7fdb1c19faf835862")
        self.assertFalse(self.header["console_qualified"])
        current = (ROOT/"kythe/cards.json").read_bytes()
        self.assertEqual(current.count(b'"joined": 418'), 1)
        prior = current.replace(b'"joined": 418', b'"joined": 398')
        self.assertEqual(sha256(prior).hexdigest(), V1_KYTHE)
        # Reconstruct the historical input in memory. Do not relax the current loader.
        historical = self.header["plans"]["kythe"]
        self.assertEqual(historical["cards_sha256"], V1_KYTHE)
        self.assertEqual(list(prepare.packets(json.loads(prior), "kythe")), historical["tasks"])
        self.assertEqual(prepare.plans(ROOT, "kythe"), dict(historical, cards_sha256=sha256(current).hexdigest()))
        self.assertEqual(prepare.plans(ROOT, "clang"), self.header["plans"]["clang"])
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            (folder/"kythe").mkdir()
            (folder/"kythe/cards.json").write_bytes(prior)
            with self.assertRaisesRegex(ValueError, "changed graph"):
                prepare.plans(folder, "kythe")

    def test_plan_and_columns(self):
        for group, answers in KEYS.items():
            items = self.header["plans"][group]["tasks"]
            self.assertEqual([t["expected"] for t in items], answers)
            for i, t in enumerate(items):
                self.assertEqual((t["group"], t["family"]), (group, i//2))
                self.assertEqual(t["expected"], t["options"][i%2])
                self.assertEqual(t["rows"]["none"], [])
                self.assertEqual(len(t["rows"]["slice"]), len(t["rows"]["text"]))
                self.assertEqual(t["rows"]["map"], items[0]["rows"]["map"])
                self.assertEqual(len(t["rows"]["map"]), 10)
                # The slice covers both candidates and is independent of which one is requested.
                self.assertEqual(t["rows"]["slice"], items[i^1]["rows"]["slice"])
                for mode in prepare.MODES:
                    self.assertEqual(prepare.prompt(t, mode),
                                     prepare.prompt(dict(t, expected="wrong"), mode))
        items = self.header["plans"]["clang"]["tasks"]
        self.assertIn("148:19", items[1]["question"])
        self.assertIn("graph.h:99", items[1]["question"])
        self.assertIn("148:40", items[2]["question"])
        self.assertIn("graph.h:164", items[2]["question"])
        self.assertEqual(items[1]["expected"], items[2]["expected"])

    def test_scores_and_exact_grading(self):
        self.assertEqual([(b["group"], b["mode"]) for b in self.batches], [
            ("kythe", "none"), ("clang", "map"), ("kythe", "text"), ("clang", "slice"),
            ("kythe", "slice"), ("clang", "text"), ("kythe", "map"), ("clang", "none")])
        counts = {}
        scores = sha256()
        for b in self.batches:
            group, mode = b["group"], b["mode"]
            header = b["header"]
            self.assertFalse(header["console_qualified"])
            self.assertEqual((header["slots"], header["state_bytes"]), (2618, 66175712))
            self.assertEqual(b["split"], 320 if mode == "map" else 56)
            self.assertLessEqual(b["split"], b["common"])
            self.assertEqual(header["prefix_expert_bytes"]+sum(r["expert_bytes"] for r in b["runs"]),
                             b["expert_bytes"])
            questions = self.header["plans"][group]["tasks"]
            passed, valid = [], []
            for t, r in zip(questions, b["runs"], strict=True):
                self.assertEqual(t["family"], r["family"])
                self.assertRegex(r["prompt_sha256"], r"^[0-9a-f]{64}$")
                self.assertRegex(r["scores_sha256"], r"^[0-9a-f]{64}$")
                scores.update(bytes.fromhex(r["scores_sha256"]))
                self.assertTrue(1 < len(r["ids"]) <= 12)
                self.assertTrue(r["stopped"])
                self.assertEqual(r["ids"][-1], 248046)
                # These specific outputs contain only ASCII digits and colons.
                self.assertTrue(all(15 <= i <= 25 for i in r["ids"][:-1]))
                answer = "".join(chr(i+33) for i in r["ids"][:-1])
                self.assertEqual(r["output"], answer)
                self.assertEqual(r["correct"], answer == t["expected"])
                self.assertEqual(r["valid"], answer in t["options"])
                passed.append(r["correct"])
                valid.append(r["valid"])
            pairs = sum(a and b for a, b in zip(passed[::2], passed[1::2]))
            counts[group, mode] = (sum(passed[:6]), sum(passed[6:]), sum(valid), pairs)
        self.assertEqual(counts, {
            ("kythe", "none"): (2,1,6,0), ("kythe", "text"): (3,2,8,1),
            ("kythe", "slice"): (3,1,8,0), ("kythe", "map"): (5,1,8,2),
            ("clang", "none"): (2,1,8,0), ("clang", "text"): (6,2,8,4),
            ("clang", "slice"): (6,2,8,4), ("clang", "map"): (4,2,6,2)})
        self.assertEqual(scores.hexdigest(), "c52d0ee3a04cf49a88dc6bab8c2d5ecc0d949dcc50f1cffb449040b1ac519898")
        left, right = self.batches[1]["runs"][::2][:2]
        self.assertEqual([left["output"], right["output"]], ["148:19", "148:40"])
        self.assertFalse(left["valid"] or right["valid"] or left["correct"] or right["correct"])

    def test_identical_cues(self):
        seen = {}
        for b in self.batches:
            items = self.header["plans"][b["group"]]["tasks"]
            for t, r in zip(items, b["runs"], strict=True):
                content = prepare.prompt(t, b["mode"])
                result = (r["prompt_sha256"], r["scores_sha256"], r["ids"])
                self.assertEqual(seen.setdefault(content, result), result)
        self.assertEqual(len(seen), 53)
        self.assertEqual(len({v[0] for v in seen.values()}), len(seen))

    @unittest.skipUnless(os.environ.get("PUPS_IMPACT_SOURCE"), "requires pinned Pups tokenizer and template")
    def test_rendered_token_identity(self):
        from references.loyal_facts import render
        encode, tok = render(Path(os.environ["PUPS_IMPACT_SOURCE"]))
        for b in self.batches:
            items = self.header["plans"][b["group"]]["tasks"]
            prompts = []
            for t, r in zip(items, b["runs"], strict=True):
                ids = encode(prepare.prompt(t, b["mode"]))
                prompts.append(ids)
                self.assertEqual(len(ids), r["positions"])
                raw = struct.pack(f"<{len(ids)}I", *ids)
                self.assertEqual(sha256(raw).hexdigest(), r["prompt_sha256"])
                self.assertEqual(tok.decode(r["ids"][:-1], skip_special_tokens=False).strip(), r["output"])
            self.assertEqual(len(os.path.commonprefix(prompts)), b["common"])
