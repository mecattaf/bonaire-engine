import json
from pathlib import Path
import unittest

E=Path(__file__).resolve().parents[1]/"qualification/evidence/2026-12-21/loyal"


def receipt(name):
    return json.loads((E/name).read_text())


class Warm(unittest.TestCase):
    def check_batch(self,b):
        self.assertFalse(b["console_qualified"])
        self.assertEqual(b["slots"],2618)
        self.assertLess(b["state_bytes"],66*1024**2)
        self.assertEqual(b["expert_bytes"],b["prefix_expert_bytes"]+
                         sum(r["prompt_bytes"]+r["decode_bytes"] for r in b["queries"]))

    def test_numeric_identity(self):
        roles=receipt("cycles/snapshot.json")["roles"]
        directory=receipt("memory/directory.json")["results"]
        for name in ("branches","scored"):
            data=receipt("memory/"+name+".json")
            self.assertEqual(data["continuous"],name=="scored")
            self.assertEqual(data["refusals"]["hot_before_second"],dict(exit=40,emitted=1))
            for n in (0,192):
                b=data["directory_"+str(n)]
                self.check_batch(b)
                self.assertEqual(b["prefix"],n)
                for q,d in zip(b["queries"],directory,strict=True):
                    self.assertEqual(q["scores_sha256"],d["run"]["scores_sha256"])
                    self.assertEqual(q["ids"],d["run"]["ids"])
            self.check_batch(data["roles"])
            for q,key in zip(data["roles"]["queries"],("implement","review","test","design"),strict=True):
                ref=roles[key]["fresh"]
                self.assertEqual(q["scores_sha256"],ref["all_logits_sha256"])
                self.assertEqual(q["rank_sha256"],ref["continuation_ranks_sha256"])

    def test_native_profile(self):
        study=receipt("profiles/study.json")
        data=receipt("profiles/native.json")
        record=next(s for s in study["serial"]["orders"] if s["order"]==data["order"])
        ref=receipt("memory/scored.json")["roles"]["queries"]
        for key,tag in (("switch","admit"),("feedback","feedback_seed_admit")):
            b=data[key]
            self.check_batch(b)
            expected=record["paid_before_last"]+record["suffix"]+record["feedback"][tag]
            self.assertEqual(b["expert_bytes"],expected*study["file_bytes"])
            for x,y in zip(b["queries"],ref,strict=True):
                for metric in ("ids","scores_sha256","rank_sha256"):
                    self.assertEqual(x[metric],y[metric])
