"""Audit choices in source order without a tokenizer or model weights."""
import json
from pathlib import Path
import unittest

from references import loyal_panel as panel

EV = Path(__file__).resolve().parents[1]/"qualification/evidence/2026-12-21/loyal"


class Panel(unittest.TestCase):
    def setUp(self):
        self.rows = list(map(json.loads,(EV/"cycles/decision.jsonl").read_text().splitlines()))

    def test_receipt(self):
        r = json.loads((EV/"cycles/decision.json").read_bytes())
        self.assertEqual(panel.evaluate(self.rows),r["report"])
        self.assertEqual(sum(row["positions"] for row in self.rows),r["positions"])
        self.assertEqual(sum(row["expert_bytes"] for row in self.rows),r["logical_expert_bytes"])
        self.assertFalse(r["console_qualified"])

    def test_pairing(self):
        lookup = {(r["task"],r["lane"],r["rotation"]):r for r in self.rows}
        first = json.loads((EV/"cycles/choices.json").read_bytes())
        for item in first["results"]:
            for i,run in enumerate(item["runs"]):
                repeated = lookup[item["task"],i,i]
                self.assertEqual(run["choice"],repeated["greedy"])
                self.assertEqual(run["positions"],repeated["positions"])
                self.assertEqual(run["expert_bytes"],repeated["expert_bytes"])

    def test_dense(self):
        pair = json.loads((EV/"dense-choices/paired.json").read_bytes())
        self.assertFalse(pair["console_qualified"])
        models = list(pair["models"].values())
        self.assertEqual(len(models),2)
        self.assertNotEqual(models[0]["model_sha256"],models[1]["model_sha256"])
        for i,(l,r) in enumerate(zip(*(m["results"] for m in models),strict=True)):
            self.assertEqual(l["prompt_ids"],r["prompt_ids"])
            self.assertEqual(l["greedy"],r["greedy"])
            self.assertEqual(l["correct"],"ABCD"[-panel.task(i,0,0)[1]])
            self.assertEqual(l["task"],panel.CASES[i][0])

    def test_corruption(self):
        for key,value in (("duplicate", None),("offset",9),("greedy",7),
                          ("rotation",9),("forced",9),("letter_logits",[float("nan")]*4)):
            if key == "duplicate":
                tampered = [self.rows[1]]+self.rows[1:]
            else:
                tampered = [dict(self.rows[0],**{key:value})]+self.rows[1:]
            with self.assertRaises(ValueError):
                panel.evaluate(tampered)

    def test_three_of_four(self):
        self.assertIsNone(panel.select([None,None,2,2]))
        self.assertIsNone(panel.select([1,1,2,2]))
        self.assertEqual(panel.select([3,None,3,3]),3)
