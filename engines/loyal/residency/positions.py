# SPDX-License-Identifier: GPL-3.0-only
"""Development only. Consult already observed feedback at similar within-job positions."""
import argparse
import json
from pathlib import Path

from . import replay as r

DEVELOPMENT = ("off-0", "low-0")
STEPS = 63
# Unit bonuses to distinct observed IDs. Four positions is the primary
# hypothesis. Other windows and displacement are sensitivity controls.
ARMS = {
    "full": (0, False),
    "next_four": (4, False),
    "displaced": (4, True),
    "next_one": (1, False),
    "next_eight": (8, False),
}


class History:
    """One old top-eight row per layer and step, latest job reaching each step."""
    def __init__(self, horizon, displaced=False):
        r.check(0 <= horizon <= STEPS)
        self.horizon = horizon
        self.displaced = displaced
        self.rows = [[] for _ in range(r.LAYERS)]
        self.next = [None] * r.LAYERS

    def observe(self, event, phase):
        layer = event.layer
        history = self.rows[layer]
        if phase == "prefix":
            return {}
        if phase == "suffix":
            self.next[layer] = 0
        else:
            t = self.next[layer]
            r.check(phase == "feedback" and len(event.rows) == 1
                    and t is not None and 0 <= t <= len(history) and t < STEPS)
            # Replace only the current position. Indices greater than t
            # have not yet been reached in this job. Never query <= t.
            if t < len(history):
                history[t] = event.rows[0]
            else:
                history.append(event.rows[0])
            self.next[layer] = t+1
        start = self.next[layer]
        remaining = len(history) - start
        # Rotate only the untouched historical suffix. This preserves the
        # number of consulted rows even when earlier jobs were very short.
        shift = remaining//2 if self.displaced else 0
        return {key: 1. for i in range(min(self.horizon, remaining))
                for key in history[start + ((shift+i) % remaining)]}


def simulate(data, horizon, displaced):
    cache = r.Cache(r.FULL)
    history = History(horizon, displaced)
    costs = {}
    seen = 0
    for key, batch in data.items():
        phase = key.split(".")[-1]
        costs[key] = 0
        for event in batch:
            bonus = history.observe(event, phase)
            seen += bool(bonus)
            missed, _ = cache.request(event, phase, bonus)
            costs[key] += len(missed)
    return dict(records=sum(costs.values()), logical_bytes=sum(costs.values()) * r.SLOT,
                suffix=sum(v for k, v in costs.items() if k.endswith(".suffix")),
                feedback=sum(v for k, v in costs.items() if k.endswith(".feedback")),
                peak_slots=cache.peak, events_with_prior=seen, phase_records=costs)


def reverse_jobs(data):
    jobs = list(dict.fromkeys(k.split(".")[0] for k in data if k != "prefix"))
    return {"prefix": data["prefix"], **{f"{j}.{phase}": data[f"{j}.{phase}"]
            for j in reversed(jobs) for phase in ("suffix", "feedback")}}


def compare(data):
    results = {name: simulate(data, *spec) for name, spec in ARMS.items()}
    full = results["full"]["phase_records"]
    r.check(full == r.run(data, r.FULL)["phase_records"])
    first = list(data)[:3]
    for result in results.values():
        r.check(all(result["phase_records"][k] == full[k] for k in first))
    r.check(results["next_four"]["events_with_prior"] == results["displaced"]["events_with_prior"])
    return results


def assess(root, name):
    r.check(name in DEVELOPMENT)
    data, _, _ = r.load(root, name)
    r.check(all(len(v) == r.LAYERS for k, v in data.items() if k.endswith(".suffix")))
    return dict(name=name, verification_sha256=r.RECEIPTS[name],
                recorded_order=compare(data), reversed_order=compare(reverse_jobs(data)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    report = dict(scope="Development-only serial replay. Logical expert reads. No new inference.",
                  console_qualified=False, top8_packed_payload=STEPS*r.LAYERS*r.TOP_K,
                  panels=[assess(args.folder, name) for name in DEVELOPMENT])
    with args.out.open("x") as out:
        print(json.dumps(report, indent=2, allow_nan=False), file=out)
    for panel in report["panels"]:
        for order in ("recorded_order", "reversed_order"):
            print(panel["name"], order)
            for name, arm in panel[order].items():
                print(name, arm["records"], arm["suffix"], arm["feedback"])


if __name__ == "__main__":
    main()
