"""Replay lab PUPS_RANKS streams. Use only scores available by that layer."""

import argparse
import heapq
import json
from collections import OrderedDict
from pathlib import Path

import numpy as np

from engines.loyal.plan import EXPERTS, LAYERS, SLOT, TOP_K


def batches(folder, role):
    samples = [json.loads(row) for row in (folder / f"{role}.results").read_text().splitlines()]
    if len(samples) < 3:
        raise ValueError("need prefill and at least one decode position")
    chunk = samples[0]["chunk"]
    prompt = samples[1]["positions"]
    steps = len(samples) - 2
    if not (
        0 < prompt <= 16384 - steps
        and all(s["positions"] == prompt + i for i, s in enumerate(samples[1:]))
    ):
        raise ValueError("nonconsecutive positions")
    raw = np.fromfile(folder / f"{role}.ranks", dtype=np.uint8).reshape(-1, EXPERTS)
    if (
        len(raw) != (prompt + steps) * LAYERS
        or not 1 <= chunk <= 64
        or not (np.sort(raw) == np.arange(EXPERTS)).all()
    ):
        raise ValueError("incomplete rank trace")
    out = []
    offset = 0
    for i in [min(chunk, prompt - i) for i in range(0, prompt, chunk)] + [1] * steps:
        n = LAYERS * i
        out.append(raw[offset : offset + n].reshape(LAYERS, i, EXPERTS))
        offset += n
    return out, steps, samples


def measure(requests, steps, limit, policy):
    if not (0 < steps < len(requests) and 256 <= limit <= EXPERTS * LAYERS):
        raise ValueError("invalid replay geometry")
    recent = OrderedDict()
    hot = OrderedDict()
    counts = np.zeros(LAYERS * EXPERTS)
    owned = np.zeros((LAYERS, EXPERTS), dtype=bool)
    stats = []
    cap = np.array([limit // LAYERS + int(l < limit % LAYERS) for l in range(LAYERS)])
    half = min(32.0, max(4.0, 1.5 * limit / LAYERS / TOP_K))
    rank_weight = np.exp(-np.arange(EXPERTS) / TOP_K)
    resident_global = set()
    order = np.zeros(LAYERS * EXPERTS, dtype=int)
    clock = 0
    heap = []
    for batch in requests:
        if policy == "admit" and len(stats) == len(requests) - steps:
            keys = np.flatnonzero(owned)
            recent = OrderedDict.fromkeys(keys[np.argsort(counts[keys], kind="stable")])
        misses = 0
        for layer, ranks in enumerate(batch):
            n = len(ranks)
            uses = np.bincount(ranks[:, :TOP_K].ravel(), minlength=EXPERTS)
            ids = np.flatnonzero(uses)
            if policy.startswith("global"):
                # All layers in this chunk have the same age. Scores count
                # only already-routed tokens, including nonresident keys.
                if layer == 0 and policy == "global-decay":
                    counts *= 0.5 ** (n / 64)
                    heap = [(counts[k], order[k], k) for k in resident_global]
                    heapq.heapify(heap)
                for e in ids:
                    k = int(e) + EXPERTS * layer
                    misses += k not in resident_global
                    clock += 1
                    order[k] = clock
                    counts[k] += uses[e]
                    if k not in resident_global and len(resident_global) == limit:
                        while order[heap[0][2]] != heap[0][1] or heap[0][2] not in resident_global:
                            heapq.heappop(heap)
                        if counts[k] < heap[0][0]:
                            continue
                        resident_global.remove(heapq.heappop(heap)[2])
                    resident_global.add(k)
                    heapq.heappush(heap, (counts[k], clock, k))
                continue
            if policy in ("lru", "segmented", "scan") or (
                policy == "admit" and len(stats) >= len(requests) - steps
            ):
                new = []
                scan = policy == "scan" and n >= 32
                for e in ids:
                    key = int(e) + EXPERTS * layer
                    if key in hot:
                        hot.move_to_end(key)
                    elif key in recent:
                        if policy == "segmented":
                            del recent[key]
                            hot[key] = None
                            if len(hot) > limit * 3 // 4:
                                recent[hot.popitem(last=False)[0]] = None
                        elif not scan:
                            recent.move_to_end(key)
                    else:
                        new.append((key, uses[e]))
                misses += len(new)
                for key, times in new:
                    if len(recent) + len(hot) == limit:
                        recent.popitem(last=False)
                    if policy == "segmented" and times > 1:
                        hot[key] = None
                        if len(hot) > limit * 3 // 4:
                            recent[hot.popitem(last=False)[0]] = None
                    else:
                        recent[key] = None
                        if scan:
                            recent.move_to_end(key, last=False)
                continue
            resident = owned[layer]
            misses += int((~resident[ids]).sum())
            scores = counts.reshape(LAYERS, EXPERTS)[layer]
            # Take the prefill admission set into an equal-share layer LRU.
            if policy == "hybrid" and n == 1:
                if not stats or len(stats) == len(requests) - steps:
                    scores[:] = np.argsort(np.argsort(scores, kind="stable"), kind="stable") - 256
                scores[ids] = len(stats) * 256 + np.arange(len(ids))
                resident[ids] = True
                candidates = np.flatnonzero(resident)
                order = np.argsort(-scores[candidates], kind="stable")
                resident[candidates[order[cap[layer] :]]] = False
                continue
            decay = 0.5 ** (1 / half)
            scores *= decay**n
            ages = decay ** np.arange(n - 1, -1, -1)
            if policy == "rank":
                scores += np.bincount(
                    ranks.ravel(), weights=(ages[:, None] * rank_weight).ravel(), minlength=EXPERTS
                )
            elif policy in ("frequency", "hybrid", "admit"):
                scores += np.bincount(
                    ranks[:, :8].ravel(), weights=ages.repeat(TOP_K), minlength=EXPERTS
                )
            else:
                raise ValueError("unknown policy")
            resident[ids] = True
            candidates = np.flatnonzero(resident)
            if len(candidates) > cap[layer]:
                order = np.argsort(-scores[candidates], kind="stable")
                resident[candidates[order[cap[layer] :]]] = False
        stats.append(misses)
    return {
        "prompt_misses": sum(stats[:-steps]),
        "decode_misses": sum(stats[-steps:]),
        "mean_decode_MB": SLOT * sum(stats[-steps:]) / steps / 1e6,
    }


def study(folder, slots):
    result = {}
    for name in ("implement", "review", "test", "design"):
        trace, steps, samples = batches(folder, name)
        item = {
            p: measure(trace, steps, slots, p)
            for p in (
                "lru",
                "scan",
                "segmented",
                "frequency",
                "rank",
                "global",
                "global-decay",
                "hybrid",
                "admit",
            )
        }
        if slots == samples[0]["slots"]:
            control = samples[0].get("policy", int(samples[0].get("protected", False)))
            check = item[("lru", "segmented", "admit")[control]]
            if (
                check["prompt_misses"] * SLOT != samples[1]["expert_bytes_total"]
                or check["decode_misses"] * SLOT
                != samples[-1]["expert_bytes_total"] - samples[1]["expert_bytes_total"]
            ):
                raise ValueError("replay differs from native cache")
        result[name] = {"prompt": samples[1]["positions"], "decode": steps, "policies": item}
    return {
        "slots": slots,
        "roles": result,
        "console_qualified": False,
        "scope": "Host-only trace replay. Frequency and rank divide the slot budget evenly by layer. "
        "Does not estimate elapsed time or two-tier transfers.",
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("slots", type=int)
    args = p.parse_args()
    print(json.dumps(study(args.folder, args.slots), indent=2))
