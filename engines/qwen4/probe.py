# SPDX-License-Identifier: GPL-3.0-only
"""Separate exploratory MoE variants. Never use as an equivalence or quality gate."""

import argparse
from collections import Counter
import json
from pathlib import Path

import numpy as np

from engines.qwen4 import pack
from engines.qwen4.graph import Graph, MODULES
from references.loyal_gpu.device import Device


class Probe(Graph):
    def begin(self, name):
        self.mode = name
        self.skips = 0
        self.affected = 0
        self.p = []
        self.cold = []
        self.ids = []
        self.effects = []
        self.mask = []
        self.layers = []

    def select(self, layer, ids, prob):
        p = self.d.read((self.label, "prob"))
        pool = self.pool[self.layout.stride[layer]]
        cold = [(layer, int(e)) not in pool.table for e in ids]
        self.p.append(p)
        self.cold.append(cold)
        self.ids.append(ids)
        if self.mode == "exact":
            return ids, prob
        # The baseline supports all eight. Other names explicitly change the model.
        keep = np.ones(8, dtype=bool)
        if self.mode in ("six", "four"):
            keep[6 if self.mode == "six" else 4 :] = False
        else:
            limit = {"cold03": 0.03, "cold07": 0.07, "cold12": 0.12, "cold20": 0.20}[self.mode]
            budget = limit
            for i in range(7, 0, -1):
                if cold[i] and p[i] <= budget:
                    keep[i] = False
                    budget -= float(p[i])
        self.skips += 8 - int(keep.sum())
        self.affected += int(not keep.all())
        if keep.all():
            return ids, prob
        w = np.zeros(8, "<f4")
        w[: keep.sum()] = p[keep] / p[keep].sum()
        return ids[keep], self.d.write("subset weights", w)

    def ffn(self, layer):
        ids = super().ffn(layer)
        if self.mode == "exact":
            down = self.d.read((self.label, "down")).reshape(8, 2048)
            mix = self.d.read((self.label, "routed"))
            # L2 norm of each term relative to the routed branch, and of
            # dropping both tail entries then renormalizing as an example.
            p = self.p[-1]
            rel = np.linalg.norm(down, axis=1) * p / max(1e-20, np.linalg.norm(mix))
            six = p[:6] @ down[:6] / p[:6].sum()
            self.effects.append(
                np.append(rel, np.linalg.norm(mix - six) / max(1e-20, np.linalg.norm(mix)))
            )
        return ids


def logp(x):
    y = x.astype(np.float64) - x.max()
    return y - np.log(np.exp(y).sum())


def trial(f, layout, args, mode, tokens, ref):
    d = Device(args.modules, None)
    try:
        for module in MODULES + [("qwen-subset", "subset.cl")]:
            d.load(*module)
        g = Probe(d, f, layout, args.slots)
        g.begin(mode)
        exact = mode == "exact"
        baseline = []
        rows = []

        def counters():
            return sum((p.counters for p in g.pool.values()), Counter())

        start = Counter()
        for i, t in enumerate(tokens):
            if i == args.prompt:
                start = counters()
                skipped = g.skips
            _, scores, _ = g.append(t, head=i >= args.prompt - 1)
            if scores is None:
                continue
            if exact:
                baseline.append(scores)
            b = scores if exact else ref[len(rows)]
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
        if exact:
            np.savez_compressed(
                args.out / "terms.npz",
                p=g.p,
                effects=g.effects,
                cold=g.cold,
                ids=g.ids,
                tokens=tokens,
            )
        counts = counters() - start
        result = dict(
            mode=mode,
            console_qualified=False,
            same_context=True,
            matches=sum(x["top"] == x["base"] for x in rows),
            scored=len(rows),
            avg_kl=float(np.mean([x["kl"] for x in rows])),
            avg_regret=float(np.mean([x["regret"] for x in rows])),
            prompt=args.prompt,
            feedback=len(tokens) - args.prompt,
            feedback_counts=dict(counts),
            feedback_skipped=g.skips - skipped,
            rows=rows,
        )
        (args.out / (mode + ".json")).write_text(json.dumps(result, indent=2) + "\n")
        print(mode, result["matches"], result["avg_kl"], counts, flush=True)
        return baseline
    finally:
        d.close()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("package", type=Path)
    ap.add_argument("tokens", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--prompt", type=int, required=True)
    ap.add_argument("--steps", type=int, default=64)
    ap.add_argument("--slots", type=int, default=224)
    ap.add_argument("--modules", type=Path, default=Path("lab"))
    args = ap.parse_args()
    args.out.mkdir()
    x = np.loadtxt(args.tokens, dtype=int, ndmin=1).tolist()[: args.prompt + args.steps - 1]
    if not 1 <= args.prompt < len(x) or len(x) != args.prompt + args.steps - 1:
        raise ValueError("bad prompt or insufficient IDs")
    with args.package.open("rb") as f:
        layout = pack.admit(f, "main")
        ref = trial(f, layout, args, "exact", x, None)
        for setting in ("cold03", "cold07", "cold12", "cold20", "six", "four"):
            trial(f, layout, args, setting, x, ref)
