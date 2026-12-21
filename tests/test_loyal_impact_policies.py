import json
from pathlib import Path
import unittest

from references.loyal_memory.prepare import plans

E=Path(__file__).resolve().parents[1]/"qualification/evidence/2026-12-21/loyal"


class ImpactControls(unittest.TestCase):
    def test_scoring_policy_does_not_change_results(self):
        def read(name):
            return list(map(json.loads,(E/"impact"/(name+".jsonl")).read_text().splitlines()))
        _,*original=read("impact")
        self.assertEqual(len(original),8)
        for tag in ("default","continuous"):
            h,*repeat=read(tag)
            self.assertFalse(h["console_qualified"])
            self.assertEqual(h.get("continuous",False),tag=="continuous")
            self.assertEqual(h["plans"],{g:plans(E,g) for g in ("kythe","clang")})
            for a,b in zip(original,repeat,strict=True):
                for key in ("group","mode","split","common"):
                    self.assertEqual(a[key],b[key])
                if tag=="default":
                    self.assertEqual(a["expert_bytes"],b["expert_bytes"])
                else:
                    self.assertLess(b["expert_bytes"],a["expert_bytes"])
                self.assertEqual(b["expert_bytes"],b["header"]["prefix_expert_bytes"]+
                                 sum(r["expert_bytes"] for r in b["runs"]))
                for r,s in zip(a["runs"],b["runs"],strict=True):
                    for key in ("positions","prompt_sha256","scores_sha256","ids","correct","valid","output"):
                        self.assertEqual(r[key],s[key])
