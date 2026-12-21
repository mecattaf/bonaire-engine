from hashlib import sha256
import json
from pathlib import Path
import unittest

import numpy as np

from references import loyal_facts as facts
from references.loyal_memory import directory, overlap

DATA=Path(__file__).resolve().parents[1]/"qualification/evidence/2026-12-21/loyal"


class Memory(unittest.TestCase):
    def test_exact_subject(self):
        db=facts.build(2)
        try:
            self.assertEqual(facts.lookup(db,"zelvanto"),facts.note(0,2))
            for invalid in ("Zelvan","Zelvanto OR Jurpina","",'"*'):
                with self.assertRaises(ValueError):
                    facts.lookup(db,invalid)
            db.execute("INSERT INTO notes VALUES(?,?)",(facts.NAMES[0],"conflict"))
            with self.assertRaises(ValueError):
                facts.lookup(db,facts.NAMES[0])
        finally:
            db.close()

    def test_prompt_boundary(self):
        self.assertEqual(directory.shared_boundary([[1]*65+[i] for i in range(2)]),(65,64))
        for bad in ([],[[2]],[[1,2],[3,4]],[[1]*64,[1]*65]):
            with self.assertRaises(ValueError):
                directory.shared_boundary(bad)

    def test_facts(self):
        head,*rows=map(json.loads,(DATA/"memory/facts.jsonl").read_text().splitlines())
        plan=list(facts.cases())
        self.assertFalse(head["console_qualified"])
        self.assertEqual([r["case"] for r in rows],plan)
        self.assertEqual(sha256(json.dumps(plan,sort_keys=True).encode()).hexdigest(),head["plan"])
        for r in rows:
            self.assertEqual(r["passed"],r["run"]["completed"] and r["case"]["expected"]==r["answer"])
        self.assertEqual([sum(r["passed"] for r in rows if r["case"]["mode"]==m)
                          for m in facts.MODES],[12,12,5,6,3,12])
        controls=[head]+[r for r in rows if r["case"]["mode"]=="all_current"]
        d=json.loads((DATA/"memory/directory.json").read_text())
        self.assertEqual(directory.compare(d,controls),32)
        d["results"][0]["run"]["scores_sha256"]="wrong"
        with self.assertRaises(ValueError):
            directory.compare(d,controls)

    def test_lexical_records(self):
        self.assertEqual(overlap.key([1,2],0,3),(overlap.EOS,overlap.EOS,1))
        self.assertEqual(overlap.key([1,2,3],2,2),(2,3))
        data=json.loads((DATA/"memory/overlap.json").read_text())
        meta=json.loads((DATA/"dialect/study.json").read_text())["metadata"]
        params=tuple(np.array(meta[k],dtype=np.int64) for k in ("multipliers","head_sizes","offsets"))
        for item,actual in zip(overlap.fixtures(),data["samples"],strict=True):
            self.assertEqual(item,{k:actual[k] for k in item})
        self.assertEqual(overlap.study(data["samples"],params),data)
        example={"first_by_fact":{"1":9,"2":3}}
        self.assertIsNone(overlap.first_changed(example,{3}))
        self.assertEqual(overlap.first_changed(example,{1,2}),3)
