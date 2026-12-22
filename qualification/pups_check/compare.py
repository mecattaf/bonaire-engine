# SPDX-License-Identifier: GPL-3.0-only
"""Compare three saved 443-position receipts from one boot. Offline, no trial execution."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

if __package__:
    from . import check, layer
else:
    import check
    import layer


ARMS = ("control", "layer", "group")
POSITIONS = 443
SLOT_BYTES = 850688


def arm(name, spec, layer_trials):
    folder, trials, intervals = spec
    check.require(type(intervals) is int, "invalid planned interval count")
    control = name == "control"
    # The control borrows only its input from the layer preview.
    result = layer.review("443", folder, layer_trials if control else trials, intervals,
                          trials if control else None, group=name == "group")
    check.require(result["stage"] == name+"-443" and
                  result["control_replay_match"] is control and
                  result["layer_preview_match"] is (name == "layer") and
                  result.get("group_preview_match", False) is (name == "group"),
                  "unlike preview or stage")
    w = result["system_window"]
    # Recover the identity and absolute stamps absent from layer.py's printed
    # summary. Only the validated, enclosing samples contribute to w.
    rows = check.records(folder/"observer.jsonl", intervals+1)
    left = next(rows)
    for _ in range(w["first_interval"]-1):
        left = next(rows)
    boot = left["boot_id"]
    start, end = check.timing(folder, result["stage"], boot, True, 0)
    check.require(end-start == w["trial_ns"] and
                  left["monotonic_ns"] == start-w["leading_ns"] and
                  left["nfs_rsize"] == w["nfs_rsize"], "changed trial window")
    identity = (boot, left["interface"], left["irq"], tuple(sorted(left["cpus"])), w["nfs_rsize"])

    # The counters can start inside the left collection, before its final
    # timestamp. Use its earliest possible sample for contamination checks.
    ops = w["nfs_read_ops"]
    server = w["nfs_server_read_bytes"]
    size = result["expert_bytes"]
    misses = size//SLOT_BYTES
    requests = (layer.GROUP_CASES if name == "group" else layer.CASES)["443"][1]
    result.update(begin_ns=start, end_ns=end,
                  earliest_counter_ns=left["monotonic_ns"]-left["collection_ns"],
                  latest_counter_ns=end+w["trailing_ns"],
                  planned_intervals=intervals, stdout_sha256=check.digest(folder/"stdout.jsonl"),
                  schedule_requests=requests, schedule_hits=requests-misses, expert_fills=misses,
                  expert_bytes_per_input=size/POSITIONS,
                  step_ms_per_input=result["step_ms"]/POSITIONS,
                  window_server_bytes_per_read=server/ops if ops else None,
                  window_server_bytes_per_second=server*10**9/w["elapsed_ns"])
    return identity, result


def difference(first, second):
    # Signed changes in absolute observations. No inferred cache ratio or
    # subtraction of presumed model traffic from whole-root samples.
    return dict(
        expert_fills=second["expert_fills"]-first["expert_fills"],
        expert_bytes=second["expert_bytes"]-first["expert_bytes"],
        step_ms=round(second["step_ms"]-first["step_ms"], 3),
        load_ms=round(second["load_ms"]-first["load_ms"], 3),
        **{k: second["system_window"][k]-first["system_window"][k]
           for k in ("trial_ns", "elapsed_ns", "nfs_server_read_bytes", "nfs_read_ops", "rx_bytes")})


def compare(control, layer_arm, group):
    results = {}
    identities = []
    for name, spec in zip(ARMS, (control, layer_arm, group), strict=True):
        identity, results[name] = arm(name, spec, layer_arm[1])
        identities.append(identity)
    check.require(len(set(identities)) == 1, "unlike boot, interface, IRQ, CPU set or NFS read size")
    check.require(len({r["input_sha256"] for r in results.values()}) == 1, "unlike inputs")
    check.require(len({r["binary_sha256"] for r in results.values()}) == 3, "repeated preview binary")
    order = sorted(ARMS, key=lambda a: results[a]["begin_ns"])
    for a, b in zip(order, order[1:]):
        x, y = results[a], results[b]
        check.require(x["latest_counter_ns"] <= y["begin_ns"] and
                      x["end_ns"] <= y["earliest_counter_ns"],
                      "trial intersects another trial or its counter window")
    boot, interface, irq, cpus, rsize = identities[0]
    return dict(scope="Offline 443-position preview comparisons. Whole-root observer windows.",
                console_qualified=False, admission_checked=False, inference_supported=False,
                executable_identity_observed=False, causal_speedup_established=False,
                positions=POSITIONS, predictions_per_trial=1, order=order,
                boot_id_sha256=hashlib.sha256(boot.encode("ascii")).hexdigest(),
                interface=interface, irq=irq, cpus=cpus, nfs_rsize=rsize,
                observer_script_sha256=check.digest(check.BASE/"pups_probe/observe.py"),
                expected_model_manifest_sha256=check.MANIFESTS["MODEL.sha256"],
                arms=results,
                differences={b+"_minus_"+a: difference(results[a], results[b])
                             for a,b in (("control", "layer"), ("layer", "group"), ("control", "group"))})


def main(args):
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for name in ARMS:
        p.add_argument("--"+name, nargs=3, required=True, action="append",
                       metavar=("RECEIPT", "TRIALS", "INTERVALS"))
    opt = p.parse_args(args)
    if any(len(getattr(opt, name)) != 1 for name in ARMS):
        p.error("supply exactly one receipt for each preview")
    try:
        specs = [(Path(folder), Path(trials), int(count)) for folder, trials, count in
                 (getattr(opt, name)[0] for name in ARMS)]
        result = compare(*specs)
    except (OSError, ValueError, RecursionError, OverflowError) as exc:
        print(f"Stop. {exc}", file=sys.stderr)
        return exc.status if isinstance(exc, check.FailedStatus) else 1
    print(json.dumps(result, sort_keys=True, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
