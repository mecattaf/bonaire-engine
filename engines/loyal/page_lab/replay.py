# SPDX-License-Identifier: GPL-3.0-only
"""Cold, bounded file-page LRU behind a verified, finite expert cache. CPU replay only."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct

from engines.loyal.seek_lab import replay as seek
from engines.loyal.residency import replay as r

PAGE = 4096
MIB = 1 << 20
CAPS = (0, 64, 128, 256, 512, 1024)
NAMES = ("off-1", "low-1", "specialist-1")
PINS = {
    "residency/replay.json": "38c228954c7eee901679f253443e656b8a85a28bb760659f184bd21be057b834",
    "seek_lab/replay.json": "6ef369cd68ebc0aced2c68d77163f1d592e1145c97c1d1f8b783341d7e104ad3",
    "morning/release.json": "033e58c569af5744b2b84bf34f797eb8ea27cdd2b9e07756dc60aac68a945df9",
}


def check(condition):
    if not condition:
        raise ValueError("inconsistent page replay")


def parts(key):
    """Split one record into shared edge pages and an indivisible private interval."""
    check(0 <= key < r.LAYERS * r.EXPERTS)
    start, end = key*r.SLOT, (key+1)*r.SLOT
    a, left = divmod(start, PAGE)
    b, right = divmod(end, PAGE)
    if left:
        yield a, 1
        a += 1
    if b > a:
        yield a, b-a
    if right:
        yield b, 1


class Distances:
    """Fenwick tree over last visits, weighted by the length of each interval."""
    def __init__(self, n):
        self.tree = [0] * (3*n+1)
        self.last = {}
        self.clock = 0

    def add(self, i, count):
        while i < len(self.tree):
            self.tree[i] += count
            i += i & -i

    def access(self, start, count):
        # All pages strictly inside this record recur together, in the same order.
        # Each then sees every other page in that interval once between visits.
        # Count the interval itself plus all more recently distinct pages.
        prev = self.last.get(start)
        newer = 0
        if prev is not None:
            i = prev
            while i:
                newer += self.tree[i]
                i -= i & -i
            self.add(prev, -count)
        self.clock += 1
        check(self.clock < len(self.tree))
        self.add(self.clock, count)
        self.last[start] = self.clock
        if prev is None:
            return None
        total = 0
        i = self.clock
        while i:
            total += self.tree[i]
            i -= i & -i
        return total - newer + count


def pages(ids, capacities):
    """Report exact page misses plus ideal contiguous request spans within one pread."""
    check(capacities and all(type(cap) is int and cap >= 0 for cap in capacities))
    distances = Distances(len(ids))
    counters = [[0, 0, 0, 0, 0] for _ in capacities]
    touched = cold = 0
    for key in ids:
        segments = []
        for start, count in parts(key):
            threshold = distances.access(start, count)
            touched += count
            cold += count if threshold is None else 0
            segments.append((count, threshold))
        for cap, stats in zip(capacities, counters, strict=True):
            run = missed = 0
            for count, threshold in segments:
                if threshold is None or threshold > cap:
                    run += count
                    missed += count
                elif run:
                    stats[1] += (run+15)//16
                    stats[2] += 1
                    run = 0
            if run:
                stats[1] += (run+15)//16
                stats[2] += 1
            stats[0] += missed
            stats[3] += missed == 0
            stats[4] += sum(c for c, t in segments if c == 1 and t is not None and t <= cap)
    result = []
    for cap, (misses, medium, large, avoided, edges) in zip(capacities, counters, strict=True):
        check(cold <= misses <= touched and large <= medium <= misses)
        result.append(dict(cache_pages=cap, page_references=touched, unique_pages=cold,
                           page_hits=touched-misses, shared_edge_hits=edges,
                           cached_records=avoided, missed_bytes=PAGE*misses,
                           spans_4k=misses, spans_64k=medium, spans_1m=large))
    return result


def events(data, grouped):
    """Exactly the chronological release order or four_jobs with one suffix trim."""
    if not grouped:
        for phase, batch in data.items():
            for e in batch:
                yield phase, [e]
        return
    pre = data["prefix"]
    check(len(pre) == 6*r.LAYERS)
    for start in range(0, len(pre), 6):
        yield "prefix", pre[start:start+6]
    jobs = (len(data)-1)//2
    check(jobs % 4 == 0)
    for i in range(0, jobs, 4):
        for layer in range(r.LAYERS):
            group = [data[f"{j}.suffix"][layer] for j in range(i, i+4)]
            yield f"{i}.suffix", group
        for j in range(i, i+4):
            for e in data[f"{j}.feedback"]:
                yield f"{j}.feedback", [e]


def sequence(data, grouped, slots):
    """Parameterize the native score half-life, quotas and active-layer reserve together."""
    check(512 <= slots <= 4096)
    decay = .5**(1 / min(32., max(4., 1.5*slots/320.)))
    score = [[0.] * r.EXPERTS for _ in range(r.LAYERS)]
    keep = [set() for _ in range(r.LAYERS)]
    out, phases = [], {}
    framed, order = sha256(), seek.Order()
    occupied = peak = 0
    for phase, group in events(data, grouped):
        layer = group[0].layer
        check(all(e.layer == layer for e in group))
        rows = [row for e in group for row in e.rows]
        check(1 <= len(rows) <= r.CHUNK * len(group))
        demand = set()
        s = score[layer]
        for j in range(0, len(rows), r.CHUNK):
            block = rows[j:j+r.CHUNK]
            factor = decay**len(block)
            s = [x*factor for x in s]
            for t, row in enumerate(block):
                weight = decay**(len(block)-1-t)
                for k in row:
                    demand.add(k)
                    s[k] += weight
        score[layer] = s
        prior = keep[layer]
        missing = sorted(demand - prior)
        framed.update(bytes([layer]) + struct.pack("<H", len(missing)) + bytes(missing))
        ids = seek.global_ids(layer, missing)
        order.add(ids)
        out.extend(ids)
        phases[phase] = phases.get(phase, 0) + len(ids)
        limit = slots-r.EXPERTS if phase == "prefix" else slots
        cap = r.EXPERTS if group[-1].hold else r.quota(limit, layer)
        keep[layer] = set(sorted(prior | demand, key=lambda x: (-s[x], x))[:cap])
        occupied += len(keep[layer]) - len(prior)
        peak = max(peak, occupied)
        check(0 <= occupied <= slots)
    summary = dict(slots=slots, peak_slots=peak, records=len(out),
                   u32_misses_sha256=sha256(struct.pack(f"<{len(out)}I", *out)).hexdigest(),
                   ordered_lists_sha256=order.digest.hexdigest(),
                   ordered_miss_sha256=framed.hexdigest())
    return out, phases, summary


def fixed_bytes(grouped):
    # verify.cpp, suffix_wave.h. 374-prefix, 64 output cap, charge the full reserves.
    return (3440 + 2*6 + 4 + 68 + 84 + (228 + 12*6 + 8 if grouped else 0))*MIB


def budget(grouped, cache_bytes):
    check(cache_bytes >= 0 and cache_bytes % PAGE == 0)
    free = seek.FIXTURE - fixed_bytes(grouped) - cache_bytes
    slots = min(4096, free // r.SLOT)
    check(slots >= 512)
    return slots, free - slots*r.SLOT


def pin(path):
    raw = (seek.EVIDENCE/path).read_bytes()
    check(sha256(raw).hexdigest() == PINS[path])
    return json.loads(raw)


def assess(root, name, refs, schedules, release):
    data, _, binding = r.load(root, name)
    ref, = (p for p in refs if p["name"] == name)
    schedule, = (p for p in schedules if p["name"] == name)
    check(all(binding[k] == ref[k] for k in binding))
    check(schedule["tags"] and schedule["source_sha256"] == r.RECEIPTS[name])
    full = ref["results"]["full"]
    natural = schedule["schedules"][0]["full_order"]["natural"]
    wave = schedule["four_suffixes"]
    trial = root / ((name if name == "off-1" else "checked-"+name) + ".jsonl")
    raw = trial.read_bytes()
    check(sha256(raw).hexdigest() == binding["trial_sha256"])
    _, *jobs = map(json.loads, raw.splitlines())
    check(seek.four_jobs(data, seek.queues(data, jobs), schedule["emitted"], True) == wave)
    report = dict(name=name, emitted=schedule["emitted"], raw_ranks_sha256=binding["raw_ranks_sha256"])
    for grouped, kind in ((False, "release"), (True, "grouped")):
        ids, phases, digest = sequence(data, grouped, r.SLOTS)
        if grouped:
            check(digest["u32_misses_sha256"] == wave["u32_misses_sha256"] ==
                  schedule["virtual_trim_u32_sha256"] and phases["prefix"] == wave["prefix"])
            for c in wave["cohorts"]:
                i = c["first"]
                check(phases[f"{i}.suffix"] == c["suffix"])
                check([phases.get(f"{j}.feedback", 0) for j in range(i, i+4)] == c["feedback"])
        else:
            row, = (p for p in release if p["name"] == name)
            check(row["new_fills"] == full["records"] and phases == full["phase_records"]
                  and digest["ordered_miss_sha256"] == full["ordered_miss_sha256"])
        target = wave["full_order"] if grouped else natural
        check(all(digest[k] == target[k] for k in ("records", "ordered_lists_sha256")))
        margin = seek.FIXTURE - fixed_bytes(grouped) - r.SLOTS*r.SLOT
        caps = sorted({m*MIB//PAGE for m in CAPS} | {margin//PAGE})
        fixed = pages(ids, caps)
        for row in fixed:
            row["headroom_bytes"] = margin - row["cache_pages"]*PAGE
        paid = []
        for m in CAPS:
            slots, unused = budget(grouped, m*MIB)
            more, _, stamp = sequence(data, grouped, slots)
            result, = pages(more, [m*MIB//PAGE])
            paid.append(dict(**stamp, **result, headroom_bytes=unused))
        report[kind] = dict(fixed_bytes=fixed_bytes(grouped), nominal_margin_bytes=margin,
                            reference=digest, fixed_slots=fixed, paid=paid)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("morning", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    refs = pin("residency/replay.json")["panels"]
    schedules = pin("seek_lab/replay.json")["panels"]
    release = pin("morning/release.json")["summaries"]
    out = dict(scope="Expert-bank exact page LRU over pinned traces. No file reads of weights or timing.",
               console_qualified=False, available=seek.FIXTURE, slot_bytes=r.SLOT, page_bytes=PAGE,
               source_sha256=PINS, panels=[assess(args.morning, name, refs, schedules, release)
                                           for name in NAMES])
    with args.output.open("x") as f:
        print(json.dumps(out, indent=2, allow_nan=False), file=f)


if __name__ == "__main__":
    main()
