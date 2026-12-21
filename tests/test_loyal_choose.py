import json
import os
from pathlib import Path
import unittest

from references.loyal_memory import bare, choose, procedure as p

D=Path(__file__).resolve().parents[1]/"qualification/evidence/2026-12-21/loyal/procedure"


class Routes(unittest.TestCase):
    def test_strict_contracts(self):
        c=p.CASES[0]
        r=dict(text="move(left, right)",run=dict(completed=True))
        self.assertTrue(choose.check(c,r,"arguments"))
        self.assertFalse(choose.check(c,r,"exact"))
        r.update(text=c.expected)
        self.assertTrue(choose.check(c,r,"exact"))
        for bad in ["CALL "+c.expected,c.expected+"\nrun()",c.expected+"#text"]:
            self.assertFalse(choose.check(c,dict(r,text=bad),"syntax"))
        r["run"]["completed"]=False
        self.assertFalse(choose.check(c,r,"syntax"))
        with self.assertRaises(ValueError):
            choose.check(c,r,"unknown")
        with self.assertRaises(ValueError):
            bare.prompt(c,"unknown")

    def test_replay(self):
        data=choose.load(D)
        study=choose.study(D)
        self.assertEqual(study,json.loads((D/"routing.json").read_text()))
        self.assertEqual([r["correct"] for r in study["single"].values()],[1,4,8,11])
        self.assertEqual(study["routes"]["brief_syntax"]["wrong"],4)
        self.assertEqual(study["routes"]["brief_exact"]["calls"],16)
        self.assertEqual(study["routes"]["arity_3"]["correct"],11)
        blocked=choose.replay(data,["brief","procedure"],cap=64)
        self.assertEqual((blocked["calls"],blocked["unresolved"]),(0,12))

    @unittest.skipUnless(os.getenv("PUPS_IMPACT_SOURCE"),"requires actual tokenizer")
    def test_prompts(self):
        encode,tok=p.render(Path(os.environ["PUPS_IMPACT_SOURCE"]))
        data=choose.load(D)
        for c in p.CASES:
            for a in ("bare","compact"):
                r=data[c.name,a]
                v=r["run"]
                self.assertEqual(p.fingerprint(encode(bare.prompt(c,a))),v["prompt_sha256"])
                self.assertEqual(v["completed"],v["ids"][-1] in p.STOP)
                ids=v["ids"][:-1] if v["completed"] else v["ids"]
                self.assertEqual(tok.decode(ids,skip_special_tokens=False).strip(),r["text"])
