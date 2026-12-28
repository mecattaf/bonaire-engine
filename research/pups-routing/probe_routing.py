# SPDX-License-Identifier: GPL-3.0-only
"""Isolated routing study on the indexed LoyalAI HIP graph. Not a console module."""

import argparse
import ctypes as c
import hashlib
import json
from pathlib import Path
import numpy as np
from engines.loyal.prepare import verify
from engines.common.local_files import check_pups
from engines.loyal.plan import REVISION, SLOT
from references.loyal_gpu.device import Device, digest
from references.loyal_gpu.step import Graph
from references.loyal_trace import Dense

GPU, HOST = 1958, 2048
DEFAULT = ("exact", "cold0", "cold1", "mass03", "mass07", "mass12", "mass20", "exact-repeat")
FIELDS = ("routes", "file", "gpu_hit", "host_hit", "gpu_writes", "gpu_reads")


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def api():
    lib = c.CDLL("./routing.so")
    p, u, n = c.c_void_p, c.c_uint32, c.c_size_t
    lib.attach.argtypes = [p, p, n, p, n]
    lib.attach.restype = p
    lib.release.argtypes = [p]
    lib.release.restype = None
    lib.inspect.argtypes = [p, u, p]
    lib.route.argtypes = [p, u, p, p, p]
    lib.traffic.argtypes = [p, p]
    lib.loyal_bank_reads.argtypes = [p]
    lib.loyal_bank_reads.restype = c.c_uint64
    lib.checkpoint.argtypes = [p, c.c_int]
    return lib


def trace_digest(value):
    return hashlib.sha256(np.asarray(value).tobytes()).hexdigest()


def logp(x):
    y = x.astype(np.float64) - x.max()
    return y - np.log(np.exp(y).sum())


def drop(mode, cold, prob, layer):
    candidates = np.flatnonzero(cold)
    if mode.startswith("exact"):
        return []
    if mode.startswith("cold"):
        return candidates[int(mode[4:]) :].tolist()
    if mode.startswith("mass"):
        limit = int(mode[4:]) / 100
        out = []
        for rank in reversed(candidates):
            if prob[rank] <= limit:
                out.append(int(rank))
                limit -= float(prob[rank])
        return out
    raise ValueError(mode)


class Probe:
    def __init__(self, g):
        self.g, self.d, self.e = g, g.dev, g.experts
        self.lib = api()
        self.owner = self.lib.attach(self.e.bank, self.e.mapped, GPU, self.e.host.ctypes.data, HOST)
        require(self.owner, "attach")
        self.original = self.e.evaluate
        self.e.gather = self.gather
        self.e.evaluate = self.evaluate
        self.tiers = np.empty(256, "u1")
        self.prefill = True

    def close(self):
        self.d.sync()
        self.lib.release(self.owner)
        self.owner = None

    def traffic(self):
        v = np.empty(6, "<u8")
        require(not self.lib.traffic(self.owner, v.ctypes.data), "read counters")
        return dict(
            zip(FIELDS, v.tolist()),
            verified=self.e.reads,
            calls=self.lib.loyal_bank_reads(self.e.bank),
        )

    def gather(self, layer, ids):
        require(len(set(ids)) == len(ids) == 8 and all(0 <= i < 256 for i in ids), "invalid ids")
        row = np.asarray(ids, dtype="<u4")
        gu, down = np.empty((2, 8, 4), dtype="<u4")
        require(
            not self.lib.route(
                self.owner, layer, row.ctypes.data, gu.ctypes.data, down.ctypes.data
            ),
            "read failure",
        )
        return self.d.write("gate offsets", gu), self.d.write("down offsets", down)

    def evaluate(self, layer, ids, h, weights):
        if self.prefill:
            return self.original(layer, ids, h, weights)
        d = self.d
        prob = d.read("weights")
        require(not self.lib.inspect(self.owner, layer, self.tiers.ctypes.data), "resident check")
        cold = self.tiers[ids] == 0
        remove = drop(self.mode, cold, prob, layer)
        changed_mass = 0.0
        if remove:
            raw = d.read("router")
            # Preserve the selected original subset and allow any resident backfill.
            eligible = self.tiers != 0
            must = [e for i, e in enumerate(ids) if i not in remove]
            eligible[must] = True
            require(eligible.sum() >= 8, "fewer than eight eligible experts")
            raw[~eligible] = np.finfo("f4").min
            routed = d.write("study router", raw)
            d.launch("loyal_router", 1, routed, d.buffer("ids", 32), weights, d.buffer("valid", 4))
            require(int(d.read("valid", "<u4")[0]) == 1, "invalid reroute")
            ids[:] = d.read("ids", "<u4").tolist()
            require(set(must) <= set(ids) and eligible[ids].all(), "masked router divergence")
            changed_mass = float(prob[remove].sum())
        before = self.e.reads
        out = self.original(layer, ids, h, weights)
        spent = self.e.reads - before
        require(spent == int(cold.sum()) - len(remove), "cache charges diverged")
        self.history.append(
            [
                int(cold.sum()),
                spent,
                len(remove),
                changed_mass,
                int((self.tiers[ids] == 2).sum()),
                int((self.tiers[ids] == 1).sum()),
            ]
        )
        return out

    def save(self):
        g, d = self.g, self.d
        d.sync()
        require(not self.lib.checkpoint(self.owner, 1), "snapshot")
        self.position = g.pos
        self.tokens = list(g.history)
        self.index = {k: bytes(state) for k, (state, _, _) in g.index.by_layer.items()}
        self.state = {
            k: d.read(k, "u1")
            for k in d.buffers
            if isinstance(k, str) and k.endswith((".state", ".history", ".keys", ".values"))
        }
        require(len(self.index) == 10 and len(self.state) == 81, "incomplete state")

    def reset(self):
        g, d = self.g, self.d
        d.sync()
        require(not self.lib.checkpoint(self.owner, 0), "restore")
        g.pos = self.position
        g.history = list(self.tokens)
        for k, (state, _, _) in g.index.by_layer.items():
            c.memmove(c.byref(state), self.index[k], len(self.index[k]))
        for k, value in self.state.items():
            d.write(k, value)

    def run(self, mode, seed, base, steps):
        self.prefill = False
        self.mode = mode
        self.history = []
        start = self.traffic()
        route = []
        outputs = []
        details = []
        predicted = int(seed.argmax())
        for i in range(steps):
            token = predicted if base is None or i == 0 else int(base[i - 1].argmax())
            ids, logits, _, _ = self.g.append(token)
            route.append(ids)
            expected = logits if base is None else base[i]
            exact = logp(expected)
            current = logp(logits)
            predicted = int(logits.argmax())
            details.append(
                dict(
                    target=int(expected.argmax()),
                    got=predicted,
                    token=token,
                    kl=float(np.dot(np.exp(exact), exact - current)),
                    regret=float(exact.max() - exact[predicted]),
                )
            )
            outputs.append(logits)
        array = np.stack(outputs)
        history = np.asarray(self.history).reshape(steps, 40, 6)
        end = {k: v - start[k] for k, v in self.traffic().items()}
        require(
            end["file"] == end["verified"] == end["calls"] == int(history[:, :, 1].sum()),
            "mismatched reads",
        )
        require(end["gpu_reads"] == 0 and end["routes"] == steps * 40, "transfers")
        require(end["gpu_hit"] + end["host_hit"] + end["file"] == steps * 320, "unbalanced")
        result = dict(
            mode=mode,
            top1=sum(d["target"] == d["got"] for d in details),
            steps=steps,
            kl=float(np.mean([d["kl"] for d in details])),
            regret=float(np.mean([d["regret"] for d in details])),
            counters=end,
            bytes=end["file"] * SLOT,
            dropped=int(history[:, :, 2].sum()),
            missed_before=int(history[:, :, 0].sum()),
            lost_mass=float(history[:, :, 3].mean()),
            per_layer=history.sum(0).tolist(),
            per_step=history.sum(1).tolist(),
            routes_sha256=trace_digest(np.array(route, "u1")),
            logits_sha256=trace_digest(array),
            details=details,
        )
        return result, array


def run(args, case):
    path = args.root / "native" / f"{case}.u32"
    tokens = np.fromfile(path, dtype="<u4").tolist()
    d = Device(Path("lab"), Dense(args.root / "source"))
    g = p = None
    try:
        g = Graph(d, args.root / "bank", args.root / "pages", GPU, HOST, indexed=True)
        p = Probe(g)
        for i, tok in enumerate(tokens):
            _, seed, _, _ = g.append(tok, head=i == len(tokens) - 1)
        p.save()
        report = dict(
            device=d.hip.name,
            model=REVISION,
            prompt=case,
            prompt_tokens=len(tokens),
            prompt_digest=digest(path),
            prompt_counters=p.traffic(),
            gpu_slots=GPU,
            host_slots=HOST,
            age=128,
            console_qualified=False,
            modules=d.hashes,
            seed=int(seed.argmax()),
            fields=["candidate_cold", "reads", "replaced", "removed_mass", "gpu_hits", "host_hits"],
            study=digest(Path(__file__)),
            shim=digest(Path("routing.c")),
            results=[],
        )
        print("prefill", case, len(tokens), report["prompt_counters"], flush=True)
        base = None
        for mode in args.modes:
            if base is not None:
                p.reset()
            record, outputs = p.run(mode, seed, base, args.steps)
            if base is None:
                base = outputs
                generated = [int(seed.argmax())] + [e["got"] for e in record["details"]]
                report["greedy_digest"] = trace_digest(np.array(generated, "<u4"))
            if mode == "exact-repeat":
                require(
                    base.tobytes() == outputs.tobytes()
                    and record["routes_sha256"] == report["results"][0]["routes_sha256"]
                    and record["counters"] == report["results"][0]["counters"],
                    "checkpoint replay mismatch",
                )
                report["validated_restore"] = True
            report["results"].append(record)
            print(case, mode, record["top1"], record["kl"], record["counters"]["file"], flush=True)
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
    parser.add_argument("--modes", nargs="+", default=DEFAULT)
    args = parser.parse_args()
    require(args.modes[0] == "exact" and args.modes[-1] == "exact-repeat", "need exact controls")
    require(
        1 <= args.steps <= 256
        and all(c in ("coding", "review", "role-implement", "role-design") for c in args.cases),
        "inputs",
    )
    args.out.mkdir()
    check_pups(args.root)
    verify(args.root / "source")
    for case in args.cases:
        run(args, case)
