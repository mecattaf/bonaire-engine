from hashlib import sha256
import json
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest

from references.loyal_memory import bank, curate, encode, lookup, outcomes, rank, answers

EV=lookup.EV


def load(name):
    return json.loads((EV/(name+".json")).read_text())


class Search(unittest.TestCase):
    def test_pinned_index(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            f=root/"bank.db"
            rank.build(f)
            digest=sha256(f.read_bytes()).digest()
            with self.assertRaises(FileExistsError):
                rank.build(f)
            q="Weights::embed"
            self.assertEqual(lookup.retrieve(root,q)["hits"][0]["id"],"input")
            self.assertEqual(lookup.retrieve(root,"++++")["hits"],[])
            self.assertEqual(sha256(f.read_bytes()).digest(),digest)
            with self.assertRaises(ValueError):
                lookup.retrieve(root,"a",limit=6)
            db=sqlite3.connect(f)
            try:
                self.assertEqual(rank.lexical(db,q,"old"),[])
                rank.validate_cards(db)
                with db:
                    db.execute("UPDATE source SET anchor='other' WHERE id='input'")
                with self.assertRaises(ValueError):
                    lookup.retrieve(root,q)
                with db:
                    db.execute("UPDATE source SET digest='other' WHERE id='input'")
                with self.assertRaises(ValueError):
                    rank.lexical(db,q)
            finally:
                db.close()

    def test_query_and_evidence(self):
        self.assertEqual(rank.fusion(["a","b"],["b","a"]),["a","b"])
        with self.assertRaises(ValueError):
            rank.fusion(["a","a"])
        self.assertTrue(bank.overlap("p#L9-L20","p#L12-L29"))
        self.assertFalse(bank.overlap("x#L9-L20","p#L12-L29"))
        self.assertFalse(bank.overlap("x#L8-L11","x#L12-L29"))
        with tempfile.TemporaryDirectory() as d:
            file=Path(d)/"db"
            with self.assertRaises(ValueError):
                bank.build(Path(d),file)
            self.assertFalse(file.exists())

    def test_rescore(self):
        r=load("ranks")
        self.assertEqual(r["input_sha256"],encode.identity())
        self.assertEqual(rank.metrics(r["results"]),r["metrics"])
        scores=outcomes.read_answers(EV/"answers.jsonl",r,archived=True)
        s=load("summary")
        self.assertEqual(outcomes.describe(scores),s["answers"])
        self.assertEqual(s["bank"],outcomes.bank_hits(load("full")))
        self.assertEqual([s["answers"][k]["greedy"] for k in outcomes.ARMS],[6,7,6,4,7,15,12])
        self.assertEqual(s["answers"]["4096"]["forced"],21)
        r["results"].reverse()
        with self.assertRaises(ValueError):
            outcomes.read_answers(EV/"answers.jsonl",r)
        r=load("ranks")
        r["results"][0]["ranks"]["4096"][0]="wrong"
        with self.assertRaises(ValueError):
            outcomes.read_answers(EV/"answers.jsonl",r)

    def test_cross(self):
        s=load("cross")
        for a,b in (("full","full"),("cards","ranks")):
            self.assertEqual(s["matrices"][a],load(b)["vectors_sha256"])
        for r in s["modes"].values():
            self.assertEqual(curate.summarize(r["records"]),r["hits"])
        self.assertEqual(s["modes"]["raw"]["count"],1011)
        self.assertEqual(s["modes"]["supplemented"]["hits"]["blind"]["dense"],[9,10,11])

    @unittest.skipUnless(os.getenv("PUPS_IMPACT_SOURCE"),"requires actual tokenizer")
    def test_rendered(self):
        from references.loyal_facts import render
        fn,_=render(Path(os.environ["PUPS_IMPACT_SOURCE"]))
        plans=[p for p,d in answers.design(load("ranks"),fn)]
        header,*rows=map(json.loads,(EV/"answers.jsonl").read_text().splitlines())
        self.assertEqual(header["unique"],len(plans))
        self.assertEqual(plans,[r["input"] for r in rows])
