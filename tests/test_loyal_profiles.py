# SPDX-License-Identifier: GPL-3.0-only
"""Replay the role fixture offline. No source model, tokenizer or private prompts."""
from itertools import combinations, product
from pathlib import Path
import tempfile
import unittest

import numpy as np

from references.loyal_memory import profiles as p

TRACE = p.EV / "profiles/routes.jsonl"


def exhaustive(events, slots):
    """Minimum misses via every reachable retained set, including bypass."""
    states = {frozenset(): 0}
    for event in events:
        request = frozenset(event)
        nxt = {}
        for old, paid in states.items():
            cost = paid + len(request-old)
            for n in range(slots+1):
                for subset in combinations(request | old, n):
                    key = frozenset(subset)
                    nxt[key] = min(cost, nxt.get(key, cost))
        states = nxt
    return min(states.values())


class ProfileTest(unittest.TestCase):
    def test_reproduce_native_and_all_orders(self):
        actual = p.study(TRACE)
        self.assertEqual(actual, p.read(p.EV / "profiles/study.json"))
        self.assertEqual(len(actual["serial"]["orders"]), 24)
        self.assertEqual(actual["standard_serial_misses"] * p.SLOT, 18_823_173_376)
        self.assertEqual(sum(r["cold_suffix"] for r in actual["cold"]), 9782)
        for row in actual["cold"]:
            self.assertEqual(row["distinct"], row["oracle_including_suffix"])
            self.assertNotIn(row["held_out"], row["trained_on"])

    def test_no_training_leakage(self):
        common, jobs = p.load(TRACE)
        before = p.prior(jobs, "review", feedback_only=True)
        for batch in common + jobs["review"] + [jobs[k][0] for k in p.ROLES]:
            batch.fill(0)
        np.testing.assert_array_equal(before, p.prior(jobs, "review", feedback_only=True))
        self.assertFalse(np.array_equal(before, p.prior(jobs, "review")))
        np.testing.assert_allclose(before.sum(axis=1), p.TOP_K / (1 - p.DECAY))
        with self.assertRaises(ValueError):
            p.prior(jobs, "unknown")

    def test_cold_profile_has_no_unpaid_records(self):
        _, jobs = p.load(TRACE)
        suffix = jobs["test"][:1]
        state = p.empty()
        profile = p.prior(jobs, "test")
        next_state, misses = p.adaptive(suffix, state, profile, seed=True)
        self.assertFalse(state[1].any())
        self.assertLessEqual(next_state[1].sum(), p.SLOTS)
        self.assertEqual(misses, [sum(map(len, p.requests(suffix)))])
        top = p.fixed({1: 5, 2: 3, 3: 1}, {1: 4, 9: 5, 2: 2}, 2)
        self.assertEqual(top, dict(preload=2, used=1, already_resident_misses=4,
                                   on_demand=5, paid_preload=6))

    def test_grouped_oracle_with_bypass(self):
        for events in product(([1], [2], [1, 2], [2, 3]), repeat=4):
            for slots in (0, 1, 2):
                self.assertEqual(sum(p.oracle(events, slots)), exhaustive(events, slots))

    def test_reject_modified_fixture(self):
        with tempfile.TemporaryDirectory() as work:
            f = Path(work) / "routes.jsonl"
            f.write_bytes(TRACE.read_bytes() + b"\n")
            with self.assertRaisesRegex(ValueError, "different native"):
                p.study(f)
