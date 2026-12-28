# SPDX-License-Identifier: GPL-3.0-only
"""Internal HDD sensitivity study, not a production route selector.

Reserve an equal number of persistent records per layer. During prefill
use the original top eight. During feedback enforce a maximum number of
new experts, choosing resident substitutes by the model's own logits.
All weight bytes, FP16 KV and FP32 updates are unchanged. Any rerouting
changes the model. Report both the read count and output distribution.
"""

import argparse
from collections import Counter
import json
from pathlib import Path

import numpy as np

from engines.qwen4 import pack
from engines.qwen4.graph import Graph, MODULES
from engines.qwen4.probe import logp
from engines.qwen4.residency import Exclusive
from references.loyal_gpu.device import Device

SMALL = 1769472
WIDE = 2039808


class PerLayer(Exclusive):
    """20 layers per stride, each with 10 GPU and 28 host records."""

    def __init__(self, d, stride, count, label):
        super().__init__(d, stride, count, label, host=560, half_life=8)
        if count != 208 or label != "main":
            raise ValueError("wrong placement geometry")
        self.groups = {}

    def assign(self, layer, ids):
        if layer not in self.groups:
            i = len(self.groups)
            if i >= 20:
                raise ValueError("unexpected layer split")
            allowed = list(range(10 * i, 10 * i + 10)) + list(
                range(200 + 28 * i, 200 + 28 * i + 28)
            )
            self.groups[layer] = (allowed, np.zeros(256), set())
        allowed, scores, active = self.groups[layer]
        self.step += 1
        scores *= 2.0 ** (-1 / 8)
        scores[ids] += 1
        keys = [(layer, int(e)) for e in ids]
        if len(set(keys)) != 8:
            raise ValueError("invalid route")
        for key in keys:
            if key in self.table:
                self.used[self.table[key]] = self.step
        result = []
        for key in keys:
            miss = key not in self.table
            if miss:

                def priority(i):
                    owner = self.owner[i]
                    return (-1, -1) if owner is None else (scores[owner[1]], self.used[i])

                slot = min((i for i in allowed if self.used[i] != self.step), key=priority)
                old = self.owner[slot]
                if old is not None:
                    active.remove(old[1])
                    del self.table[old]
                self.owner[slot] = key
                self.table[key] = slot
                active.add(key[1])
                self.used[slot] = self.step
            result.append((self.table[key], miss))
        return result


class Bounded(Graph):
    def begin(self, prompt, ceiling):
        self.prompt = prompt
        self.ceiling = ceiling
        self.changed = 0
        self.mass = 0
        self.max_misses = 0

    def select(self, layer, ids, prob):
        if self.pos < self.prompt or self.ceiling == 8:
            return ids, prob
        cache = self.pool[self.layout.stride[layer]]
        active = cache.groups[layer][2]
        cold = [i for i, e in enumerate(ids) if int(e) not in active]
        self.max_misses = max(self.max_misses, min(len(cold), self.ceiling))
        if len(cold) <= self.ceiling:
            return ids, prob
        self.changed += 1
        d = self.d
        self.mass += float(d.read((self.label, "prob"))[cold[self.ceiling :]].sum())
        scores = d.read((self.label, "logits"))
        subset = sorted(active) + [int(ids[i]) for i in cold[: self.ceiling]]
        mask = np.full(256, -1e30, np.float32)
        mask[subset] = scores[subset]
        x = d.write("masked", mask)
        d.launch("loyal_router", 1, x, self.buf("ids", 8), prob, self.buf("valid", 1))
        actual = d.read((self.label, "ids"), "<u4")
        if (
            d.read((self.label, "valid"), "<u4")[0] != 1
            or sum(int(e) not in active for e in actual) > self.ceiling
        ):
            raise ValueError("bad restricted selection")
        return actual, prob


def trial(args, file, layout, cap, tokens, prompt, ref):
    d = Device(args.modules, None)
    try:
        for module in MODULES:
            d.load(*module)
        g = Bounded(d, file, layout, 208, pool=PerLayer)
        g.begin(prompt, cap)
        rows = []
        baseline = []

        def counters():
            return sum((p.counters for p in g.pool.values()), Counter())

        for i, t in enumerate(tokens):
            if i == prompt:
                start = counters()
                resident = [len(z[2]) for p in g.pool.values() for z in p.groups.values()]
            _, scores, _ = g.append(t, head=i >= prompt - 1)
            if scores is None:
                continue
            if cap == 8:
                baseline.append(scores)
            b = scores if cap == 8 else ref[len(rows)]
            base = logp(b)
            current = logp(scores)
            rows.append(
                dict(
                    pos=i,
                    top=int(scores.argmax()),
                    base=int(b.argmax()),
                    kl=float(np.dot(np.exp(base), base - current)),
                    regret=float(base.max() - base[scores.argmax()]),
                )
            )
        delta = counters() - start
        n = len(tokens) - prompt
        if not n or delta["misses"] > 40 * n * cap:
            raise ValueError("read budget exceeded")
        result = dict(
            ceiling=cap,
            console_qualified=False,
            same_context=True,
            matches=sum(r["top"] == r["base"] for r in rows),
            scored=len(rows),
            avg_kl=float(np.mean([r["kl"] for r in rows])),
            avg_regret=float(np.mean([r["regret"] for r in rows])),
            prefill_counts=dict(start),
            prompt=prompt,
            min_resident=min(resident),
            max_resident=max(resident),
            feedback=n,
            feedback_counts=dict(delta),
            changed=g.changed,
            mean_dropped_mass=g.mass / (n * 40),
            host_bytes=560 * (SMALL + WIDE),
            gpu_bytes=sum(z[1] for z in d.buffers.values()),
            rows=rows,
        )
        return baseline, result
    finally:
        d.close()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("package", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("names", nargs="+")
    ap.add_argument("--steps", type=int, default=64)
    ap.add_argument("--modules", type=Path, default=Path("lab"))
    args = ap.parse_args()
    args.out.mkdir()
    with args.package.open("rb") as f:
        layout = pack.admit(f, "main")
        for name in args.names:
            prompt = json.loads(Path(name + ".json").read_text())["prompt"]
            tokens = np.loadtxt(Path(name) / "tokens.txt", dtype=int).tolist()[
                : prompt + args.steps - 1
            ]
            if not 1 <= prompt < len(tokens):
                raise ValueError("bad length")
            ref = None
            for cap in (8, 0, 1, 2, 4):
                base, r = trial(args, f, layout, cap, tokens, prompt, ref)
                if cap == 8:
                    ref = base
                (args.out / (Path(name).name + f"-{cap}.json")).write_text(
                    json.dumps(r, indent=2) + "\n"
                )
                print(
                    name,
                    cap,
                    r["matches"],
                    r["avg_kl"],
                    r["feedback_counts"].get("bytes", 0),
                    flush=True,
                )
