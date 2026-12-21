# SPDX-License-Identifier: GPL-3.0-only
"""Retain every routed expert. Simulate which already-read records to keep."""
from argparse import ArgumentParser
from collections import Counter, OrderedDict
from hashlib import sha256
import heapq
from itertools import permutations
import json
from pathlib import Path

import numpy as np

from engines.loyal.plan import EXPERTS, LAYERS, SLOT, TOP_K
from engines.loyal.pups.replay import batches, measure

EV = Path(__file__).resolve().parents[2] / "qualification/evidence/2026-12-21/loyal"
ROLES = ("implement", "review", "test", "design")
PREFIX, STEPS, SLOTS = 126, 48, 2618
TRACE_SHA256 = "2729886589843afdd21f115b82788a9a1ef3a5b3885934208104d93a49cae9c5"
CAP = SLOTS // LAYERS + (np.arange(LAYERS) < SLOTS % LAYERS)
DECAY = .5 ** (1 / (1.5 * SLOTS / LAYERS / TOP_K))
OFFSET = np.arange(LAYERS)[:, None, None] * EXPERTS


def read(path):
    return json.loads(path.read_bytes())


def export(folder, target):
    """Produce the compact fixture only from the verified full native permutations."""
    native = read(EV / "native/final.json")["roles"]
    controls = read(EV / "cycles/snapshot.json")
    rows = {}
    for role in ROLES:
        trace, steps, samples = batches(folder, role)
        digest = sha256(b"".join(a.tobytes() for a in trace)).hexdigest()
        if steps != STEPS or digest != native[role]["ranks_sha256"] or samples[0]["chunk"] != 64:
            raise ValueError("unexpected full trace")
        prompt = np.concatenate(trace[:-steps], axis=1)
        suffix = [prompt[:, PREFIX:]] + trace[-steps:]
        digest = sha256(b"".join(a.tobytes() for a in suffix)).hexdigest()
        if (controls["prefix_tokens"] != PREFIX or prompt.shape[1] != native[role]["prompt"]
                or digest != controls["roles"][role]["fresh"]["continuation_ranks_sha256"]):
            raise ValueError("wrong chunk order")
        prefix = prompt[:, :PREFIX, :TOP_K]
        if not np.array_equal(rows.setdefault("prefix", prefix), prefix):
            raise ValueError("different prefix")
        rows[role] = np.concatenate(suffix, axis=1)[:, :, :TOP_K]
    with target.open("x") as f:
        for name, array in rows.items():
            for i, ids in enumerate(array.transpose(1, 0, 2)):
                print(json.dumps(dict(role=name, position=i, ids=ids.tolist()), separators=(",", ":")), file=f)


def load(path):
    rows = {r: [] for r in ("prefix", *ROLES)}
    for line in path.read_text().splitlines():
        obj = json.loads(line)
        name = obj["role"]
        a = np.asarray(obj["ids"])
        if (obj["position"] != len(rows[name]) or a.shape != (LAYERS, TOP_K)
                or a.dtype.kind not in "iu" or a.min() < 0 or a.max() >= EXPERTS
                or np.any(np.diff(np.sort(a), axis=1) == 0)):
            raise ValueError("invalid top-eight trace")
        rows[name].append(a.astype("u1"))
    common = np.stack(rows["prefix"], axis=1)
    if common.shape[1] != PREFIX:
        raise ValueError("wrong common prefix")
    jobs = {}
    for role in ROLES:
        meta = read(EV / f"roles/{role}.json")
        n = len(meta["suffix_ids"])
        if (not 0 < n <= 64 or len(rows[role]) != n + STEPS or len(meta["generated_ids"]) != STEPS
                or len(meta["prefix_ids"]) != PREFIX):
            raise ValueError("wrong role lengths")
        full = np.stack(rows[role], axis=1)
        jobs[role] = [full[:, :n]] + [full[:, i:i+1] for i in range(n, n+STEPS)]
    return [common[:, :64], common[:, 64:]], jobs


def prior(jobs, held_out, *, feedback_only=False):
    """Expected steady-state score if previously observed rates were stationary."""
    if held_out not in ROLES or set(jobs) != set(ROLES):
        raise ValueError("unrecognized fold")
    training = [b for role in ROLES if role != held_out for b in jobs[role][int(feedback_only):]]
    return steady_state(training)


def steady_state(training):
    a = np.concatenate(training, axis=1) + OFFSET
    counts = np.bincount(a.ravel(), minlength=LAYERS*EXPERTS).reshape(LAYERS, EXPERTS)
    return counts / (a.shape[1] * (1 - DECAY))


def empty():
    return np.zeros((LAYERS, EXPERTS)), np.zeros((LAYERS, EXPERTS), dtype=bool)


def adaptive(trace, start, bias=0., *, seed=False):
    """Mirror continuous layer scores. Never load a record until it is demanded."""
    scores, resident = [x.copy() for x in start]
    if seed:
        scores += bias
        bias = 0.
    costs = []
    for batch in trace:
        n = batch.shape[1]
        ids = batch + OFFSET
        ages = np.tile(np.repeat(DECAY ** np.arange(n-1, -1, -1), TOP_K), LAYERS)
        added = np.bincount(ids.ravel(), weights=ages, minlength=LAYERS*EXPERTS).reshape(scores.shape)
        uses = added > 0
        costs.append(int((uses & ~resident).sum()))
        scores *= DECAY ** n
        scores += added
        resident |= uses
        # The layer score includes evicted IDs, but only resident or currently
        # requested records are eligible. Earlier IDs win ties as in experts.h.
        rank = np.argsort(np.where(resident, -(scores+bias), np.inf), axis=1, kind="stable")
        drop = np.arange(EXPERTS)[None, :] >= CAP[:, None]
        layer, place = np.nonzero(drop)
        resident[layer, rank[layer, place]] = False
    return (scores, resident), costs


def requests(trace):
    # Within one layer and chunk experts run as groups. Even a repeated use
    # requires only one file record. Keep distinct layer identities.
    return [np.unique(layer).astype(int).tolist()
            for batch in trace for layer in (batch + OFFSET)]


def finish_lru(trace, start, bias=0.):
    """Score the held-out prompt once, then let its own feedback drive global LRU."""
    (scores, resident), _ = adaptive(trace[:1], start, bias, seed=True)
    order = np.flatnonzero(resident)
    queue = OrderedDict.fromkeys(order[np.argsort(scores.ravel()[order], kind="stable")])
    misses = 0
    for event in requests(trace[1:]):
        load = []
        for key in event:
            if key in queue:
                queue.move_to_end(key)
            else:
                load.append(key)
        misses += len(load)
        for key in load:
            if len(queue) == SLOTS:
                queue.popitem(last=False)
            queue[key] = None
    return misses


def oracle(events, slots):
    """Offline furthest-next-use with bypass. Retain the nearest future requests."""
    future = {}
    upcoming = []
    for i in reversed(range(len(events))):
        upcoming.append([future.get(k) for k in events[i]])
        future.update(dict.fromkeys(events[i], i))
    resident = {}
    heap = []
    costs = []
    for i, (keys, times) in enumerate(zip(events, reversed(upcoming), strict=True)):
        costs.append(sum(k not in resident for k in keys))
        for k, t in zip(keys, times, strict=True):
            resident.pop(k, None)
            if t is not None:
                resident[k] = t
                heapq.heappush(heap, (-t, k))
        while len(resident) > slots:
            neg, k = heapq.heappop(heap)
            if resident.get(k) == -neg:
                del resident[k]
    return costs


def counts(events):
    return Counter(k for event in events for k in event)


def fixed(demand, training, slots):
    """Best-frequency static list, all other requests run from scratch."""
    chosen = sorted(training, key=lambda k: (-training[k], k))[:slots]
    charged = sum(demand.values()) - sum(demand.get(k, 0) for k in chosen)
    used = sum(demand.get(k, 0) > 0 for k in chosen)
    return dict(preload=len(chosen), used=used, already_resident_misses=charged,
                paid_preload=charged+len(chosen), on_demand=charged+used)


def cold(jobs, role):
    trace = jobs[role]
    events = requests(trace)
    demand = counts(events)
    train = counts([e for k in ROLES if k != role for e in requests(jobs[k])])
    policies = {}
    for name in ("lru", "frequency", "admit"):
        s = measure(trace, STEPS, SLOTS, name)
        policies[name] = s["decode_misses"]
    current = adaptive(trace, empty())[1]
    if sum(current[1:]) != policies["frequency"] or current[0] != sum(map(len, events[:LAYERS])):
        raise ValueError("native replay disagreement")
    if finish_lru(trace, empty()) != policies["admit"]:
        raise ValueError("admission handoff disagreement")
    policies["seed_admit"] = finish_lru(trace, empty(), prior(jobs, role))
    feedback = prior(jobs, role, feedback_only=True)
    policies["feedback_seed_admit"] = finish_lru(trace, empty(), feedback)
    policies["shifted_seed_admit"] = finish_lru(trace, empty(), np.roll(feedback, EXPERTS//2, axis=1))
    for name, bias, seed in (
        ("seed", prior(jobs, role), True),
        ("bias", prior(jobs, role), False),
        ("feedback_bias", prior(jobs, role, feedback_only=True), False),
        ("shifted", np.roll(prior(jobs, role), EXPERTS//2, axis=1), False),
    ):
        costs = adaptive(trace, empty(), bias, seed=seed)[1]
        if costs[0] != current[0]:
            raise ValueError("unpaid preload")
        policies[name] = sum(costs[1:])
    lower = sum(oracle(events, SLOTS))
    if lower < len(demand) or lower > current[0] + min(policies.values()):
        raise ValueError("impossible bound")
    return dict(held_out=role, trained_on=[k for k in ROLES if k != role],
                suffix_tokens=trace[0].shape[1], grouped_requests=sum(demand.values()),
                distinct=len(demand), unseen_in_training=len(demand.keys()-train.keys()),
                cold_suffix=current[0], feedback=policies,
                oracle_including_suffix=lower, static=fixed(demand, train, SLOTS),
                oracle_static=fixed(demand, demand, SLOTS))


def serial(common, jobs):
    # Process each distinct prefix of each permutation once. First three
    # jobs are identical in all arms. Apply the prior only on the fourth.
    state, first = adaptive(common, empty())
    out = []
    def walk(prefix, current, paid):
        for role in ROLES:
            if role in prefix:
                continue
            after, costs = adaptive(jobs[role], current)
            order = prefix + (role,)
            if len(order) < len(ROLES):
                walk(order, after, paid + sum(costs))
                continue
            bias = prior(jobs, role)
            feedback = prior(jobs, role, feedback_only=True)
            alternatives = dict(seed=sum(adaptive(jobs[role], current, bias, seed=True)[1][1:]),
                                admit=finish_lru(jobs[role], current),
                                seed_admit=finish_lru(jobs[role], current, bias),
                                double_admit=finish_lru(jobs[role], current, current[0]),
                                last_seed_admit=finish_lru(jobs[role], current, steady_state(jobs[prefix[-1]][1:])),
                                shifted_seed_admit=finish_lru(jobs[role], current, np.roll(feedback, EXPERTS//2, axis=1)),
                                feedback_seed_admit=finish_lru(jobs[role], current, feedback))
            for name, bias in (("bias", prior(jobs, role)),
                               ("feedback_bias", prior(jobs, role, feedback_only=True)),
                               ("shifted", np.roll(prior(jobs, role), EXPERTS//2, axis=1))):
                choices = adaptive(jobs[role], current, bias)[1]
                if choices[0] != costs[0]:
                    raise ValueError("different starting residents")
                alternatives[name] = sum(choices[1:])
            out.append(dict(order=list(order), paid_before_last=paid, suffix=costs[0],
                            feedback=dict(frequency=sum(costs[1:]), **alternatives)))
    walk((), state, sum(first))
    return dict(common_cost=sum(first), orders=out)


def study(path):
    if sha256(path.read_bytes()).hexdigest() != TRACE_SHA256:
        raise ValueError("different native route fixture")
    common, jobs = load(path)
    trace = common + [b for role in ROLES for b in jobs[role]]
    # Admission → global LRU switches on the first feedback and stays there
    # even on later multi-token suffixes in the original branch binary.
    check = measure(trace, len(trace)-len(common)-1, SLOTS, "admit")
    control = read(EV / "memory/branches.json")["roles"]
    original = check["decode_misses"] + check["prompt_misses"]
    if control["slots"] != SLOTS or original * SLOT != control["expert_bytes"]:
        raise ValueError("wrong native branch counts")
    warm = serial(common, jobs)
    if [tuple(r["order"]) for r in warm["orders"]] != list(permutations(ROLES)):
        raise ValueError("orders missing")
    return dict(scope="Trace replay. Same C task and checkpoint, held-out role, fixed 48 feedback "
                      "positions. No shared prefix included in training. Each miss costs one logical "
                      "file record. No speed, quality or hardware inference.",
                console_qualified=False, file_bytes=SLOT, slots=SLOTS, feedback_positions=STEPS,
                prefix_excluded=PREFIX, sha256=sha256(path.read_bytes()).hexdigest(),
                standard_serial_misses=original, cold=[cold(jobs, role) for role in ROLES],
                serial=warm)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("--native", type=Path)
    a = p.parse_args()
    path = a.folder / "routes.jsonl"
    if a.native:
        export(a.native, path)
    result = study(path)
    with (a.folder / "study.json").open("x") as f:
        json.dump(result, f, indent=2)
        f.write("\n")
