# SPDX-License-Identifier: GPL-3.0-only
"""Logical file address replay, not actuator or filesystem telemetry."""

import json
from pathlib import Path
import statistics
import sys


def plan(root, result, cache):
    sizes = [
        10000019,
        10000079,
        10000103,
        10000121,
        10000139,
        10000141,
        10000169,
        10000189,
        10000223,
        10000229,
        10000247,
        10000253,
        10000261,
        10000271,
        10000303,
        10000339,
    ]
    sets = [[] for _ in range(256)]
    rec = []
    for name in ("code", "chat", "paris"):
        meta = json.loads((root / (name + "-mtp.json")).read_text())
        prompt = list(map(int, (root / name / "tokens.txt").read_text().split()))[: meta["prompt"]]
        output = meta["output"][:-1]
        prev = older = 248044
        for i, x in enumerate(prompt + output):
            pair = x * 23703573157769 ^ prev * 20109073645365
            tri = pair ^ older * 8052911324071
            base = 0
            pages = set()
            for h, key in enumerate((pair, tri)):
                tag = 1 + x + (prev << 18) + (((older << 36) + (1 << 54)) if h else 0)
                bucket = sets[((tag * 11400714819323198485) >> 56) & 255]
                hit = cache and tag in bucket
                if cache and not hit:
                    bucket.append(tag)
                    if len(bucket) > 4:
                        bucket.pop(0)
                for m in sizes[8 * h : 8 * h + 8]:
                    if not hit:
                        start = 436604208 + (base + key % m) * 88
                        pages.update((start // 4096, (start + 87) // 4096))
                    base += m
            if i >= len(prompt):
                rec.append(sorted(pages))
            older, prev = (248044, 248044) if x == 248044 else (prev, x)
    expected = next(r for r in result["qwen"] if r["cache"] == cache and r["chunk"] == 1)
    if sum(map(len, rec)) != sum(
        expected["runs"][k]["feedback"]["pages"] for k in ("code", "chat", "paris")
    ):
        raise ValueError("replay mismatch")
    gaps = [b - a for r in rec for a, b in zip(r, r[1:])]
    pages = sum(map(len, rec))
    runs = pages - gaps.count(1)
    return dict(
        feedback=len(rec),
        pages=pages,
        contiguous_runs=runs,
        runs_per_token=runs / len(rec),
        zero_read_positions=rec.count([]),
        within_token_nonadjacent_pairs=sum(g > 1 for g in gaps),
        median_nonadjacent_file_offset_step_bytes=4096
        * statistics.median(g for g in gaps if g > 1),
        note="Within-token contiguous runs, before OS, drive cache, filesystem layout and request reordering.",
    )


if __name__ == "__main__":
    root = Path(sys.argv[1])
    result = json.loads(Path(sys.argv[2]).read_text())
    print(json.dumps({k: plan(root, result, i) for i, k in enumerate(("cold", "split"))}, indent=2))
