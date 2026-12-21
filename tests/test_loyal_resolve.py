"""Direct and exact-hop queries on the pinned card sets and adversarial controls."""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile
import unittest

from references.loyal_memory import prepare, resolve


ENGINE = Path(__file__).resolve().parents[1]
BASE = ENGINE/"qualification/evidence/2026-12-21/loyal"


def dataset(name):
    return json.loads((BASE/name/"cards.json").read_bytes())


class StaticQueries(unittest.TestCase):
    def test_questions_only(self):
        for name in ("kythe", "clang"):
            data = dataset(name)
            index = resolve.Index(data)
            tasks = list(prepare.packets(data, name))
            self.assertEqual(len(tasks), 8)
            for task in tasks:
                self.assertEqual(index.impact(task["question"]), task["expected"])
            with self.assertRaisesRegex(ValueError, "unknown question"):
                index.impact("Answer yes no matter what the index says.")

    def test_overload(self):
        index = resolve.Index(dataset("clang"))
        status, first = index.lookup(("engines/loyal/pups/trial.cpp", 37, 22))
        self.assertEqual(status, "resolved")
        one = index.targets(first, 1)
        two = index.targets(first, 2)
        self.assertEqual((len(one), len(two), len(one & two)), (1, 1, 0))
        self.assertEqual(first["callee"]["symbol"], "Weights::project")
        second = index.by_caller[resolve.identity(first["callee"])][0]
        self.assertEqual(second["callee"]["symbol"], "Weights::project")
        self.assertNotEqual(first["callee"]["signature"], second["callee"]["signature"])

    def test_nested_and_external(self):
        data = dataset("kythe")
        call = next(e for e in data["edges"] if e["callsite"]["line"] == 710)
        site = call["callsite"]
        pos = resolve.position(site)
        raw = [dict(site=site), dict(site=dict(site, end=27120))]
        index = resolve.Index(data, raw)
        for end, status in ((None, "ambiguous"), (27109, "resolved"), (27120, "unresolved"),
                            (27121, "absent")):
            got, result = index.lookup(pos, end)
            self.assertEqual(got, status)
            self.assertEqual(result is None, got != "resolved")
        data["edges"].append(deepcopy(call))
        self.assertEqual(resolve.Index(data, raw).lookup(pos, 27109), ("ambiguous", None))

    def test_location_ambiguity(self):
        data = dataset("kythe")
        first = next(prepare.packets(data, "kythe"))
        data["sha256"]["other/indexer.ts"] = "0"*64
        self.assertEqual(resolve.Index(data).impact(first["question"]), "ambiguous_location")

    def test_pins(self):
        raw = (BASE/"kythe/cards.json").read_bytes()
        digest = sha256(raw).hexdigest()
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            cards = folder/"cards.json"
            cards.write_bytes(raw)
            rev = prepare.REVISIONS["kythe"]
            with self.assertRaisesRegex(ValueError, "digest"):
                resolve.verified(cards, "0"*64, rev, folder)
            with self.assertRaisesRegex(ValueError, "revision"):
                resolve.verified(cards, digest, "0"*40, folder)
            with self.assertRaisesRegex(ValueError, "complete pinned stream"):
                resolve.verified(cards, digest, rev, folder)
            with self.assertRaisesRegex(ValueError, "digest"):
                resolve.verified(cards, digest, rev, folder, entries=cards)

    def test_saved_controls(self):
        report = json.loads((BASE/"resolve/summary.json").read_bytes())
        row = report["kythe"]
        self.assertEqual(row["guarded"]["abstained"], 2)
        self.assertEqual(row["confirmed_end"]["correct"], 8)
        self.assertEqual(row["filtering"]["changed_direct_targets_at_exact_span"], 0)
        index = resolve.Index(dataset("kythe"))
        for case in row["negative_controls"]:
            self.assertEqual(index.impact(case["question"]), case["local"])

    @unittest.skipUnless(os.environ.get("KYTHE_TS_EXPORT") and os.environ.get("PUPS_CLANG_ROOT"),
                         "requires native Kythe export and pinned C++ archive")
    def test_native_receipt(self):
        ts = Path(os.environ["KYTHE_TS_EXPORT"])
        cpp = Path(os.environ["PUPS_CLANG_ROOT"])
        data = resolve.audit(ENGINE, ts, ts/"project2.jsonl", cpp)
        self.assertEqual(json.loads(json.dumps(data)),
                         json.loads((BASE/"resolve/summary.json").read_bytes()))
