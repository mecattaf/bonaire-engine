# SPDX-License-Identifier: GPL-3.0-only
"""Compare main-only disk profile to a complete serial reference and its pair checks."""

from hashlib import sha256
import argparse
import json
from pathlib import Path


def require(condition, error):
    if not condition:
        raise ValueError(error)


def bytes_after_prompt(report, prefix=""):
    stats = report.get("counts", report)
    return sum(
        v["bytes"] - stats["after_prompt"][k]["bytes"]
        for k, v in stats["total"].items()
        if k.startswith(prefix)
    )


def compare(graph, folder, name):
    def load(path):
        return json.loads(path.read_text())

    path = graph / "exclusive"
    serial = load(graph / f"{name}-mtp.json")
    packed = load(folder / f"{name}-disk.json")
    single = load(path / f"{name}-serial.json")["result"]
    pair = load(path / f"{name}-pair.json")["result"]
    before, after = packed["after_prompt"], packed["final"]
    feed = packed["feedback"]
    require(packed["interfaces"] == ["lo"] and packed["console_qualified"] is False, "scope")
    require(
        packed["case"] == name and packed["output"] == serial["output"] == single["output"],
        "output IDs",
    )
    require(
        len(packed["prompt"]) == serial["prompt"] and len(feed) == len(packed["output"]) - 1,
        "length",
    )
    require(
        pair["bitwise_target_logits"] and pair["committed_route_ids_equal"], "paired verification"
    )
    require(single["rows"] == serial["rows"], "serial verification")
    require(pair["verified_logits"] == len(feed), "verification count")
    for step, expected in zip(feed, serial["rows"], strict=True):
        require(step["logits_sha256"] == expected["logits_sha256"], "feedback logits")
    routes = (graph / f"{name}-mtp.u8").read_bytes()
    require(len(routes) == (serial["prompt"] + len(feed)) * 328, "route trace length")
    main_ids = b"".join(routes[i : i + 320] for i in range(0, len(routes), 328))
    require(sha256(main_ids).hexdigest() == packed["routes_sha256"], "committed routes")
    for key in ("checked_bytes", "checked_calls"):
        require(after[key] - before[key] == sum(s[key] for s in feed), "incomplete counters")

    def delta(k):
        return sum(
            v.get(k, 0) - before["experts"][stride].get(k, 0)
            for stride, v in after["experts"].items()
        )

    require(
        sum(delta(k) for k in ("misses", "device_hits", "host_hits")) == 320 * len(feed), "routes"
    )

    def diff(key):
        return after["lookups"][key] - before["lookups"][key]

    require(diff("per_layer_token_embd.weight.requests") == len(feed) * 16, "ngram request count")
    require(
        diff("per_layer_token_embd.weight.leaves")
        + diff("token_embd.weight.leaves")
        + delta("misses")
        == after["checked_calls"] - before["checked_calls"],
        "lookup and expert total",
    )
    require(
        all(int(k) * v["misses"] == v["bytes"] for k, v in after["experts"].items()),
        "expert accounting",
    )
    traffic = sorted(t["checked_bytes"] for t in feed)
    return dict(
        case=name,
        feedback_steps=len(feed),
        exact_target_logits_and_routes=True,
        prompt_positions=serial["prompt"],
        device_bytes=packed["device_bytes"],
        host_capacity_bytes=packed["host_capacity_bytes"],
        cold_payload_through_first_prediction=before["checked_bytes"],
        cold_experts_through_first_prediction=sum(v["bytes"] for v in before["experts"].values()),
        lru_with_draft=bytes_after_prompt(serial),
        exclusive_with_draft=bytes_after_prompt(single),
        exclusive_main_component=bytes_after_prompt(single, "main-"),
        exclusive_pair_with_draft=bytes_after_prompt(pair),
        disk_experts=delta("bytes"),
        disk_records=delta("misses"),
        disk_checked_payload=sum(traffic),
        disk_checked_calls=after["checked_calls"] - before["checked_calls"],
        disk_mean_payload=sum(traffic) / len(feed),
        disk_p50_payload=traffic[len(feed) // 2],
        disk_p95_payload=traffic[(len(feed) * 95 - 1) // 100],
        disk_max_payload=max(traffic),
        engram_hits=diff("per_layer_token_embd.weight.hits"),
        engram_leaves=diff("per_layer_token_embd.weight.leaves"),
        embedding_leaves=diff("token_embd.weight.leaves"),
        console_qualified=False,
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("graph", type=Path)
    ap.add_argument("folder", type=Path)
    args = ap.parse_args()
    print(
        json.dumps(
            [compare(args.graph, args.folder, k) for k in ("code", "chat", "paris")], indent=2
        )
    )
