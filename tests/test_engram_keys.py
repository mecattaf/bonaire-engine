# SPDX-License-Identifier: GPL-3.0-only
from unittest import TestCase
from references.loyal_trace import EOS
from references.engram_keys.panel import panel, digest
from references.engram_keys.study import PANEL, addresses, classify, suffix, study, restored


class ExactKeys(TestCase):
    def test_reset(self):
        self.assertEqual(suffix([3, 5, 7], 2, 2), (5, 7))
        self.assertEqual(suffix([3, 5, 7], 2, 3), (3, 5, 7))
        self.assertFalse(suffix([3, EOS, 7], 2, 2))
        self.assertFalse(suffix([EOS, 3, 7], 2, 3))
        self.assertEqual(suffix([3, 248046, 7], 2, 2), (248046, 7))
        self.assertEqual(len(list(addresses([3, 5, 7]))), 24)

    def test_panel(self):
        self.assertEqual(digest(), PANEL)
        self.assertEqual(len(set(x["text"] for x in panel())), 72)
        self.assertEqual(classify(set(), None), "none")
        self.assertEqual(classify({1}, None), "other")
        self.assertEqual(classify({1, 2}, 1), "both")

    def test_full_scan(self):
        # A match before the final component can still contaminate later state.
        rows = [dict(ids=[1, i, 3, 4], anchor=3, mode="map1", fact=i) for i in [2, 6]]
        rows.append(dict(ids=[1, 2, 3, 4, 7], anchor=4, mode="near", fact=3, answer=None))
        trials = study(rows)["trials"]
        self.assertEqual(trials["2+3"]["queries"][0]["first"], {2: 3, 6: 3})
        self.assertEqual(trials["2+3-unique"]["queries"][0]["first"], {2: 3})
        self.assertEqual(trials["2+3"]["ambiguous"], 1)

        sim = trials["2+3-unique"]["revision_simulation"]
        self.assertEqual(sim["includes_match"], 2)
        for key in (
            "snapshots",
            "upgrade_rejected",
            "inflight_accepted",
            "rollback_rejected_new",
            "rollback_accepted_old",
        ):
            self.assertEqual(sim[key], 5)

    def test_revision(self):
        self.assertFalse(restored(None, None, [1], [1]))
        self.assertFalse(restored("old", "old", [1, 2], [1, 3]))
        self.assertFalse(restored("old", "old", [1, 2], [1]))
        self.assertFalse(restored("new", "old", [1], [1]))
        self.assertTrue(restored("old", "old", [1, 2], (1, 2)))
