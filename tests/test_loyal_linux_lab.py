# SPDX-License-Identifier: GPL-3.0-only
"""No console, privileges, mounts, model files or third-party packages."""
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest

from engines.loyal.linux_lab import replay

ROOT = Path(__file__).resolve().parents[1]


class LinuxGeometry(unittest.TestCase):
    def test_alignment_and_batch_boundary(self):
        pair = replay.describe([[0, 1]])
        self.assertEqual(pair["page_spans"], {208: 1, 209: 1})
        self.assertEqual(pair["distinct_pages"], 416)
        self.assertEqual(pair["cold_units_if_each_pread_independent"],
                         {"4KiB": 417, "128KiB": 14, "1024KiB": 2})
        self.assertEqual(pair["preads_cut128"], 14)
        combined = pair["contiguous_only_hypothesis"]
        self.assertEqual(combined["max_request_bytes"], 2 * replay.SLOT)
        self.assertEqual(combined["cold_units_if_each_preadv_independent"],
                         {"4KiB": 416, "128KiB": 13, "1024KiB": 2})
        split = replay.adjacent([[0], [1]])
        self.assertEqual(split["preadv_count"], 2)
        self.assertEqual(split["cold_units_if_each_preadv_independent"],
                         pair["cold_units_if_each_pread_independent"])
        sparse = replay.describe([[0, 1, 3], [3, 0]])
        self.assertEqual(sparse["contiguous_only_hypothesis"]["run_lengths"], {1: 3, 2: 1})
        self.assertEqual(sparse["distinct_records"], 3)
        self.assertEqual(sparse["removed_staging_copy_bytes"], 5 * replay.SLOT)
        pages = set()
        for key in [0, 1, 3]:
            pages.update(range(key * replay.SLOT // 4096,
                               ((key + 1) * replay.SLOT + 4095) // 4096))
        self.assertEqual(sparse["distinct_pages"], len(pages))
        self.assertEqual(replay.describe([])["distinct_pages"], 0)

    def test_serialization_and_missing_ids(self):
        jobs = [[0, 1, 2], [3], [6, 8, 10, 12, 14]]
        self.assertEqual(replay.prefix(jobs, 7), jobs[:2])
        self.assertEqual(replay.describe(jobs)["depth4_stock_waves"], 4)
        self.assertEqual(struct.unpack("<9I", replay.packed(jobs)[:36]),
                         (3, 0, 1, 2, 0, 0, 0, 0, 0))
        for bad in ([], [0, 0], [10240], [-1], list(range(9))):
            with self.assertRaises(ValueError):
                replay.packed([bad])
        with self.assertRaises(ValueError):
            replay.prefix(jobs, 1)

    def test_prefill_trim_decode_transition(self):
        # 512 slots less 256 active-layer reserve gives 16 layers of seven,
        # then 24 layers of six. Stable ties favor lower IDs during trim.
        a = bytes(range(8)) + bytes(248)
        b = bytes(range(4, 12)) + bytes(248)
        raw = (a * 64 + b) * 40 + a * 40 + a * 40
        prompt, steps = replay.requests(raw, 65, 2, 512)
        self.assertEqual(len(prompt), 80)
        for layer in range(40):
            first = layer * 256
            self.assertEqual(prompt[2*layer:2*layer+2],
                             [list(range(first, first+8)), list(range(first+8, first+12))])
            self.assertEqual(steps[0][layer],
                             [first+3] if layer < 16 else [first+2, first+3])
        self.assertFalse(steps[1])
        for bad in (raw[:-1], bytes(8) + raw[8:]):
            with self.assertRaises(ValueError):
                replay.requests(bad, 65, 2, 512)
        with self.assertRaises(ValueError):
            replay.requests(raw, 65, 2, 511)

    def test_replay_checks_every_arm_and_comparison(self):
        sample = replay.describe([[0, 1]])
        rows = [dict(depth=4, round=r, arm=a, calls=1, bytes=2*replay.SLOT,
                     exact=True, untimed_scatter_exact=True, wall_ns=(j+1)*1000000, cpu_ns=100)
                for r in range(8) for j, a in enumerate(replay.ARMS)]
        summaries = replay.summarize(rows, 4, sample)
        self.assertEqual(summaries["stock"]["median_ms"], 1.)
        self.assertEqual(summaries["stage"]["wins_vs_stock"], 0)
        for k, v in (("depth", 1), ("round", 6), ("arm", "stock"), ("bytes", 1),
                     ("calls", 0), ("exact", False), ("untimed_scatter_exact", False)):
            with self.subTest(field=k), self.assertRaises(ValueError):
                replay.summarize(rows[:-1] + [{**rows[-1], k: v}], 4, sample)


@unittest.skipUnless(sys.platform == "linux" and shutil.which("gcc"), "Linux C fixture")
class LinuxStage(unittest.TestCase):
    def test_both_apis_drain_before_scrub(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / "check"
            subprocess.run(["gcc", "-std=gnu11", "-O2", "-Wall", "-Wextra", "-Werror",
                            "-Icommon", "-Iengines/loyal", "-pthread",
                            "engines/loyal/linux_lab/test_reader.c",
                            "engines/loyal/readers.c", "common/hash.c", "-o", out],
                           cwd=ROOT, timeout=60, check=True)
            data = json.loads(subprocess.check_output([out], cwd=folder, timeout=60))
            self.assertEqual(data["depths"], [1, 2, 4])
            self.assertEqual(data["cuts_kib"], [0, 64, 128, 256])
            for k in ("late_completion_drained", "reversed_scatter", "overlap_refused",
                      "gap_canaries_intact"):
                self.assertIs(data[k], True)
            self.assertEqual(data["stop_after_first_pread_bytes"], [replay.SLOT, 129280])


if __name__ == "__main__":
    unittest.main()
