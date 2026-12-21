"""Reproduce the v2 Jaguar role experiment in a clean Strix scratch directory."""

import argparse
import json
import os
import struct
import subprocess
from hashlib import sha256
from pathlib import Path

from engines.loyal.plan import SLOT
from engines.loyal.pups.replay import batches, measure

ROLES = ("implement", "review", "test", "design")
POLICIES = ("lru", "segmented", "admit")


def write_inputs(folder, evidence):
    def save(name, ids):
        (folder / f"{name}.u32").write_bytes(struct.pack(f"<{len(ids)}I", *ids))

    coding = json.loads((evidence / "coding.json").read_text())
    save("coding", coding)
    save("one", coding[:1])
    for name in ROLES:
        role = json.loads((evidence / "roles" / f"{name}.json").read_text())
        save("role-" + name, role["prefix_ids"] + role["suffix_ids"])


def digest(values):
    return sha256(json.dumps(values, separators=(",", ":")).encode()).hexdigest()


def summarize(folder, name, reference):
    requests, steps, rows = batches(folder, name)
    setup, prompt, last = rows[0], rows[1], rows[-1]
    policy = POLICIES[setup["policy"]]
    replay = measure(requests, steps, setup["slots"], policy)
    if (
        replay["prompt_misses"] * SLOT != prompt["expert_bytes_total"]
        or replay["decode_misses"] * SLOT
        != last["expert_bytes_total"] - prompt["expert_bytes_total"]
    ):
        raise ValueError(f"native and replay differ for {name}")
    result = {
        "prompt": prompt["positions"],
        "decode": steps,
        "load_ms": setup["load_ms"],
        "prompt_ms": prompt["step_ms"],
        "decode_ms": round(sum(r["step_ms"] for r in rows[2:]), 3),
        "prompt_experts": replay["prompt_misses"],
        "decode_experts": replay["decode_misses"],
        "input_reads": last["input_reads"],
        "peak_kib": last["peak_kib"],
        "engram_bytes": last["engram_bytes_total"],
        "blocked_ms": last["blocked_ms_total"],
        "ranks_sha256": sha256((folder / f"{name}.ranks").read_bytes()).hexdigest(),
        "logits_sha256": digest([r["logits"] for r in rows[1:]]),
        "top5_sha256": digest([r["top5"] for r in rows[1:]]),
    }
    for k in ("ranks_sha256", "logits_sha256", "top5_sha256"):
        if result[k] != reference[k]:
            raise ValueError(f"{k} changed for {name}")
    return result


def compare(folder, evidence):
    prior = json.loads((evidence / "native" / "measured.json").read_text())
    stats = {r: summarize(folder, r, prior["roles"][r]["lru"]) for r in ROLES}
    totals = {
        k: round(sum(row[k] for row in stats.values()), 3)
        for k in (
            "prompt",
            "decode",
            "prompt_ms",
            "decode_ms",
            "prompt_experts",
            "decode_experts",
            "input_reads",
            "engram_bytes",
            "blocked_ms",
        )
    }
    return {
        "scope": "Strix synthetic telemetry, original v2 weights. First prompt prediction "
        "and 48 further greedy positions per role. No cache flush. All 256 ranks per layer "
        "and printed top-five scores and IDs match the pre-SIMD LRU baseline.",
        "console_qualified": False,
        "roles": stats,
        "totals": totals,
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("binary", "source", "cache", "evidence", "folder"):
        p.add_argument(key, type=Path)
    p.add_argument("--policy", choices=POLICIES, default="admit")
    a = p.parse_args()
    if a.binary.name != "test-pups":
        p.error("requires the lab binary")
    a.folder.mkdir(parents=True, exist_ok=False)
    write_inputs(a.folder, a.evidence)
    env = {k: v for k, v in os.environ.items() if not k.startswith("PUPS_")}
    env.update(PUPS_RANKS="1", PUPS_POLICY=str(POLICIES.index(a.policy)), PUPS_SLOTS="2701")
    for role in ROLES:
        with (
            (a.folder / f"{role}.results").open("xb") as out,
            (a.folder / f"{role}.ranks").open("xb") as ranks,
        ):
            subprocess.run(
                [
                    a.binary.resolve(),
                    a.source,
                    a.cache,
                    "mock",
                    a.folder / f"role-{role}.u32",
                    "49",
                ],
                env=env,
                stdout=out,
                stderr=ranks,
                check=True,
            )
    print(json.dumps(compare(a.folder, a.evidence), indent=2))
