"""Independent checks on tool parsing, prefix identity and lab observations."""
import json
from pathlib import Path
import unittest

from references.loyal_calculator import CASES, parse_call
from references.loyal_turn import check_prefix

HERE = Path(__file__).resolve().parents[1]/"qualification/evidence/2026-12-21/loyal/cycles"


def records(name):
    header,*body = map(json.loads,(HERE/name).read_text().splitlines())
    if header["console_qualified"]:
        raise ValueError("lab only")
    return body


class Tools(unittest.TestCase):
    def test_strict_call(self):
        message = ("<tool_call>\n<function=multiply>\n<parameter=b>\n7\n</parameter>\n"
                   "<parameter=a>\n12\n</parameter>\n</function>\n</tool_call>")
        self.assertEqual(parse_call(message),{"b":7,"a":12})
        for bad in (message.replace(">\n12",">\n1+2"), message*2,
                    message.replace("=b","=a"),message.replace("multiply","other"),
                    message.replace("12","1234567890"),message+" unexpected"):
            self.assertIsNone(parse_call(bad))

    def test_only_exact_ids_and_stop_position(self):
        record = {"ids":[7,248046],"snapshot":{"tokens":3}}
        check_prefix([1,2],record,[1,2,7,248046,8])
        for bad in ([2,1,7,248046],[1,2,8,248046],[1,2,7,3],[1,2,7]):
            with self.assertRaises(ValueError):
                check_prefix([1,2],record,bad)

    def test_exact_oracle(self):
        rows = records("calculator.jsonl")
        self.assertEqual(len(rows),12)
        self.assertEqual({(tuple(r["inputs"]),r["method"],r["seed"]) for r in rows},
                         {(case,m,s) for case in CASES for m,s in
                          (("direct",None),("calculator",None),("calculator",37))})
        for row in rows:
            a,b = row["inputs"]
            self.assertEqual(a*b,row["expected"])
            answer = row.get("second",row["first"])
            if row["method"] == "calculator":
                self.assertEqual(sorted(parse_call(row["first"]["text"]).values()), sorted([a,b]))
            self.assertEqual(row["passed"],answer["completed"] and answer["text"].strip()==str(a*b))

    def test_interrupted_tool_round_trip(self):
        rows = records("turns.jsonl")
        self.assertEqual(len(rows),8)
        self.assertEqual({(tuple(r["inputs"]),r["seed"]) for r in rows},
                         {(case,s) for case in CASES for s in (None,37)})
        for r in rows:
            first,second = r["first"],r["second"]
            self.assertTrue(r["passed"])
            self.assertEqual(second["text"],str(r["inputs"][0]*r["inputs"][1]))
            self.assertEqual(first["prompt"]+len(first["ids"])-1,first["snapshot"]["tokens"])
            self.assertEqual(second["snapshot"]["expert_bytes_before"],0)
            for key in ("bytes","tokens","sha256"):
                self.assertEqual(first["snapshot"][key],second["snapshot"][key])
            for key in ("ids","prompt_sha256","scores_sha256"):
                self.assertEqual(second[key],second["control"][key])
            self.assertLess(second["expert_bytes"],second["control"]["expert_bytes"])

    def test_state_receipts(self):
        small = json.loads((HERE/"snapshot.json").read_bytes())
        large = json.loads((HERE/"recall.json").read_bytes())
        self.assertEqual(large["positions"],16384)
        self.assertEqual(large["answer"],large["expected"])
        self.assertEqual(len(small["rejections"]),6)
        for group in [large,*small["roles"].values()]:
            for key in ("all_logits_sha256","continuation_ranks_sha256"):
                self.assertEqual(group["fresh"][key],group["resumed"][key])
            self.assertEqual(group["resumed"]["snapshot"]["expert_bytes_before"],0)
        self.assertEqual(len({r["resumed"]["snapshot"]["sha256"]
                              for r in small["roles"].values()}),1)
