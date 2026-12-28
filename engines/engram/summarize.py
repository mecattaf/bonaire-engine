# SPDX-License-Identifier: GPL-3.0-only
"""Cross-check raw observations. Output medians of aggregate phases in ms."""

from collections import defaultdict
import json
from pathlib import Path
from statistics import median


def require(x):
    if not x:
        raise ValueError("inconsistent observation")


def check(r):
    require(r["pages"] * 4096 == r["read_bytes"])


def phase(row, phase):
    group = [v[phase] for k, v in row["runs"].items() if k != "boundary"]
    totals = {
        k: sum(r[k] for r in group)
        for k in ("tokens", "pages", "pair_hits", "triple_hits", "joins", "wall_ns")
    }
    return totals


def summarize(path):
    report = json.loads((path / "result.json").read_text())
    require(report["network"] == ["lo"])
    final = {}
    fingerprints = {}
    for section in ("qwen", "roles", "log", "source"):
        modes = defaultdict(list)
        for row in report[section]:
            for name, run in row["runs"].items():
                f = (run["input_sha256"], run["packet_sha256"])
                require(fingerprints.setdefault((section, name), f) == f)
                check(run["prompt"])
                check(run["feedback"])
            modes[(row["cache"], row["depth"], row["chunk"])].append(row)
        final[section] = {}
        for mode, tests in sorted(modes.items()):
            require(len(tests) == 3)
            profile = final[section]["/".join(map(str, mode))] = {"bytes": tests[0]["extra_bytes"]}
            for key in ("prompt", "feedback"):
                parts = [phase(t, key) for t in tests]
                if not parts[0]["tokens"]:
                    continue
                times = [d.pop("wall_ns") for d in parts]
                require(parts[0] == parts[1] == parts[2])
                profile[key] = dict(**parts[0], median_ms=round(median(times) / 1e6, 3))
        if "primed_" + section in report:
            p = report["primed_" + section]
            check(p["priming"])
            counts = []
            for name, run in p["runs"].items():
                require(fingerprints[section, name] == (run["input_sha256"], run["packet_sha256"]))
                for key in ("prompt", "feedback"):
                    check(run[key])
                    if name != "boundary":
                        counts.append(run[key]["pages"])
            final[section]["primed"] = dict(
                upfront=p["priming"]["pages"],
                work=sum(counts),
                total=p["priming"]["pages"] + sum(counts),
            )
    if (path / "wide.json").is_file():
        wide = json.loads((path / "wide.json").read_text())
        require(wide["network"] == ["lo"])
        for key in ("qwen-repetitive", "qwen-code", "pups-repetitive", "pups-code"):
            hashes = set()
            final[key] = {}
            for run in wide[key]:
                x = run["runs"][key]
                hashes.add((x["input_sha256"], x["packet_sha256"]))
                check(x["prompt"])
                final[key][run["chunk"]] = dict(
                    pages=x["prompt"]["pages"],
                    planner=run["extra_bytes"],
                    out=run["active_output_bytes"],
                )
            require(len(hashes) == 1 and len(final[key]) == 3)
            if key.startswith("pups"):
                section = "source" if key.endswith("code") else "log"
                require(hashes.pop() == fingerprints[section, section])
    return final


if __name__ == "__main__":
    import sys

    print(json.dumps(summarize(Path(sys.argv[1])), indent=2))
