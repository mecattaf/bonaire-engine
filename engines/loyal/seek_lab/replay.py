# SPDX-License-Identifier: GPL-3.0-only
"""File-order replay after expert selection. No model, device or filesystem I/O simulation."""
import argparse
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import struct

from engines.loyal.residency import replay as r

MIB = 1 << 20
FIXTURE = 5905580032
EVIDENCE = Path(__file__).resolve().parents[3] / "qualification/evidence/2026-12-21/loyal"
STASH = (16, 64, 256)


def check(ok):
    if not ok:
        raise ValueError("inconsistent expert scheduling replay")


def runs(ids):
    """Split at each non-forward or non-adjacent record."""
    start = 0
    for i, key in enumerate(ids):
        if i+1 == len(ids) or ids[i+1] != key+1:
            yield ids[start:i+1]
            start = i+1


def travel(ids, cursor):
    total = 0
    for run in runs(ids):
        if cursor is not None:
            total += abs(run[0]-cursor)
        cursor = run[-1]+1
    return total


def near(ids, cursor):
    """Choose ascending or descending run order from the last end. Never reverse a run."""
    if cursor is None:
        return ids
    back = [key for run in reversed(list(runs(ids))) for key in run]
    return back if travel(back, cursor) < travel(ids, cursor) else ids


class Order:
    """Each call is an exact list currently available in one layer."""
    def __init__(self):
        self.cursor = None
        self.records = self.breaks = self.backward = self.distance = 0
        self.jobs = self.calls4 = self.calls4_recut = self.lists = 0
        self.peak = 0
        self.digest = sha256()

    def add(self, ids):
        if not ids:
            return
        check(len(ids) == len(set(ids)) and min(ids) >= 0 and max(ids) < r.LAYERS*r.EXPERTS
              and min(ids)//r.EXPERTS == max(ids)//r.EXPERTS)
        self.digest.update(struct.pack("<H", len(ids)) + struct.pack(f"<{len(ids)}H", *ids))
        self.peak = max(self.peak, len(ids))
        self.lists += 1
        self.jobs += (len(ids)+7)//8
        self.records += len(ids)
        for i in range(0, len(ids), 8):
            self.calls4 += sum((len(run)+3)//4 for run in runs(ids[i:i+8]))
        for run in runs(ids):
            self.calls4_recut += (len(run)+3)//4
            if self.cursor is not None:
                self.breaks += run[0] != self.cursor
                self.backward += run[0] < self.cursor
                self.distance += abs(run[0]-self.cursor)
            self.cursor = run[-1]+1

    def summary(self, emitted):
        extents = self.breaks + int(self.records > 0)
        size = self.records * r.SLOT
        return dict(records=self.records, payload_bytes=size, lists=self.lists,
                    max_list=self.peak, jobs8=self.jobs, calls4_in8=self.calls4,
                    calls4_recut=self.calls4_recut, backward=self.backward,
                    gap_bytes=self.distance*r.SLOT, breaks=self.breaks,
                    breaks_per_emitted=round(self.breaks/emitted, 4) if emitted else None,
                    extent_mean_bytes=round(size/extents) if extents else None,
                    ordered_lists_sha256=self.digest.hexdigest())


def global_ids(layer, local):
    return [layer * r.EXPERTS + x for x in local]


def prefix(cache, events):
    natural, closer, gather = Order(), Order(), Order()
    active = []
    for e in events:
        missing, _ = cache.request(e, "prefix")
        ids = global_ids(e.layer, missing)
        natural.add(ids)
        closer.add(near(ids, closer.cursor))
        active.extend(ids)
        if not e.hold:
            # Holding all retrieved records until the last prefix chunk
            # guarantees uniqueness across the whole layer.
            gather.add(sorted(active))
            active.clear()
    check(not active and natural.records == closer.records == gather.records)
    return dict(natural=natural, closer=closer, gather=gather)


@dataclass(frozen=True)
class Block:
    phase: str
    events: tuple
    # Proposal membership depends on width only. Rejection is not known
    # when deciding whether to save any discarded records.
    kind: str


def queues(data, raw_jobs):
    jobs = []
    for i, job in enumerate(raw_jobs):
        suffix = data[f"{i}.suffix"]
        check(len(suffix) == r.LAYERS)
        blocks = [Block("suffix", tuple(suffix), "suffix")]
        tail = data[f"{i}.feedback"]
        pos = 0
        for width, _, replay in job["blocks"]:
            for n, kind in ((width, "proposal" if width > 1 else "single"), (replay, "replay")):
                if n:
                    events = tuple(tail[pos:pos+r.LAYERS])
                    check(len(events) == r.LAYERS and all(len(e.rows) == n for e in events))
                    blocks.append(Block("feedback", events, kind))
                    pos += r.LAYERS
        check(pos == len(tail))
        jobs.append(blocks)
    return jobs


def rounds(jobs, width, suffix_only):
    """Fixed successive cohorts. A finished request drops out, with no length sorting."""
    check(width in (1, 2, 4))
    for i in range(0, len(jobs), width):
        active = jobs[i:i+width]
        if suffix_only:
            yield [job[0] for job in active]
            for job in active:
                for block in job[1:]:
                    yield [block]
            continue
        while active:
            yield [job[0] for job in active]
            active = [job[1:] for job in active if len(job)>1]


def group_layer(cache, requests, phase):
    """Existing Group policy. Only the final trim, in <=64-position updates."""
    layer = requests[0].layer
    check(phase in ("prefix", "suffix") and all(e.layer == layer for e in requests))
    rows = [row for e in requests for row in e.rows]
    check(1 <= len(rows) <= 8*r.CHUNK)
    if phase == "suffix":
        cache.released = True
    else:
        check(not cache.released)
    limit = r.SLOTS if phase == "suffix" else r.SLOTS-r.EXPERTS
    before = cache.resident[layer]
    scores = cache.scores[layer]
    decay = .5**(1/r.HALF)
    keys = set()
    for start in range(0, len(rows), r.CHUNK):
        part = rows[start:start+r.CHUNK]
        factor = decay**len(part)
        scores = [s*factor for s in scores]
        for i, row in enumerate(part):
            weight = decay**(len(part)-i-1)
            for key in row:
                scores[key] += weight
                keys.add(key)
    keep = set(sorted(keys | before, key=lambda x: (-scores[x], x))[:r.quota(limit, layer)])
    cache.scores[layer] = scores
    cache.occupied += len(keep) - len(before)
    cache.peak = max(cache.peak, cache.occupied)
    check(cache.occupied <= r.SLOTS)
    cache.resident[layer] = keep
    return global_ids(layer, sorted(keys - before))


def four_jobs(data, jobs, emitted, one_trim):
    """Detailed predictions for the proposed six-chunk prefix, four known suffixes."""
    cache = r.Cache(r.FULL)
    cursor = Order()
    total = sha256()

    def account(ids):
        cursor.add(ids)
        total.update(struct.pack(f"<{len(ids)}I", *ids))

    for i in range(0, len(data["prefix"]), 6):
        account(group_layer(cache, data["prefix"][i:i+6], "prefix"))
    prefix_size = cursor.records
    control = r.Cache(r.FULL)
    gathered = prefix(control, data["prefix"])["gather"]
    check(control.resident == cache.resident and control.scores == cache.scores
          and gathered.digest.digest() == cursor.digest.digest())
    cohorts = []
    for start in range(0, len(jobs), 4):
        cohort = jobs[start:start+4]
        check(len(cohort) == 4)
        before = cursor.records
        layers = []
        for l in range(r.LAYERS):
            group = [job[0].events[l] for job in cohort]
            ids = (group_layer(cache, group, "suffix") if one_trim
                   else plan_layer(cache, group, "suffix")[1])
            account(ids)
            layers.append(len(ids))
        suffix = cursor.records - before
        decode = []
        for job in cohort:
            before = cursor.records
            for block in job[1:]:
                for e in block.events:
                    ids, _ = cache.request(e, "feedback")
                    account(global_ids(e.layer, ids))
            decode.append(cursor.records-before)
        cohorts.append(dict(first=start, suffix=suffix, layers=layers, feedback=decode))
    return dict(trim="one" if one_trim else "each", prefix=prefix_size, cohorts=cohorts,
                full_order=cursor.summary(emitted), u32_misses_sha256=total.hexdigest())


def plan_layer(cache, requests, phase):
    """Apply the same logical policy in order, then distinguish physical reuse.

    At the barrier, evaluate all uses of resident data before retirement.
    Every other selected record must be read exactly once, including weak
    arrivals used only from scratch. Release new cache addresses only after
    verification. Reproduce the final logical membership, not intermediate
    addresses. Layer-local independent scores commute between layers.
    """
    check(bool(requests))
    layer = requests[0].layer
    before = cache.resident[layer].copy()
    needed = set()
    virtual = []
    for e in requests:
        check(layer == e.layer and not e.hold)
        ids, _ = cache.request(e, phase)
        virtual.append(global_ids(layer, ids))
        needed.update(e.keys)
    fetched = needed - before
    after = cache.resident[layer]
    virtual_ids = {key % r.EXPERTS for ids in virtual for key in ids}
    check(after <= before | fetched and fetched == virtual_ids - before)
    dropped = needed - after
    return virtual, global_ids(layer, sorted(fetched)), global_ids(layer, sorted(dropped))


class Carry:
    """One bounded private side buffer reserved only for possible immediate rewinds."""
    def __init__(self, limit):
        self.limit = limit
        self.saved = set()
        self.copies = 0
        self.hits = 0
        self.order = Order()

    def apply(self, block, virtual, discarded):
        for ids in virtual:
            physical = [k for k in ids if block.kind != "replay" or k not in self.saved]
            self.order.add(physical)
            self.hits += len(ids)-len(physical)
        self.saved = set(discarded[:self.limit]) if block.kind == "proposal" else set()
        self.copies += len(self.saved)

    def report(self, emitted):
        return dict(slots=self.limit, payload_reserve=self.limit*r.SLOT, extra_copies=self.copies,
                    saved_reads=self.hits, after_prefix=self.order.summary(emitted))


def charge(width, tags, suffix_only):
    """Assume 374-token prefix and <=64 suffix, <=63 feedback inputs."""
    prefix = (3440+16+68+84)*MIB + r.SLOTS*r.SLOT
    # Covers 64 or 127 extra KV positions and newly completed four-token
    # index keys, including a group straddling the branch point.
    active = 64 if suffix_only else 127
    extra_kv = 10*active*1024*2
    new_groups = ((r.PREFIX % 4) + active)//4
    extra_keys = 10*new_groups*128*4
    compact = 2 if suffix_only else 3
    check(extra_kv + extra_keys <= compact*MIB)
    full_kv = 10*16384*1024*2
    full_keys = 10*(16384//4)*128*4
    # Index tails, cursors and recurrent/Conv payloads use the 68 MiB
    # allowance per extra job. Add the verifier's proposal margin for tags.
    branch = (68 + 84*int(tags and not suffix_only))*MIB
    collect = (12*width+8)*MIB if width > 1 else 0
    whole = prefix + collect + (width-1)*(branch + full_kv + full_keys)
    suffix = prefix + collect + (width-1)*(branch + compact*MIB)
    return dict(available_fixture=FIXTURE, verifier_reserve=prefix, extra_kv=extra_kv,
                extra_keys=extra_keys, full_kv=full_kv, full_keys=full_keys,
                branch_per_extra=branch, gather_allowance=collect,
                full_margin=FIXTURE-whole, compact_margin=FIXTURE-suffix,
                separate_prefix_gather=(12*6+8)*MIB)


def simulate(data, jobs, width, tags, emitted, suffix_only=False):
    cache = r.Cache(r.FULL)
    p = prefix(cache, data["prefix"])
    prefix_stats = {name: o.summary(0) for name, o in p.items()}
    serial, layer_order, combined = Order(), Order(), Order()
    suffix, feedback = Order(), Order()
    barriers = appends = joint = duplicate = rescued = 0
    buffers = [Carry(cap) for cap in STASH] if tags and width == 1 else []
    peak_dropped = 0
    for batch in rounds(jobs, width, suffix_only):
        barriers += 1
        appends += len(batch)
        joint += int(len(batch) > 1)
        phase = batch[0].phase
        check(all(b.phase == phase for b in batch))
        lists = [[] for _ in batch]
        dropped = []
        for l in range(r.LAYERS):
            events = [b.events[l] for b in batch]
            check(events[0].layer == l)
            virtual, reads, omitted = plan_layer(cache, events, phase)
            for i, ids in enumerate(virtual):
                lists[i].append(ids)
                layer_order.add(ids)
            unique = set(k for ids in virtual for k in ids)
            duplicate += sum(map(len, virtual)) - len(unique)
            rescued += len(unique) - len(reads)
            combined.add(reads)
            if width == 1:
                for order in p.values():
                    order.add(reads)
            (suffix if phase == "suffix" else feedback).add(reads)
            dropped.extend(omitted)
        for member in lists:
            for ids in member:
                serial.add(ids)
        if buffers:
            if batch[0].kind == "proposal":
                peak_dropped = max(peak_dropped, len(dropped))
            for side in buffers:
                side.apply(batch[0], lists[0], dropped)
    check(layer_order.records == serial.records == combined.records + duplicate + rescued)
    check(suffix.records + feedback.records == combined.records)
    if width == 1:
        check(serial.digest.digest() == combined.digest.digest())
    report = dict(width=width, suffix_only=suffix_only, appends=appends, rounds=barriers, joint_rounds=joint,
                  synchronizing_layers=joint*r.LAYERS, peak_slots=cache.peak,
                  append_interleave=serial.summary(emitted), layer_interleave=layer_order.summary(emitted),
                  repeated_misses=duplicate, resident_reused=rescued, union=combined.summary(emitted),
                  union_suffix=suffix.summary(emitted), union_feedback=feedback.summary(emitted),
                  memory=charge(width, tags, suffix_only))
    if width == 1:
        report["prefix"] = prefix_stats
        report["full_order"] = {name: o.summary(emitted) for name, o in p.items()}
    if buffers:
        report["proposal_max_discarded"] = peak_dropped
        report["rewind_buffers"] = [s.report(emitted) for s in buffers]
    return report


def assess(root, ref):
    name = ref["name"]
    data, _, binding = r.load(root, name)
    check(binding["raw_ranks_sha256"] == ref["raw_ranks_sha256"])
    path = root / ((name if name == "off-1" else "checked-"+name) + ".jsonl")
    trial = path.read_bytes()
    check(sha256(trial).hexdigest() == ref["trial_sha256"])
    _, *raw_jobs = map(json.loads, trial.splitlines())
    jobs = queues(data, raw_jobs)
    emitted = sum(job["output"] for job in raw_jobs)
    check(emitted == len(jobs) + binding["accepted_feedback"])
    tags = name.endswith("-1")
    arms = [simulate(data, jobs, w, tags, emitted) for w in (1, 2, 4)]
    arms.extend(simulate(data, jobs, w, tags, emitted, True) for w in (2, 4))
    full = ref["results"]["full"]
    check(arms[0]["prefix"]["natural"]["records"] == full["prefix"])
    for part in ("suffix", "feedback"):
        check(arms[0]["union_"+part]["records"] == full[part])
    direct = four_jobs(data, jobs, emitted, True)
    each = four_jobs(data, jobs, emitted, False)
    check(direct["cohorts"] == each["cohorts"] and
          direct["u32_misses_sha256"] == each["u32_misses_sha256"] and
          direct["full_order"] == each["full_order"])
    check(direct["prefix"] == full["prefix"] and
          direct["full_order"]["records"] == full["prefix"] + arms[-1]["union"]["records"])
    print(name, emitted, [(a["width"], a["append_interleave"]["records"], a["union"]["records"],
                             a["union"]["calls4_in8"], a["union"]["breaks_per_emitted"],
                             a["union"]["gap_bytes"]) for a in arms], flush=True)
    return dict(name=name, emitted=emitted, jobs=len(jobs), tags=tags,
                source_sha256=ref["verification_sha256"], schedules=arms,
                four_suffixes=direct, virtual_trim_u32_sha256=each["u32_misses_sha256"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    source = (EVIDENCE / "residency/replay.json").read_bytes()
    refs = json.loads(source)["panels"]
    check([ref["name"] for ref in refs] == list(r.RECEIPTS))
    report = dict(scope="Trace replay. Post-prefix expert file order. No physical I/O or timing.",
                  console_qualified=False, residency_sha256=sha256(source).hexdigest(),
                  panels=[assess(args.folder, ref) for ref in refs])
    with args.out.open("x") as out:
        print(json.dumps(report, indent=2, allow_nan=False), file=out)


if __name__ == "__main__":
    main()
