# SPDX-License-Identifier: GPL-3.0-only
from collections import OrderedDict
import json
import random
import unittest

from engines.loyal.page_lab import replay as p
from engines.loyal.residency import replay as r


def literal(ids, capacity):
    """Expand each page independently, without using the interval code."""
    lru, cold = OrderedDict(), set()
    spans, touched, cached, edges = [0]*3, 0, 0, 0
    for key in ids:
        start, end = key*r.SLOT, (key+1)*r.SLOT
        failures = []
        for page in range(start//4096, (end-1)//4096+1):
            cold.add(page)
            touched += 1
            if page in lru:
                lru.move_to_end(page)
                edges += page*4096 < start or (page+1)*4096 > end
            else:
                failures.append(page)
                lru[page] = None
                if len(lru) > capacity:
                    lru.popitem(last=False)
        cached += not failures
        for i, size in enumerate((1, 16, 256)):
            until = last = -2
            for page in failures:
                if page > until or page != last+1:
                    spans[i] += 1
                    until = page+size-1
                last = page
    return touched, len(cold), cached, edges, *spans


class PageReplay(unittest.TestCase):
    def test_literal_page_stack(self):
        gen = random.Random(3311)
        ids = [0, 1, 2, 0, 2, 1, 15, 16, 15, 10239, 10239]
        ids.extend(gen.choice(range(32)) for _ in range(90))
        caps = [0, 1, 2, 206, 207, 208, 209, 210, 415, 416, 417, 1024, 4096, 65536]
        for cap, got in zip(caps, p.pages(ids, caps), strict=True):
            with self.subTest(cap=cap):
                self.assertEqual(tuple(got[k] for k in ("page_references", "unique_pages",
                    "cached_records", "shared_edge_hits", "spans_4k", "spans_64k", "spans_1m")),
                    literal(ids, cap))
                self.assertEqual(got["missed_bytes"], 4096*got["spans_4k"])

    def test_sequential_crossing_and_reload(self):
        cold, edge = p.pages(list(range(16)), [0, 1])
        self.assertEqual(cold["spans_4k"], r.SLOT*16//4096+15)
        self.assertEqual(edge["shared_edge_hits"], 15)
        self.assertEqual(edge["missed_bytes"], 16*r.SLOT)
        small, equal = p.pages([0, 0], [207, 208])
        self.assertEqual(small["spans_4k"], 416)
        self.assertEqual(equal["spans_4k"], 208)
        self.assertEqual(equal["cached_records"], 1)

    def test_bounds(self):
        for ids, caps in (([-1], [1]), ([10240], [1]), ([0], []), ([1], [-1]), ([1], [True])):
            with self.assertRaises(ValueError):
                p.pages(ids, caps)
        with self.assertRaises(ValueError):
            p.budget(True, 4096*p.MIB)
        with self.assertRaises(ValueError):
            p.budget(False, 1)

    def test_memory(self):
        for grouped, remaining in ((False, 362.5), (True, 54.5)):
            self.assertEqual(p.budget(grouped, int(remaining*p.MIB)), (2048, 0))
            for mib in p.CAPS:
                slots, slack = p.budget(grouped, mib*p.MIB)
                self.assertTrue(512 <= slots <= 4096 and 0 <= slack < r.SLOT)
                self.assertEqual(slots*r.SLOT + slack + p.fixed_bytes(grouped) + mib*p.MIB,
                                 p.seek.FIXTURE)

    def test_reference_orders_and_counts(self):
        raw = p.seek.EVIDENCE / "page_lab/replay.json"
        report = json.loads(raw.read_bytes())
        self.assertFalse(report["console_qualified"])
        self.assertEqual(report["source_sha256"], p.PINS)
        refs = {x["name"]: x for x in p.pin("residency/replay.json")["panels"]}
        schedules = {x["name"]: x for x in p.pin("seek_lab/replay.json")["panels"]}
        release = {x["name"]: x for x in p.pin("morning/release.json")["summaries"]}
        self.assertEqual(tuple(x["name"] for x in report["panels"]), p.NAMES)
        for panel in report["panels"]:
            name = panel["name"]
            self.assertEqual(panel["raw_ranks_sha256"], refs[name]["raw_ranks_sha256"])
            schedule = schedules[name]
            for kind in ("release", "grouped"):
                doc = panel[kind]
                ref = doc["reference"]
                if kind == "release":
                    saved = schedule["schedules"][0]["full_order"]["natural"]
                    self.assertEqual(ref["records"], release[name]["new_fills"])
                    self.assertEqual(ref["ordered_miss_sha256"],
                                     refs[name]["results"]["full"]["ordered_miss_sha256"])
                else:
                    wave = schedule["four_suffixes"]
                    saved = wave["full_order"]
                    self.assertEqual(ref["u32_misses_sha256"], wave["u32_misses_sha256"])
                self.assertEqual(ref["ordered_lists_sha256"], saved["ordered_lists_sha256"])
                self.assertEqual(ref["records"], saved["records"])
                rows = doc["fixed_slots"]
                self.assertEqual(len(rows), len(p.CAPS)+1)
                self.assertEqual(sum(r["headroom_bytes"] == 0 for r in rows), 1)
                self.assertEqual(rows[0]["page_hits"], 0)
                self.assertTrue(all(a["spans_4k"] >= b["spans_4k"] for a,b in zip(rows, rows[1:])))
                for m, row in zip(p.CAPS, doc["paid"], strict=True):
                    self.assertEqual((row["slots"], row["headroom_bytes"]),
                                     p.budget(kind == "grouped", m*p.MIB))
                    self.assertEqual(row["missed_bytes"], row["spans_4k"]*4096)


if __name__ == "__main__":
    unittest.main()
