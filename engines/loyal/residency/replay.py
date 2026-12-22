# SPDX-License-Identifier: GPL-3.0-only
"""Replay bounded online expert retention from measured DSH serial and tag traces."""
import argparse
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import struct

from engines.loyal.plan import EXPERTS, LAYERS, SLOT, TOP_K

BINARY = "b9356338114d897374a78721db7805ed48d4a1dadfda623f8c6d6fd4f1516a11"
RECEIPTS = {
    "off-0": "a4232bc78790fcca6490a11fda3328e15455dfd5e6c2e8869b73d5dbc61bfc5b",
    "low-0": "a4283fe928c9f44fabd6b0590e46c76bb05a0265d10ac38e00849df8848f2fc3",
    "specialist-0": "7907cf900bf8b4fe47786720e235943c1011512100a573c2b391992fad773d8d",
    "off-1": "336b7b28e7ad56a9d4d054fd697f5f9833c8918b899ec27f3b2b54d6e149be86",
    "low-1": "17c7a82d2b70c965fb8f2f157bd1be0c3af94fbe8c24f44b5c0d3a434be757f6",
    "specialist-1": "6caa591a7357bdeb0bfcd4a2431f206cd6398b58425030511121888aa2271ee9",
}
SLOTS, PREFIX, CHUNK = 2048, 374, 64
HALF = 1.5 * SLOTS / (LAYERS * TOP_K)
STEP = LAYERS * EXPERTS


def check(ok):
    if not ok:
        raise ValueError("inconsistent residency replay")


@dataclass(frozen=True)
class Event:
    layer: int
    rows: tuple
    keys: frozenset
    hold: bool = False


def events(raw, positions, phase):
    """Prefix is layer-major. Each suffix chunk or feedback block is layer-ordered."""
    check(phase in ("prefix", "suffix", "feedback") and len(raw) == positions * STEP)
    check(positions > 0 or phase == "feedback")
    flat = memoryview(raw)
    check(phase != "feedback" or positions <= 9)
    width = CHUNK
    chunks = [(i, min(width, positions-i)) for i in range(0, positions, width)]
    order = ((l, i, n) for l in range(LAYERS) for i, n in chunks) if phase == "prefix" else (
        (l, i, n) for i, n in chunks for l in range(LAYERS))
    offset = 0
    for layer, start, n in order:
        rows = []
        for _ in range(n):
            row = flat[offset:offset+EXPERTS]
            check(len(set(row)) == EXPERTS)
            rows.append(bytes(row[:TOP_K]))
            offset += EXPERTS
        yield Event(layer, tuple(rows), frozenset(b"".join(rows)),
                    phase == "prefix" and start + n < positions)
    check(offset == len(raw))


def normalize(block, width):
    check(1 <= width <= 9 and len(block) == width*STEP)
    return b"".join(block[i:i+EXPERTS] for token in range(width)
                    for layer in range(LAYERS) for i in [(layer*width+token)*EXPERTS])


def feedback(ranks, offset, blocks, tail, mode):
    """Count all executed blocks. Hash only accepted positions in canonical order."""
    accepted = bytearray()
    data = []
    rejections = executed = 0
    for width, advance, replay in blocks:
        check(1 <= advance <= width <= 9 and (mode or width == 1)
              and replay == (advance if advance < width else 0)
              and len(accepted)//STEP + width <= 63)
        raw = ranks[offset:offset+width*STEP]
        data.extend(events(raw, width, "feedback"))
        chunk = normalize(raw, width)[:advance*STEP]
        offset += width*STEP
        if replay:
            again = ranks[offset:offset+replay*STEP]
            check(normalize(again, replay) == chunk)
            data.extend(events(again, replay, "feedback"))
            rejections += 1
            offset += replay*STEP
        executed += width + replay
        accepted.extend(chunk)
    check(len(accepted) == tail*STEP)
    return offset, data, bytes(accepted), rejections, executed


def load(root, name):
    """Only pinned runs. Verify raw logs, all executed ranks and the accepted chain."""
    check(name in RECEIPTS)
    panel, arm = name.split("-")
    mode = int(arm)
    stem = root / (name if name == "off-1" else "checked-" + name)
    raw = stem.with_suffix(".json").read_bytes()
    check(sha256(raw).hexdigest() == RECEIPTS[name])
    doc = json.loads(raw)
    trial = stem.with_suffix(".jsonl").read_bytes()
    ranks = stem.with_suffix(".ranks").read_bytes()
    check(doc["binary"] == BINARY and doc["panel"] == panel and doc["mode"] == mode
          and doc["console_qualified"] is False and doc["slots"] == SLOTS
          and doc["cap"] == 64 and doc["prefix"] == PREFIX
          and doc["trial_sha256"] == sha256(trial).hexdigest()
          and doc["raw_ranks_sha256"] == sha256(ranks).hexdigest())
    head, *jobs = map(json.loads, trial.splitlines())
    check(len(jobs) == len(doc["jobs"]) == (16 if panel == "specialist" else 12)
          and all(head[k] == doc[k] for k in head))
    data = {"prefix": list(events(ranks[:PREFIX*STEP], PREFIX, "prefix"))}
    measured = {"prefix": head["prefix_expert_bytes"]}
    offset = PREFIX*STEP
    check(doc["prefix_ranks_sha256"] == sha256(ranks[:offset]).hexdigest())
    executed_total = accepted_total = rejected_total = 0
    paired = sha256(ranks[:offset])
    for i, (job, ref) in enumerate(zip(jobs, doc["jobs"], strict=True)):
        n, tail = job["prompt"] - PREFIX, job["output"] - 1
        check(job["job"] == ref["job"] == i and n > 0 and 0 <= tail < 64
              and job["positions"] == job["prompt"] + tail
              and job["proposed_matches"] == tail-len(job["blocks"]) == ref["matches"])
        suffix = ranks[offset:offset+n*STEP]
        data[f"{i}.suffix"] = list(events(suffix, n, "suffix"))
        offset, executed, accepted, rejects, steps = feedback(
            ranks, offset+n*STEP, job["blocks"], tail, mode)
        data[f"{i}.feedback"] = executed
        check(job["rejections"] == ref["rejected_blocks"] == rejects and ref["executed"] == steps
              and ref["ranks_sha256"] == sha256(suffix+accepted).hexdigest())
        # Serial and tag arms must agree on every prompt, accepted rank
        # permutation and score hash. Exclude only speculative work here.
        check(all(job[k] == ref[k] for k in ("scores_sha256", "stop", "output", "prompt")))
        paired.update(struct.pack("<HH?", n, tail, job["stop"]))
        for field in ("prompt_sha256", "ranks_sha256", "scores_sha256"):
            paired.update(bytes.fromhex(ref[field]))
        accepted_total += tail
        executed_total += steps
        rejected_total += rejects
        for phase, source in (("suffix", "prefill"), ("feedback", "decode")):
            measured[f"{i}.{phase}"] = job[source]["expert_bytes"]
            check(job[source]["expert_bytes"] == ref[source]["expert_bytes"])
    check(offset == len(ranks))
    binding = {k: doc[k] for k in (
        "raw_ranks_sha256", "prefix_ranks_sha256", "trial_sha256", "reference_sha256")}
    binding.update(executed_feedback=executed_total, accepted_feedback=accepted_total,
                   rejected_blocks=rejected_total, accepted_chain_sha256=paired.hexdigest())
    return data, measured, binding


def quota(limit, layer):
    return limit // LAYERS + (layer < limit % LAYERS)


@dataclass(frozen=True)
class Policy:
    name: str
    release: bool = True
    half: float = HALF
    suffix_once: bool = False


BASE = Policy("base", release=False)
FULL = Policy("full")
EXPLORATORY = (Policy("fast", half=HALF/2), Policy("slow", half=HALF*2),
               Policy("slower", half=HALF*4), Policy("once", suffix_once=True))


class Cache:
    """One bounded cache per experiment. No future events, outputs or case labels."""
    def __init__(self, policy):
        self.policy = policy
        self.resident = [set() for _ in range(LAYERS)]
        self.scores = [[0.] * EXPERTS for _ in range(LAYERS)]
        self.occupied = self.peak = 0
        self.released = False
        self.active_layer = None

    def request(self, event, phase, bonus=None):
        check(phase in ("prefix", "suffix", "feedback") and (not event.hold or phase == "prefix"))
        check(self.active_layer is None or
              (phase == "prefix" and self.active_layer == event.layer))
        self.active_layer = event.layer if event.hold else None
        if phase != "prefix":
            self.released = True
        check(phase != "prefix" or not self.released)
        layer = event.layer
        p = self.policy
        half = p.half if self.released else HALF
        slots = SLOTS if self.released and p.release else SLOTS - EXPERTS
        cap = EXPERTS if event.hold else quota(slots, layer)
        decay = .5 ** (1 / half)
        rows = (event.keys,) if phase == "suffix" and p.suffix_once else event.rows
        factor = decay ** len(rows)
        score = [s * factor for s in self.scores[layer]]
        for t, row in enumerate(rows):
            weight = decay ** (len(rows) - 1 - t)
            for x in row:
                score[x] += weight
        self.scores[layer] = score
        before = self.resident[layer]
        misses = event.keys - before
        # The current hits are evaluated before any retirement. Weak misses
        # run from verified private staging and never need a resident slot.
        eligible = before | event.keys
        # Optional development-only tie/priority experiment. Never alter
        # accumulated scores, requested IDs or which records are eligible.
        priority = score if not bonus else [s + bonus.get(i, 0.) for i, s in enumerate(score)]
        keep = eligible if len(eligible) <= cap else set(
            sorted(eligible, key=lambda x: (-priority[x], x))[:cap])
        self.occupied += len(keep) - len(before)
        self.peak = max(self.peak, self.occupied)
        check(0 <= self.occupied <= SLOTS)
        self.resident[layer] = keep
        return sorted(misses), len(misses - keep)


def run(data, policy):
    cache = Cache(policy)
    fills, bypass, waves = {}, {}, {}
    sequence = sha256()
    for key, batch in data.items():
        phase = key.split(".")[-1]
        fills[key] = bypass[key] = waves[key] = 0
        for event in batch:
            ids, skip = cache.request(event, phase)
            sequence.update(bytes((event.layer,)) + struct.pack("<H", len(ids)) + bytes(ids))
            fills[key] += len(ids)
            bypass[key] += skip
            waves[key] += (len(ids) + 7) // 8
    suffix = sum(n for k, n in fills.items() if k.endswith(".suffix"))
    feedback = sum(n for k, n in fills.items() if k.endswith(".feedback"))
    check(cache.active_layer is None)
    return dict(records=sum(fills.values()), logical_bytes=sum(fills.values())*SLOT,
                prefix=fills["prefix"], suffix=suffix, feedback=feedback,
                after_prefix=suffix+feedback, peak_slots=cache.peak, final_slots=cache.occupied,
                jobs8=sum(waves.values()), bypassed=sum(bypass.values()),
                ordered_miss_sha256=sequence.hexdigest(), phase_records=fills)


def evaluate(root, name):
    data, measured, binding = load(root, name)
    results = {}
    exploratory = {}
    for p in (BASE, FULL) + (EXPLORATORY if name in ("off-0", "low-0") else ()):
        result = run(data, p)
        if p == BASE:
            check(measured == {k: n*SLOT for k, n in result["phase_records"].items()})
        check(result["prefix"] * SLOT == measured["prefix"])
        group = exploratory if p in EXPLORATORY else results
        group[p.name] = result
        print(name, p.name, *(result[k] for k in (
            "prefix", "suffix", "feedback", "records", "logical_bytes", "peak_slots", "jobs8")), flush=True)
    return dict(name=name, verification_sha256=RECEIPTS[name], **binding,
                phases_checked=len(measured), results=results, exploratory=exploratory)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    panels = {name: evaluate(args.folder, name) for name in RECEIPTS}
    for arm in ("off", "low", "specialist"):
        first, second = panels[arm+"-0"], panels[arm+"-1"]
        check(first["accepted_chain_sha256"] == second["accepted_chain_sha256"])
    report = dict(scope="Online replay of pinned Strix traces, logical expert reads only",
                  console_qualified=False, binary=BINARY, slots=SLOTS, slot_bytes=SLOT,
                  prefix_ids=PREFIX, policies=[vars(p) for p in (BASE, FULL)],
                  development_only=[vars(p) for p in EXPLORATORY], panels=list(panels.values()))
    with args.out.open("x") as out:
        print(json.dumps(report, indent=2, allow_nan=False), file=out)


if __name__ == "__main__":
    main()
