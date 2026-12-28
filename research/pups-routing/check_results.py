# SPDX-License-Identifier: GPL-3.0-only
"""Cross-check all archived routes, accounting totals and greedy comparisons."""

from pathlib import Path
import hashlib
import json
import math
import statistics
import sys


def require(cond):
    if not cond:
        raise ValueError("inconsistent probe report")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check(root):
    def load(kind, case):
        data = json.loads((root / kind / f"{case}.json").read_text())
        require(data["console_qualified"] is False)
        require(data.get("validated_restore", data.get("verified_full_retry", False)))
        script = {
            "main": "probe_routing",
            "coverage": "ablate",
            "holdout": "holdout",
            "rescue": "rescue",
        }[kind]
        require(data.get("study_sha256", data.get("study")) == sha(root / f"{script}.py"))
        if kind != "main":
            require(data["routing_sha256"] == sha(root / "probe_routing.py"))
        for r in data["results"]:
            c = r["counters"]
            require(c["file"] == c["verified"] == c["calls"])
            require(c["gpu_hit"] + c["host_hit"] + c["file"] == 8 * c["routes"])
            require(c["gpu_reads"] == 0 and c["file"] <= c["gpu_writes"])
            if "per_layer" in r:
                for axis in ["per_layer", "per_step"]:
                    require(sum(x[1] for x in r[axis]) == c["file"])
                    require(sum(x[0] - x[2] for x in r[axis]) == c["file"])
                    require(sum(x[4] for x in r[axis]) == c["gpu_hit"])
                    require(sum(x[5] for x in r[axis]) == c["host_hit"])
                require(r["bytes"] == c["file"] * 850688)
            if "details" in r:
                require(r["top1"] == sum(row["target"] == row["got"] for row in r["details"]))
                require(
                    math.isclose(
                        r["kl"], statistics.mean(row["kl"] for row in r["details"]), abs_tol=1e-12
                    )
                )
        return data

    combined = {}
    for case in ("coding", "review"):
        m = load("main", case)
        require(m["shim"] == sha(root / "routing.c"))
        if case == "coding":
            require(
                m["greedy_digest"]
                == "93245ec0914db15b7dc2b98e55769633d842bcd73e281104961718ab1caa5c22"
            )
        a = load("coverage", case)
        x = load("rescue", case)
        require(m["prompt_digest"] == a["prompt_digest"] == x["prompt_digest"])
        require(m["prompt_counters"] == a["prefill"] == x["prefill"])
        ref = m["results"][0]
        require(
            a["results"][0]["logits_sha256"] == x["reference"]["logits"] == ref["logits_sha256"]
        )
        require(
            a["results"][0]["routes_sha256"] == x["reference"]["routes"] == ref["routes_sha256"]
        )
        require(x["results"][-1]["routes"] == x["reference"]["routes"])
        require(x["results"][-1]["logits"] == x["reference"]["logits"])
        require(x["results"][-1]["retries"] == ref["steps"])
        for result in m["results"] + a["results"]:
            if "details" in result:
                require([e["token"] for e in result["details"]] == x["reference"]["output"][:-1])
            if "output" in result and result["first_difference"] is None:
                require(result["output"] == x["reference"]["output"])
        require(ref["counters"] == a["results"][0]["counters"])
        for r in m["results"] + a["results"][1:]:
            if not r["mode"].startswith(("exact-repeat", "free", "band")):
                entry = combined.setdefault(r["mode"], dict(calls=0, same=0, steps=0, kl=[]))
                entry["calls"] += r["counters"]["calls"]
                entry["same"] += r["top1"]
                entry["steps"] += r["steps"]
                entry["kl"].append(r["kl"])
        print(
            case,
            [
                (
                    v["retry_mode"],
                    v["threshold"],
                    v["retries"],
                    v["first_difference"],
                    v["counters"]["calls"],
                )
                for v in x["results"]
            ],
        )
    for case in ("capitals", "squares", "filter"):
        h = load("holdout", case)
        require(h["results"][0]["output"] == h["results"][-1]["output"])
        print(
            case,
            [
                (r["mode"], r["feedback"], r["counters"]["calls"], r["exact"], r["stopped"])
                for r in h["results"]
            ],
        )
    for name, e in combined.items():
        print(
            name,
            e["calls"],
            e["same"],
            e["steps"],
            round(statistics.mean(e["kl"]), 6),
            round(100 * (1 - e["calls"] / combined["exact"]["calls"]), 2),
        )
    print("Archived controls and read accounting agree.")


if __name__ == "__main__":
    check(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent)
