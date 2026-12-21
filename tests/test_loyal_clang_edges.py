# SPDX-License-Identifier: GPL-3.0-only
"""Read-only checks for the pinned C++ member-call evidence."""
import json
import os
from pathlib import Path
import unittest

from references.loyal_memory import clang_edges as clang

ROOT = Path(__file__).resolve().parents[1]
RECEIPT = json.loads((ROOT / "qualification/evidence/2026-12-21/loyal/clang/cards.json").read_bytes())
EDGES = RECEIPT["edges"]


class ClangEdgesTest(unittest.TestCase):
    def test_receipt_identity(self):
        self.assertEqual(RECEIPT["revision"], clang.REVISION)
        self.assertEqual(RECEIPT["layout_sha256"], clang.LAYOUT)
        self.assertEqual(RECEIPT["source_sha256"], clang.SOURCE)
        self.assertEqual(RECEIPT["flags"], clang.FLAGS)
        self.assertFalse(RECEIPT["console_qualified"])
        self.assertEqual(len(EDGES), 50)
        self.assertEqual(len({(e["callsite"]["path"], e["callsite"]["start"]) for e in EDGES}), 50)
        self.assertEqual(len({(e["callsite"]["path"], e["callsite"]["line"]) for e in EDGES}), 36)

    def test_overload_and_nested_call_targets(self):
        def targets(path, line):
            return [(e["callsite"]["column"], e["callee"]["symbol"], e["callee"]["line"])
                    for e in EDGES if (e["callsite"]["path"], e["callsite"]["line"]) == (clang.BASE + path, line)]
        self.assertEqual(targets("trial.cpp", 148), [(19, "Mix::add", 99), (40, "Attention::run", 164)])
        self.assertEqual(targets("trial.cpp", 151), [(19, "Mix::add", 99), (38, "Delta::run", 107)])
        self.assertEqual(targets("trial.cpp", 170), [(22, "Weights::project", 151)])
        self.assertEqual(targets("graph.h", 64), [(19, "Weights::project", 147), (55, "Weights::project", 147)])
        row = next(e for e in EDGES if e["callsite"]["path"].endswith("weights.h"))
        self.assertEqual(row["caller"]["symbol"], row["callee"]["symbol"])
        self.assertNotEqual(row["caller"]["signature"], row["callee"]["signature"])

    def test_lambda_scope(self):
        self.assertEqual(sum(e["in_lambda"] for e in EDGES), 7)
        fetch = [e for e in EDGES if e["callee"]["symbol"] == "Engram::fetch"]
        self.assertEqual([e["callsite"]["line"] for e in fetch], [120, 140])
        self.assertTrue(all(e["in_lambda"] and e["caller"]["symbol"] == "Model::append" for e in fetch))

    def test_byte_anchor(self):
        raw = "/* π */ f();\n".encode()
        loc = dict(offset=raw.index(b"f"), tokLen=1, col=10, line=1)
        self.assertEqual(clang.anchor("foo", raw, loc, "f")["end"], 10)
        for key, wrong in (("line", 2), ("col", 9), ("offset", 8), ("tokLen", 2), ("file", "other")):
            with self.assertRaises(ValueError):
                clang.anchor("foo", raw, {**loc, key: wrong}, "f")

    def test_missing_and_duplicate_classes(self):
        with self.assertRaisesRegex(ValueError, "missing classes"):
            clang.classes([])
        part = b'    {\n      "kind": "CXXRecordDecl",\n      "name": "Model",\n      "completeDefinition": true\n    },\n'
        with self.assertRaisesRegex(ValueError, "ambiguous class"):
            clang.classes((part * 2).splitlines(keepends=True))

    @unittest.skipUnless(os.getenv("PUPS_CLANG_ROOT"), "requires pinned source archive and layout")
    def test_every_source_anchor(self):
        data = clang.inputs(Path(os.environ["PUPS_CLANG_ROOT"]))
        for path, digest in RECEIPT["sha256"].items():
            self.assertEqual(clang.sha256(data[path]).hexdigest(), digest)
        for edge in EDGES:
            for field in ("caller", "callee", "callsite"):
                loc = edge[field]
                path = loc["path"]
                name = (loc.get("symbol") or edge["callee"]["symbol"]).split("::")[-1]
                pos = dict(offset=loc["start"], tokLen=loc["end"] - loc["start"],
                           col=loc["column"], line=loc["line"])
                self.assertEqual(clang.anchor(path, data[path], pos, name)["text"], loc["text"])
                if field != "callsite":
                    self.assertLess(loc["definition_start"], loc["start"])
                    self.assertGreater(loc["definition_end"], loc["end"])
                    self.assertEqual(data[path][loc["definition_end"] - 1], ord("}"))
