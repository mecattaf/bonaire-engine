"""Kythe entries in the wire format used by entrystream and the TypeScript indexer."""
import base64
import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest

from references.loyal_memory import kythe as k


EVIDENCE = Path(__file__).resolve().parents[1]/"qualification/evidence/2026-12-21/loyal/kythe"
REV = "26056edfc953b5d4ea0ed8e94db072caa7f7d4c7"


def fact(node, name, value):
    return dict(source=node, fact_name=name, fact_value=base64.b64encode(value).decode())


def edge(node, kind, target):
    return dict(source=node, fact_name="/", edge_kind=k.EDGE+kind, target=target)


class NativeEntries(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.path = self.root/"entries.jsonl"
        self.file = dict(corpus="tiny", path="m.cc")
        self.raw = "void f() {}\nvoid g(){ /*π*/ f(); }\n".encode()
        (self.root/"m.cc").write_bytes(self.raw)
        self.f = dict(self.file, signature="F#1", language="c++")
        self.g = dict(self.file, signature="G#2", language="c++")
        self.rows = [fact(self.file, k.KIND, b"file"), fact(self.file, k.TEXT, self.raw)]
        for i, (start, width, target, kind) in enumerate((
            (5, 1, self.f, "defines/binding"), (17, 1, self.g, "defines/binding"),
            (self.raw.rindex(b"f("), 3, self.f, "ref/call/direct"),
        )):
            self.anchor = dict(self.file, signature=str(i), language="c++")
            self.rows.extend([edge(self.anchor, kind, target), fact(self.anchor, k.KIND, b"anchor"),
                              fact(self.anchor, k.START, str(start).encode()),
                              fact(self.anchor, k.END, str(start+width).encode())])
        self.rows.extend([edge(self.anchor, "childof", self.g), edge(self.anchor, "childof", self.file),
                          edge(self.anchor, "ref", self.f)])

    def parse(self, **kw):
        raw = b"".join(json.dumps(r).encode()+b"\n" for r in self.rows)
        self.path.write_bytes(raw)
        args = dict(corpus="tiny", root=self.root, sha256=hashlib.sha256(raw).hexdigest(),
                    revision="d"*40)
        return k.read_graph(self.path, **(args | kw))

    def test_native_shape(self):
        first = self.parse()
        self.rows.extend(self.rows[:6])
        self.rows.reverse()
        graph = self.parse()
        self.assertEqual(len(graph["definitions"]), 2)
        self.assertEqual(len(graph["calls"]), 1)
        self.assertEqual(k.cards(first)["edges"], k.cards(graph)["edges"])
        c, = k.cards(graph)["edges"]
        self.assertEqual(c["caller"]["symbol"], "G#2")
        self.assertEqual(c["callee"]["symbol"], "F#1")
        self.assertEqual(c["callsite"]["line"], 2)
        self.assertEqual(c["callsite"]["column"], len("void g(){ /*π*/ ".encode())+1)
        self.assertIn("m.cc:2 G#2 -> m.cc:1 F#1 @ m.cc:2:", k.compact(c))
        self.assertNotEqual(c["id"], k.cards(self.parse(revision="e"*40))["edges"][0]["id"])

    def test_ambiguity_and_partial_graph(self):
        self.rows.append(edge(self.anchor, "childof", dict(self.g, root="other")))
        self.assertEqual(k.cards(self.parse())["joined"], 0)
        self.rows.pop()
        self.rows.pop(-3)
        self.rows.append(edge(self.anchor, "childof/context", self.g))
        self.assertEqual(k.cards(self.parse())["joined"], 0)
        self.rows.append(edge(self.anchor, "childof", self.g))
        self.rows.append(edge(self.anchor, "ref/call/implicit", dict(self.f, corpus="external")))
        g = self.parse()
        self.assertEqual((len(g["calls"]), k.cards(g)["joined"]), (2, 1))
        self.rows.append(edge(self.anchor, "defines/binding", self.f))
        self.assertEqual(k.cards(self.parse())["joined"], 0)

    def test_separate_name_and_expression(self):
        body = dict(self.anchor, signature="body")
        self.rows.extend([fact(body, k.KIND, b"anchor"), fact(body, k.START, b"9"),
                          fact(body, k.END, b"11"), edge(body, "defines", self.f)])
        callee = k.cards(self.parse())["edges"][0]["callee"]
        self.assertEqual((callee["start"], callee["definition_start"]), (5, 9))

    def test_pin_and_source(self):
        for kw in (dict(sha256="0"*64), dict(revision="main"), dict(corpus="wrong")):
            with self.assertRaises(ValueError):
                self.parse(**kw)
        (self.root/"m.cc").write_bytes(self.raw+b" ")
        with self.assertRaisesRegex(ValueError, "changed"):
            self.parse()
        (self.root/"m.cc").rename(self.root/"other.cc")
        (self.root/"m.cc").symlink_to("other.cc")
        with self.assertRaisesRegex(ValueError, "linked"):
            self.parse()

    def test_malformed(self):
        self.rows.append(fact(self.anchor, k.START, b"0"))
        with self.assertRaisesRegex(ValueError, "conflicting fact"):
            self.parse()
        self.rows.pop()
        for bad in (b"-1", b"10000", str(self.raw.index("π".encode())+1).encode()):
            self.rows[-5] = fact(self.anchor, k.START, bad)
            with self.assertRaises(ValueError):
                self.parse()
        for path in ("../m.cc", "/m.cc", "./m.cc", "m//cc"):
            with self.assertRaisesRegex(ValueError, "project-relative"):
                k.file_info(k.VName("tiny", path=path), self.root, {})


class RealCards(unittest.TestCase):
    def test_receipts(self):
        for name, calls, joined, saved in [("sample", 9, 4, 4), ("cards", 747, 418, 19)]:
            j = json.loads((EVIDENCE/(name+".json")).read_bytes())
            self.assertEqual((j["calls"], j["joined"], len(j["edges"])), (calls, joined, saved))
            self.assertEqual(j["revision"], REV)
            self.assertEqual(len({c["id"] for c in j["edges"]}), saved)
            for c in j["edges"]:
                self.assertEqual(k.stable_id(REV, {n:v for n,v in c.items() if n!="id"}), c["id"])
        targets = {c["callsite"]["line"]: c["callee"]["symbol"] for c in j["edges"]}
        self.assertEqual(targets[505], "StandardIndexerContext#type.pathToVName")
        self.assertEqual(targets[687], "IndexerHost.pathToVName")
        self.assertEqual(targets[2785], "Plugin.index")

    @unittest.skipUnless(os.environ.get("KYTHE_TS_EXPORT"), "requires pinned TypeScript exports")
    def test_real_native_stream(self):
        root = Path(os.environ["KYTHE_TS_EXPORT"])
        for name, entries in [("sample", "sample.jsonl"), ("cards", "project2.jsonl")]:
            saved = json.loads((EVIDENCE/(name+".json")).read_bytes())
            graph = k.read_graph(root/entries, root=root, sha256=saved["entries_sha256"],
                                 revision=REV, corpus="corpus")
            actual = k.cards(graph)
            for field in ("sha256", "definitions", "calls", "joined"):
                self.assertEqual(saved[field], actual[field])
            by_id = {c["id"]: c for c in actual["edges"]}
            self.assertEqual(len(by_id), actual["joined"])
            for c in saved["edges"]:
                self.assertEqual(by_id[c["id"]], c)
