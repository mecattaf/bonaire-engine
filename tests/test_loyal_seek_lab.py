# SPDX-License-Identifier: GPL-3.0-only
from hashlib import sha256
import json
import unittest

from engines.loyal.seek_lab import replay as s
from engines.loyal.residency import replay as r


def event(layer, first, n=1):
    rows = tuple(bytes((first+8*i+j) % 256 for j in range(8)) for i in range(n))
    return r.Event(layer, rows, frozenset(b"".join(rows)))


class SeekReplay(unittest.TestCase):
    def test_runs_and_recut(self):
        order = s.Order()
        self.assertIsNone(order.summary(0)["extent_mean_bytes"])
        order.add([0, 5, 6, 7, 8, 9, 10, 11, 12])
        self.assertEqual((order.jobs, order.calls4, order.calls4_recut), (2, 4, 3))
        order.add([13])
        order.add([8])
        summary = order.summary(2)
        self.assertEqual(summary["breaks"], 2)
        self.assertEqual(summary["backward"], 1)
        self.assertEqual(summary["gap_bytes"], 10*r.SLOT)
        self.assertEqual(summary["extent_mean_bytes"], round(11*r.SLOT/3))
        self.assertEqual(summary["breaks_per_emitted"], 1.)
        for invalid in ([0, 0], [255, 256], [-1], [10240]):
            with self.assertRaises(ValueError):
                order.add(invalid)

    def test_local_reorder_preserves_forward_runs(self):
        ids = [1, 2, 5, 10, 11]
        self.assertEqual(s.near(ids, None), ids)
        self.assertEqual(s.near(ids, 0), ids)
        backward = s.near(ids, 10)
        self.assertEqual(backward, [10, 11, 5, 1, 2])
        self.assertLess(s.travel(backward, 10), s.travel(ids, 10))

    def test_layer_union_recovers_evicted_hits(self):
        group = [event(0, 0, 32), event(0, 0)]
        a, b = r.Cache(r.FULL), r.Cache(r.FULL)
        for cache in (a, b):
            cache.resident[0] = {0, 1}
            cache.occupied = 2
        virtual, reads, omitted = s.plan_layer(a, group, "suffix")
        self.assertEqual(list(map(len, virtual)), [254, 8])
        self.assertEqual(reads, list(range(2, 256)))
        self.assertEqual(len(omitted), 204)
        self.assertEqual(s.group_layer(b, group, "suffix"), reads)
        self.assertEqual(a.resident, b.resident)
        with self.assertRaises(ValueError):
            s.plan_layer(a, [event(0, 0), event(1, 0)], "suffix")

    def test_group_sum_and_boundary(self):
        # Distinct native blocks total more than 64 IDs. Prefix holding
        # and a single trim produce identical occupancy across this split.
        generated = [event(1, i, 64 if i == 0 else 17) for i in (0, 40)]
        a, b = r.Cache(r.FULL), r.Cache(r.FULL)
        first = generated[0]
        hold = r.Event(first.layer, first.rows, first.keys, True)
        gathered = s.prefix(a, [hold, generated[1]])["gather"]
        merged = s.group_layer(b, generated, "prefix")
        self.assertEqual(a.resident, b.resident)
        self.assertEqual(a.scores, b.scores)
        self.assertEqual(gathered.records, len(merged))
        self.assertEqual(merged, list(range(256, 512)))

    def test_causal_schedule_and_optional_rewind(self):
        jobs = [["a0", "a1", "a2"], ["b0", "b1"], ["c0"]]
        self.assertEqual(list(s.rounds(jobs, 2, False)),
                         [["a0", "b0"], ["a1", "b1"], ["a2"], ["c0"]])
        self.assertEqual(list(s.rounds(jobs, 2, True)),
                         [["a0", "b0"], ["a1"], ["a2"], ["b1"], ["c0"]])
        carry = s.Carry(1)
        carry.apply(s.Block("feedback", (), "proposal"), [[7, 11]], [7, 11])
        self.assertEqual(carry.saved, {7})
        carry.apply(s.Block("feedback", (), "replay"), [[7, 11]], [])
        self.assertEqual((carry.hits, carry.copies, carry.order.records), (1, 1, 3))
        carry.apply(s.Block("feedback", (), "single"), [[7]], [])
        self.assertEqual((carry.hits, carry.order.records), (1, 4))

    def test_memory_sensitivity(self):
        solo, pair, four, suffix = (s.charge(w, True, mode) for w, mode in
                                    ((1, False), (2, False), (4, False), (4, True)))
        self.assertEqual(solo["available_fixture"] - solo["verifier_reserve"], 362.5*s.MIB)
        self.assertLess(pair["full_margin"], 0)
        self.assertLess(four["compact_margin"], 0)
        self.assertEqual(suffix["compact_margin"], 96.5*s.MIB)
        self.assertEqual(suffix["extra_keys"], 16*10*128*4)
        self.assertEqual(suffix["extra_kv"], 64*10*1024*2)
        self.assertEqual(suffix["compact_margin"]-suffix["separate_prefix_gather"], 16.5*s.MIB)

    def test_bound_receipts_and_physical_conservation(self):
        source = (s.EVIDENCE / "residency/replay.json").read_bytes()
        doc = json.loads((s.EVIDENCE / "seek_lab/replay.json").read_bytes())
        self.assertFalse(doc["console_qualified"])
        self.assertEqual(doc["residency_sha256"], sha256(source).hexdigest())
        self.assertEqual([p["name"] for p in doc["panels"]], list(r.RECEIPTS))
        for p in doc["panels"]:
            self.assertEqual(r.RECEIPTS[p["name"]], p["source_sha256"])
            four = p["four_suffixes"]
            self.assertEqual(four["u32_misses_sha256"], p["virtual_trim_u32_sha256"])
            total = four["prefix"]
            for row in four["cohorts"]:
                self.assertEqual(sum(row["layers"]), row["suffix"])
                self.assertEqual(len(row["feedback"]), 4)
                total += row["suffix"] + sum(row["feedback"])
            self.assertEqual(total, four["full_order"]["records"])
            for arm in p["schedules"]:
                a = arm["append_interleave"]
                self.assertEqual(a["records"], arm["layer_interleave"]["records"])
                self.assertEqual(a["records"], arm["union"]["records"] +
                                 arm["repeated_misses"] + arm["resident_reused"])
                self.assertLessEqual(arm["peak_slots"], 2048)
                for key in ("union", "union_suffix", "union_feedback"):
                    b = arm[key]
                    self.assertLessEqual(b["calls4_recut"], b["calls4_in8"])
                    self.assertLessEqual(b["calls4_in8"], b["records"])


if __name__ == "__main__":
    unittest.main()
