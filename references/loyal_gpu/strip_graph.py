# SPDX-License-Identifier: GPL-3.0-only
"""Indexed, layer-major Pups prompt checks against scalar HIP. Correctness only."""

import argparse
import hashlib
import socket
import json
from pathlib import Path

import numpy as np

from engines.loyal.bonaire.test_tentative_hip import recurrent
from engines.loyal.plan import REVISION, SLOT
from engines.loyal.prepare import verify
from engines.common.local_files import check_local_tree, check_pups, require_regular_local
from references.loyal_gpu.device import Device, ROOT, digest
from references.loyal_gpu.index import CONTEXT, Index
from references.loyal_gpu.step import ENGRAM, Graph, MODULES, records
from references.loyal_gpu.strip import Owner, plus
from references.loyal_trace import BASE, Dense


class Prompt(Graph):
    def __init__(self, d, root, rows, **policy):
        self.dev = d
        self.pos, self.limit = 0, CONTEXT
        self.history = []
        pages = root / "pages/engram.bin"
        if digest(pages) != ENGRAM:
            raise ValueError("bad Engram")
        for module, source in MODULES.items():
            d.load("loyal-strip", "strip.cl") if module == "loyal" else d.load(module, source)
        d.load("loyal-graph-index", "index.cl")
        self.index = Index(d)
        self.x, self.h = d.buffer("x", 8192 * 4), d.buffer("blend", 2048 * 4)
        self.experts = Owner(d, root / "bank", rows, **policy)
        self.pages = pages.open("rb")

    def gather(self, prefix):
        d = self.dev
        logits = d.mv(prefix + "gate.weight", "blend", "router")
        prob = d.buffer("weights", 8 * 4)
        d.launch("loyal_router", 1, logits, d.buffer("ids", 8 * 4), prob, d.buffer("valid", 4))
        gate = d.mv(prefix + "shared_expert.gate_proj.weight", "blend", "shared gate")
        up = d.mv(prefix + "shared_expert.up_proj.weight", "blend", "shared up")
        d.launch("loyal_shared_mul", 2, gate, up, d.buffer("shared hidden", 512 * 4))
        d.mv(prefix + "shared_expert.down_proj.weight", "shared hidden", "shared down")
        d.mv(prefix + "shared_expert_gate.weight", "blend", "shared scale")
        if d.read("valid", "<u4")[0] != 1:
            raise ValueError("nonfinite route")
        return (
            d.read("ids", "<u4"),
            d.read("weights"),
            d.read("blend"),
            d.read("x"),
            d.read("inject"),
            d.read("shared down"),
            d.read("shared scale"),
        )

    def tile(self, tokens, width):
        d = self.dev
        n = len(tokens)
        first = self.pos
        if not 1 <= n <= self.experts.rows or first + n > CONTEXT:
            raise ValueError("bad prompt size")
        xs, packets, cs = [], [], []
        logs = [([], [], []) for _ in tokens]
        for j, t in enumerate(tokens):
            d.embed(t)
            xs.append(d.read("x"))
            self.history = self.history[-2:] + [t]
            packets.append(records(d.dense, self.pages.fileno(), self.history))
            a = np.float32(first + j) * 1e7 ** (-np.arange(32, dtype=np.float32) / 32)
            cs.append(np.concatenate([np.cos(a), np.sin(a)]))
        for layer in range(40):
            prefix = BASE + f"layers.{layer}."
            stage = []
            for j in range(n):
                self.pos = first + j
                d.write("x", xs[j])
                if layer == 1:
                    self.ple(prefix + "ple.", d.write("records", packets[j]))
                inject = self.block(prefix + "attn_hyper_connection.")
                if layer % 4 == 3:
                    y = self.attention(prefix + "self_attn.", d.write("rope", cs[j]))
                else:
                    y = self.delta(prefix + "linear_attn.")
                d.launch("loyal_residual", 32, self.x, inject, y)
                self.block(prefix + "mlp_hyper_connection.")
                fields = self.gather(prefix + "mlp.")
                logs[j][0].append(fields[0].tolist())
                logs[j][2].append(d.read("router"))
                stage.append(fields)
            ids, prob, blend = [np.stack([f[k] for f in stage]) for k in range(3)]
            routed = self.experts.evaluate(layer, blend, ids, prob, width)
            for j, (_, _, _, x, inj, shared, scale) in enumerate(stage):
                d.launch(
                    "loyal_mlp_add",
                    8,
                    d.write("x", x),
                    d.write("inject", inj),
                    d.write("shared down", shared),
                    d.write("shared scale", scale),
                    plus(routed, j * 2048 * 4),
                )
                xs[j] = d.read("x")
                logs[j][1].append(xs[j])
        self.pos = first + n
        for j, (route, hidden, router) in enumerate(logs):
            d.write("x", xs[j])
            self.block(BASE + "hyper_connection_mixer.", final=True)
            d.mv("lm_head.weight", "blend", "head")
            yield np.asarray(route), d.read("head"), hidden, router


def sig(x):
    return hashlib.sha256(np.asarray(x).tobytes()).hexdigest()


def inspect(route, logits, hidden, router):
    if (
        np.shape(route) != (40, 8)
        or np.shape(hidden) != (40, 8192)
        or np.shape(router) != (40, 256)
        or logits.shape != (248320,)
        or not np.isfinite(logits).all()
    ):
        raise ValueError("incomplete step")
    return dict(
        routes=sig(route),
        logits=sig(logits),
        hidden=sig(hidden),
        routers=sig(router),
        top=int(np.argmax(logits)),
    )


def state(g):
    d = g.dev
    h = hashlib.sha256()
    planes = sorted(k for k in d.buffers if isinstance(k, str) and k.endswith((".keys", ".values")))
    if len(planes) != 20 or len(g.index.by_layer) != 10:
        raise ValueError("bad state coverage")
    for key in planes:
        h.update(d.read(key, "<u2")[: 512 * g.pos].tobytes())
    for key in sorted(g.index.by_layer):
        h.update(bytes(g.index.by_layer[key][0]))
    return dict(pos=g.pos, recurrent=recurrent(d), kv_index=h.hexdigest(), history=g.history)


def trial(root, lab, tokens, chunks, feedback, strip, width, **policy):
    d = Device(lab, Dense(root / "source"))
    g = None
    try:
        g = (
            Prompt(d, root, max(chunks), **policy)
            if strip
            else Graph(d, root / "bank", root / "pages", 1958, 2048, indexed=True)
        )
        packets = []
        frontiers = []
        stats = []
        for n in chunks + [1] * feedback:
            ids = tokens[g.pos : g.pos + n] if g.pos < len(tokens) else [packets[-1]["top"]]
            if len(ids) != n:
                raise ValueError("incorrect tile length")
            steps = g.tile(ids, width) if strip else (g.append(t, capture=True) for t in ids)
            packets.extend(inspect(*s) for s in steps)
            frontiers.append(state(g))
            if strip:
                stats.append(g.experts.counters())
        return (
            dict(packets=packets, frontiers=frontiers),
            dict(
                stats=stats,
                device=d.hip.name,
                modules=d.hashes,
                launches=dict(d.launches),
                expert_scratch=sum(
                    n
                    for key, (_, n) in d.buffers.items()
                    if isinstance(key, tuple) and key[0] == "strip"
                ),
            ),
        )
    finally:
        if g is not None:
            g.close()
        d.close()


def prompt_policy(tiles, *, tail=False, charge_scratch=False):
    """16 transient slots are already part of the 1,958 mapped slots."""
    if not tiles or not all(type(n) is int and 1 <= n <= 256 for n in tiles):
        raise ValueError("invalid prompt tile size")
    policy = {}
    if tail:
        if len(tiles) != 1 or tiles[0] <= 2:
            raise ValueError("tail admission expects one grouped prompt")
        policy["tail"] = True
    if charge_scratch:
        # Keep the 64-row control's mapped plus strip allocation budget.
        extra = max(0, max(tiles) - 64) * 140320
        policy["slots"] = 1958 - (extra + SLOT - 1) // SLOT
    return policy


def run(args):
    charge = getattr(args, "charge_scratch", False)
    policy = prompt_policy(args.tiles, tail=getattr(args, "tail", False), charge_scratch=charge)
    if [name for _, name in socket.if_nameindex()] != ["lo"]:
        raise ValueError("require an isolated network namespace")
    for module in (*MODULES, "loyal-strip", "loyal-graph-index"):
        check_local_tree(args.lab / module)
    check_pups(args.root)
    verify(args.root / "source")
    with args.tokens.open("rb") as f:
        require_regular_local(f.fileno())
        tokens = np.fromfile(f, "<u4").tolist()
    count = sum(args.tiles)
    if (
        not args.tiles
        or not all(1 <= n <= 256 for n in args.tiles)
        or count > len(tokens)
        or args.feedback < 0
        or count + args.feedback > CONTEXT
    ):
        raise ValueError("invalid length")
    tokens = tokens[:count]
    base = (args.root, args.lab, tokens, args.tiles, args.feedback)
    ref, info = trial(*base, False, 1)
    actual, profile = trial(*base, True, args.width, **policy)
    if charge and profile["expert_scratch"] + policy["slots"] * SLOT > 64 * 140320 + 1958 * SLOT:
        raise ValueError("strip scratch exceeds control budget")
    if info["device"] != profile["device"]:
        raise ValueError("device changed")
    if ref != actual:
        diff = [
            (group, pos, k)
            for group in ref
            for pos, (a, b) in enumerate(zip(ref[group], actual[group], strict=True))
            for k in a
            if a[k] != b[k]
        ]
        raise ValueError(f"full graph mismatch {diff[:20]}")
    return dict(
        model=REVISION,
        device=info["device"],
        console_qualified=False,
        timed=False,
        scope="Strix HIP full indexed graph. Includes host inspection copies.",
        source_sha256=digest(Path(__file__)),
        owner_sha256=digest(Path(__file__).with_name("strip.py")),
        included_kernel_sha256=digest(ROOT / "kernels/loyal/pups.cl"),
        input_sha256=sig(np.asarray(tokens, "<u4")),
        tiles=args.tiles,
        width=args.width,
        feedback=args.feedback,
        bitwise_equal=True,
        prompt_policy=policy,
        strip_cache_sha256=digest(ROOT / "engines/loyal/strip.inc"),
        scalar=info,
        strip=profile,
        **ref,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("tokens", type=Path)
    p.add_argument("--lab", type=Path, default=Path("lab"))
    p.add_argument("--tiles", type=int, nargs="+", required=True)
    p.add_argument("--feedback", type=int, default=1)
    p.add_argument("--width", type=int, choices=[1, 2, 4, 8], default=8)
    p.add_argument("--tail", action="store_true", help="Rank admissions by the last prompt rows")
    p.add_argument(
        "--charge-scratch",
        action="store_true",
        help="Charge extra strip scratch against mapped slots",
    )
    print(json.dumps(run(p.parse_args()), indent=2))
