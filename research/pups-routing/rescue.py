# SPDX-License-Identifier: GPL-3.0-only
"""Greedy decoding with conditional token retries. Experimental output only."""

import argparse
import ctypes as c
import json
from pathlib import Path
import numpy as np
from references.loyal_index_native import State
from ablate import page_counts
import probe_routing as rp

POLICIES = [
    ("exact", 0),
    ("exact", 0.5),
    ("exact", 1.5),
    ("exact", 3.0),
    ("mass12", 1.5),
    ("exact", float("inf")),
]


class Undo:
    def __init__(self, g):
        self.g = g
        self.d = g.dev
        self.pairs = []
        for key, (ptr, size) in list(self.d.buffers.items()):
            if isinstance(key, str) and key.endswith((".state", ".history")):
                self.pairs.append((ptr, self.d.buffer(("undo", key), size), size))
        self.n = sum(size for _, _, size in self.pairs)
        rp.require(len(self.pairs) == 61 and self.n == 66158592, "incorrect footprint")

    def copy(self, save):
        for ptr, temp, size in self.pairs:
            src, dst = (ptr, temp) if save else (temp, ptr)
            self.d.hip.call("hipMemcpyAsync", dst, src, size, 3, self.d.hip.stream)

    def save(self):
        self.copy(True)
        self.tokens = list(self.g.history)
        self.pos = self.g.pos
        self.snapshot = {
            k: c.string_at(c.byref(state), State.keys.offset)
            for k, (state, _, _) in self.g.index.by_layer.items()
        }
        rp.require(len(self.snapshot) == 10, "incomplete index")

    def restore(self):
        self.copy(False)
        rp.require(self.g.pos == self.pos + 1, "invalid restore point")
        self.g.pos = self.pos
        self.g.history = self.tokens
        # The next row overwrites retired KV/pooled-key storage before use.
        # Restore count and incomplete tail for each of the ten layers.
        for k, (state, _, _) in self.g.index.by_layer.items():
            c.memmove(c.byref(state), self.snapshot[k], State.keys.offset)


def run(args, case):
    path = args.root / "native" / f"{case}.u32"
    tokens = np.fromfile(path, dtype="<u4").tolist()
    d = rp.Device(Path("lab"), rp.Dense(args.root / "source"))
    g = p = None
    try:
        g = rp.Graph(d, args.root / "bank", args.root / "pages", rp.GPU, rp.HOST, indexed=True)
        p = rp.Probe(g)
        for i, tok in enumerate(tokens):
            _, seed, _, _ = g.append(tok, head=i == len(tokens) - 1)
        p.save()
        print("prefill", case, len(tokens), p.traffic(), flush=True)
        undo = Undo(g)
        report = dict(
            prompt=case,
            prompt_digest=rp.digest(path),
            prompt_tokens=len(tokens),
            prefill=p.traffic(),
            seed=int(seed.argmax()),
            results=[],
            console_qualified=False,
            routing_sha256=rp.digest(Path(rp.__file__)),
            study_sha256=rp.digest(Path(__file__)),
            undo_device_bytes=undo.n,
            undo_host_index_bytes=10 * State.keys.offset,
        )
        control, base = p.run("exact", seed, None, args.steps)
        target = [int(seed.argmax())] + [e["got"] for e in control["details"]]
        report["reference"] = dict(
            output=target,
            logits=control["logits_sha256"],
            routes=control["routes_sha256"],
            counters=control["counters"],
        )
        for mode, threshold in POLICIES:
            p.reset()
            p.history = []
            start = p.traffic()
            rows = []
            logits = []
            generated = [target[0]]
            route = []
            for pos in range(args.steps):
                before = p.e.reads
                t = generated[-1]
                if threshold:
                    undo.save()
                    p.mode = "cold0"
                    ids, z, _, _ = p.g.append(t)
                    rp.require(p.e.reads == before, "unexpected probe read")
                    values = np.partition(z, -2)
                    delta = float(values[-1] - values[-2])
                    proposal = int(z.argmax())
                else:
                    delta = proposal = None
                retry = bool(threshold and delta < threshold)
                if retry:
                    undo.restore()
                if not threshold or retry:
                    p.mode = mode
                    ids, z, _, _ = p.g.append(t)
                generated.append(int(z.argmax()))
                route.append(ids)
                logits.append(z)
                rows.append(
                    dict(
                        retry=retry,
                        margin=delta,
                        proposal=proposal,
                        picked=generated[-1],
                        reads=p.e.reads - before,
                    )
                )
            end = {k: v - start[k] for k, v in p.traffic().items()}
            rp.require(
                end["file"] == end["calls"] == end["verified"] == sum(x["reads"] for x in rows),
                "read counters",
            )
            rp.require(
                end["routes"] == 40 * (args.steps + sum(x["retry"] for x in rows)), "route count"
            )
            first = next(
                (i for i, (left, r) in enumerate(zip(target, generated)) if left != r), None
            )
            result = dict(
                retry_mode=mode,
                threshold=threshold if np.isfinite(threshold) else "always",
                first_difference=first,
                output=generated,
                rows=rows,
                counters=end,
                retries=sum(x["retry"] for x in rows),
                logits=rp.trace_digest(np.stack(logits)),
                routes=rp.trace_digest(np.asarray(route, "u1")),
                pages=page_counts(d, tokens + generated[:-1], len(tokens)),
            )
            if not threshold or np.isinf(threshold):
                rp.require(
                    result["logits"] == control["logits_sha256"]
                    and result["routes"] == control["routes_sha256"],
                    "state or proposal leaked",
                )
                if threshold:
                    report["verified_full_retry"] = True
            print(case, mode, threshold, first, result["retries"], end["file"], flush=True)
            report["results"].append(result)
            out = args.out / f"{case}.json"
            out.write_text(json.dumps(report, indent=2) + "\n")
    finally:
        if p:
            p.close()
        if g:
            g.close()
        d.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--cases", nargs="+", default=["coding", "review"])
    parser.add_argument("--steps", type=int, default=63)
    args = parser.parse_args()
    rp.require(
        1 <= args.steps <= 256
        and all(c in ("coding", "review", "role-implement", "role-design") for c in args.cases),
        "inputs",
    )
    args.out.mkdir()
    rp.check_pups(args.root)
    rp.verify(args.root / "source")
    for case in args.cases:
        run(args, case)
