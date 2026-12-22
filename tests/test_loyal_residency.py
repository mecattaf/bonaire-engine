# SPDX-License-Identifier: GPL-3.0-only
"""Synthetic serial and tag-mode probes. No access to prompts or model data."""
import json
from pathlib import Path
import tempfile
import unittest

from engines.loyal.residency import positions, replay as r


def permutation(i):
    i %= 256
    return bytes(range(i, 256)) + bytes(range(i))


def block(n):
    return b"".join(permutation(layer + 8*t) for layer in range(40) for t in range(n))


def all_experts(layer, hold=False):
    rows = tuple(permutation(8*t)[:8] for t in range(32))
    return r.Event(layer, rows, frozenset(range(256)), hold)


class Residency(unittest.TestCase):
    def test_prefix_order_and_partial_chunk(self):
        def show(event):
            return event.layer, event.rows[0][0], len(event.rows), event.hold
        prefix = list(r.events(block(65), 65, "prefix"))
        self.assertEqual(list(map(show, prefix[:3])),
                         [(0, 0, 64, True), (0, 0, 1, False), (1, 1, 64, True)])
        suffix = list(r.events(block(64) + block(1), 65, "suffix"))
        self.assertEqual(list(map(show, (suffix[0], suffix[1], suffix[40]))),
                         [(0, 0, 64, False), (1, 1, 64, False), (0, 0, 1, False)])
        for bad in (block(1)[:-1], block(1)[:-1] + bytes([39])):
            with self.assertRaises(ValueError):
                list(r.events(bad, 1, "prefix"))

    def test_rejected_proposal_and_replay_both_count(self):
        # Three input positions were evaluated, only two were accepted.
        # The model executes another two on rewind. The third (rejected)
        # input still warms the cache, so the replay itself needs no fills.
        raw = block(3) + block(2)
        blocks = [[3, 2, 2]]
        end, events, accepted, rejects, steps = r.feedback(raw, 0, blocks, 2, 1)
        self.assertEqual((end, len(events), rejects, steps), (5*r.STEP, 80, 1, 5))
        self.assertEqual(accepted, r.normalize(block(2), 2))
        cache = r.Cache(r.FULL)
        misses = [len(cache.request(e, "feedback")[0]) for e in events]
        self.assertEqual(misses, [24]*40 + [0]*40)
        self.assertEqual(r.feedback(b"", 0, [], 0, 0), (0, [], b"", 0, 0))
        for bad, spec, mode in ((raw, blocks, 0), (raw, [[3, 2, 0]], 1),
                                (block(3) + block(2)[::-1], blocks, 1)):
            with self.assertRaises(ValueError):
                r.feedback(bad, 0, spec, 2, mode)

    def test_release_only_after_last_active_chunk(self):
        cache = r.Cache(r.FULL)
        cache.request(all_experts(0, True), "prefix")
        with self.assertRaises(ValueError):
            cache.request(all_experts(1), "prefix")
        with self.assertRaises(ValueError):
            cache.request(all_experts(0), "suffix")
        cache.request(all_experts(0), "prefix")
        cache.request(all_experts(0), "suffix")
        with self.assertRaises(ValueError):
            cache.request(all_experts(0), "prefix")
        with self.assertRaises(ValueError):
            cache.request(all_experts(0, True), "feedback")

    def test_budget_and_order(self):
        base, full = r.Cache(r.BASE), r.Cache(r.FULL)
        for layer in range(40):
            for hold in (True, False):
                e = all_experts(layer, hold)
                self.assertEqual(base.request(e, "prefix"), full.request(e, "prefix"))
                self.assertEqual(base.resident[layer], full.resident[layer])
                self.assertLessEqual(full.occupied, 2048)
        self.assertEqual(base.occupied, 1792)
        for layer in range(40):
            e = all_experts(layer)
            a, b = base.request(e, "suffix"), full.request(e, "suffix")
            self.assertEqual(a[0], b[0])
            self.assertEqual(len(full.resident[layer]), 52 if layer < 8 else 51)
            self.assertEqual(len(base.resident[layer]), 45 if layer < 32 else 44)
            self.assertEqual(base.scores[layer], full.scores[layer])
        self.assertEqual((full.peak, full.occupied), (2048, 2048))
        # Ties at the cutoff favor lower IDs, as stable_sort in experts.h.
        self.assertEqual(full.resident[0], set(range(208, 256)) | set(range(200, 204)))
        self.assertEqual(full.request(all_experts(0), "feedback")[1], 204)

    def test_invalid_source_binding(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "checked-off-0.json").write_text("{}")
            for name in ("off-0", "bogus"):
                with self.assertRaises(ValueError):
                    r.load(root, name)

    def test_position_history_is_strictly_prior(self):
        def step(i):
            row = permutation(8*i)[:8]
            return r.Event(0, (row,), frozenset(row))
        history = positions.History(2)
        suffix = all_experts(0)
        self.assertFalse(history.observe(suffix, "prefix"))
        self.assertFalse(history.observe(suffix, "suffix"))
        for i in range(4):
            self.assertFalse(history.observe(step(i), "feedback"))
        self.assertEqual(set(history.observe(suffix, "suffix")), set(range(16)))
        # Current step 0 cannot inform this next-step bonus.
        self.assertEqual(set(history.observe(step(7), "feedback")), set(range(8, 24)))
        # A shorter job affects only positions reached during that job.
        self.assertEqual(set(history.observe(suffix, "suffix")),
                         set(range(56, 64)) | set(range(8, 16)))
        with self.assertRaises(ValueError):
            history.observe(suffix, "feedback")
        for name in ("specialist-0", "off-1", "low-1"):
            with self.assertRaises(ValueError):
                positions.assess(Path("unused"), name)

    def test_bonus_affects_only_existing_eligibility(self):
        a, b = r.Cache(r.FULL), r.Cache(r.FULL)
        e = all_experts(0)
        a.request(e, "prefix")
        b.request(e, "prefix")
        row = permutation(32)[:8]
        e = r.Event(0, (row,), frozenset(row))
        missing_a, _ = a.request(e, "suffix")
        missing_b, _ = b.request(e, "suffix", {0: 100., 39: 100.})
        self.assertEqual(missing_a, missing_b)
        self.assertEqual(a.scores, b.scores)
        self.assertNotIn(0, b.resident[0])
        self.assertIn(39, b.resident[0])

    def test_recorded_panels(self):
        ev = Path(__file__).resolve().parents[1] / "qualification/evidence/2026-12-21/loyal"
        report = json.loads((ev / "residency/replay.json").read_bytes())
        self.assertFalse(report["console_qualified"])
        panels = {p["name"]: p for p in report["panels"]}
        self.assertEqual(set(panels), set(r.RECEIPTS))
        self.assertEqual(sum(p["phases_checked"] for p in panels.values()), 166)
        for name, p in panels.items():
            self.assertEqual(p["verification_sha256"], r.RECEIPTS[name])
            self.assertEqual(p["accepted_chain_sha256"],
                             panels[name[:-1]+"0"]["accepted_chain_sha256"])
            self.assertEqual(bool(p["exploratory"]), name in ("off-0", "low-0"))
            base, full = (p["results"][k] for k in ("base", "full"))
            self.assertEqual(base["prefix"], full["prefix"])
            self.assertLess(full["records"], base["records"])
            for cost, slots in ((base, 1792), (full, 2048)):
                self.assertEqual(cost["final_slots"], slots)
                self.assertLessEqual(cost["peak_slots"], 2048)
                self.assertEqual(cost["records"], sum(cost["phase_records"].values()))
                self.assertEqual(cost["logical_bytes"], cost["records"]*r.SLOT)


if __name__ == "__main__":
    unittest.main()
