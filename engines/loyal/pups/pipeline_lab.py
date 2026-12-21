"""Separate Engram lookahead from buffered read verification in a balanced crossover."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import statistics
import subprocess

ARMS = ("base", "ahead", "fused", "both")
ORDERS = ((0,1,3,2), (1,2,0,3), (2,3,1,0), (3,0,2,1))


def run(a, arm):
    env = {k: v for k, v in os.environ.items() if not k.startswith("PUPS_")}
    env.update(PUPS_INPUT_STATS="1", PUPS_SCORES="1", PUPS_RANKS="1", PUPS_SLOTS="2701")
    if arm in ("ahead", "both"):
        env["PUPS_AHEAD"] = "1"
    if arm in ("fused", "both"):
        env["PUPS_FUSED"] = "1"
    result = subprocess.run([a.binary.resolve(), a.source, a.cache, "mock", a.prompt, "9"],
                            capture_output=True, env=env)
    if result.returncode:
        raise RuntimeError(result.stderr[-120:])
    rows = [json.loads(row) for row in result.stdout.splitlines()]
    stats = [r for r in rows if "ahead_chunks" in r]
    points = [r for r in rows if "top5" in r]
    digests = [r["scores_sha256"] for r in rows if "scores_sha256" in r]
    n = a.prompt.stat().st_size // 4
    if (rows[0]["scope"] != "Strix lab, synthetic telemetry" or len(points) != 9 or
            len(digests) != 9 or len(stats) != 9 or len(result.stderr) != (n+8)*40*256 or
            stats[-1]["ahead_chunks"] != ((n-1)//64 if "PUPS_AHEAD" in env else 0) or
            any((stats[-1][f"{s}_fused_ns"] > 0) != ("PUPS_FUSED" in env) for s in ("bank", "pages"))):
        raise ValueError("settings or execution mismatch")
    first = points[0]
    return dict(arm=arm, load_ms=rows[0]["load_ms"], prompt_ms=first["step_ms"],
                feedback_ms=round(sum(r["step_ms"] for r in points[1:]), 3),
                input_wait_ms=stats[0]["input_wait_ns"]/1e6,
                expert_wait_ms=first["blocked_ms_total"], peak_kib=points[-1]["peak_kib"],
                voluntary=points[-1]["voluntary"], involuntary=points[-1]["involuntary"],
                ahead_chunks=stats[-1]["ahead_chunks"],
                proof=dict(ranks_sha256=hashlib.sha256(result.stderr).hexdigest(),
                           scores_sha256=hashlib.sha256("".join(digests).encode()).hexdigest(),
                           expert_bytes=points[-1]["expert_bytes_total"],
                           engram_bytes=points[-1]["engram_bytes_total"],
                           input_reads=points[-1]["input_reads"]))


def campaign(a):
    if a.binary.name != "test-pups" or a.prompt.stat().st_size < 65*4:
        raise ValueError("requires lab binary and multi-chunk prompt")
    initial = run(a, "base")
    proof = initial.pop("proof")
    records = []
    for order in ORDERS:
        for i in order:
            row = run(a, ARMS[i])
            if row.pop("proof") != proof:
                raise ValueError("output, route or I/O drift")
            records.append(row)
            print(row["arm"], row["prompt_ms"], row["feedback_ms"], flush=True)
    medians = {arm:{k:statistics.median(r[k] for r in records if r["arm"] == arm)
                    for k in ("load_ms", "prompt_ms", "feedback_ms", "input_wait_ms",
                              "expert_wait_ms", "voluntary", "involuntary")} for arm in ARMS}
    return dict(scope="Strix lab, four balanced blocks following a separate warmup. "
                      "No cache flush or CPU isolation. Concurrent jobs may affect comparisons.",
                binary_sha256=hashlib.sha256(a.binary.read_bytes()).hexdigest(),
                prompt_sha256=hashlib.sha256(a.prompt.read_bytes()).hexdigest(),
                positions=a.prompt.stat().st_size//4+8, slots=2701, console_qualified=False,
                proof=proof, warmup=initial, medians=medians, passes=records)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("binary","source","cache","prompt","out"):
        p.add_argument(key, type=Path)
    args = p.parse_args()
    with args.out.open("x") as f:
        json.dump(campaign(args), f, indent=2)
        f.write("\n")
