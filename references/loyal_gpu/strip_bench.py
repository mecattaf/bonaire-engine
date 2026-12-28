# SPDX-License-Identifier: GPL-3.0-only
"""Warm measured routed projections for one Pups layer. No console or end-to-end timing."""

import argparse
import ctypes as c
import json
from pathlib import Path
import statistics

import numpy as np
from engines.common.local_files import check_local_tree, require_regular_local

from references.loyal_gpu.device import Device, ROOT, digest
from references.loyal_gpu.experts import Experts
from references.loyal_gpu.strip import Owner, Work, plus

BATCH = 3
ROUNDS = 7
WIDTHS = (1, 2, 4, 8)


def prepare(d, commands):
    """Build launch arguments once, then retain references while measuring."""
    items = []
    for name, groups, *args in commands:
        fn, local, schema = d.functions[name]
        if len(args) != len(schema) or not all(isinstance(p, c.c_void_p) and p.value for p in args):
            raise ValueError("invalid prepared kernel")
        params = (c.c_void_p * len(args))(*(c.cast(c.byref(a), c.c_void_p) for a in args))
        items.append((fn, groups, local, args, params))

    def submit():
        for fn, groups, local, args, params in items:
            d.hip.call(
                "hipModuleLaunchKernel",
                fn,
                groups,
                1,
                1,
                local,
                1,
                1,
                0,
                d.hip.stream,
                params,
                None,
            )

    return submit


def measure(d, submit):
    h = d.hip
    start, end = c.c_void_p(), c.c_void_p()
    try:
        for ev in (start, end):
            h.call("hipEventCreate", c.byref(ev))
        h.call("hipEventRecord", start, h.stream)
        for _ in range(BATCH):
            submit()
        h.call("hipEventRecord", end, h.stream)
        h.call("hipEventSynchronize", end)
        ms = c.c_float()
        h.call("hipEventElapsedTime", c.byref(ms), start, end)
        return ms.value * 1000 / BATCH
    finally:
        for ev in (start, end):
            if ev.value:
                h.call("hipEventDestroy", ev)


def stage(owner, work, ids, rot, truth, seen, covered, rng):
    n = work.start[work.count]
    d = owner.d
    results = {}
    submit = {}
    gu = owner._buf("gu", 1024 * 8 * 4)
    mid = owner._buf("mid", 512 * 8 * 4)
    out = owner._buf("down", 2048 * 8 * 4)
    ordered = np.asarray(work.occurrence[:n])
    for width in WIDTHS:
        # Only the last check commits coverage of the entire stage.
        plan, runs = owner.describe(
            work,
            ids,
            seen if width == 8 else seen.copy(),
            covered if width == 8 else covered.copy(),
            width,
        )
        desc = owner._put(("descriptors", width), 2 * 8 * 64, plan)
        commands = []
        for k, count, first in runs:
            commands.append(
                (
                    f"loyal_strip_gate_{k}",
                    1024 * count,
                    owner.arena,
                    plus(desc, 64 * first),
                    owner.steps,
                    rot,
                    gu,
                )
            )
        commands.append(("loyal_silu_fwht", n, gu, owner.short, mid))
        for k, count, first in runs:
            commands.append(
                (
                    f"loyal_strip_down_{k}",
                    2048 * count,
                    owner.arena,
                    plus(desc, (plan.shape[1] + first) * 64),
                    owner.steps,
                    mid,
                    out,
                )
            )
        for name, cols in [("gu", 1024), ("mid", 512), ("down", 2048)]:
            poison = np.full((len(ids) * 8, cols), np.nan, np.float32)
            owner._put(name, 8 * cols * 4, poison)
        for cmd in commands:
            d.launch(*cmd)
        for i, (name, cols) in enumerate([("gu", 1024), ("mid", 512), ("down", 2048)]):
            actual = d.read(("strip", name)).reshape(-1, cols)
            span = ordered if name == "down" else np.arange(n)
            target = truth[i].reshape(-1, cols)[ordered]
            if target.tobytes() != actual[span].tobytes() or not np.isfinite(target).all():
                raise ValueError(f"{name} mismatch at width {width}")
            mask = np.ones(len(ids) * 8, dtype=bool)
            mask[span] = False
            if not np.isnan(actual[mask]).all():
                raise ValueError(f"{name} touched another stage")
        submit[width] = prepare(d, commands)
        results[width] = dict(jobs=plan.shape[1], launches=len(commands), samples_us=[])
    for r in range(ROUNDS + 1):
        for width in rng.permutation(WIDTHS).tolist():
            elapsed = measure(d, submit[width])
            if r:
                results[width]["samples_us"].append(elapsed)
    for result in results.values():
        result["median_us"] = statistics.median(result["samples_us"])
    return dict(unique=work.count, consumers=n, widths=results)


def case(args, ids, seed):
    d = Device(args.lab, None)
    ref = owner = None
    n = len(ids)
    try:
        for spec in (
            ("loyal-strip", "strip.cl"),
            ("loyal-activation", "activation.cl"),
            ("loyal-fused", "fused.cl"),
        ):
            d.load(*spec)
        owner = Owner(d, args.bank, n, slots=256, hosts=256)
        ref = Experts(d, args.bank, 256, 256, 1)
        rng = np.random.default_rng(seed)
        h = rng.standard_normal((n, 2048), dtype=np.float32)
        prob = rng.random((n, 8), dtype=np.float32)
        prob /= prob.sum(1, keepdims=True)
        reference = []
        for x, row, w in zip(h, ids, prob, strict=True):
            ref.evaluate(0, row.tolist(), d.write("h", x), d.write("p", w))
            reference.append([d.read(k) for k in ("gate up", "routed hidden", "down", "routed")])
        truth = [np.stack(items) for items in zip(*reference, strict=True)]
        rot = owner._buf("rot", 2048 * 4)
        src = owner._put("source", 2048 * 4, h)
        d.launch("loyal_fwht", 4 * n, src, owner.signs, rot, 4)
        if owner.lib.loyal_strip_begin(owner.owner, 0, n, ids.ctypes.data):
            raise ValueError("bad input route")
        stages = []
        seen, covered = set(), bytearray(n * 8)
        while True:
            work = Work()
            if owner.lib.loyal_strip_next(owner.owner, c.byref(work)):
                raise ValueError("strip read error")
            status = 2
            try:
                stages.append(stage(owner, work, ids, rot, truth, seen, covered, rng))
                status = 1
            finally:
                d.sync()
                if owner.lib.loyal_strip_retire(owner.owner, work.ticket, status) and status == 1:
                    raise ValueError("invalid ticket")
            if work.last:
                break
        if not all(covered):
            raise ValueError("incomplete coverage")
        total = {w: sum(t["widths"][w]["median_us"] for t in stages) for w in WIDTHS}
        counts = {w: sum(t["widths"][w]["jobs"] for t in stages) for w in WIDTHS}
        calls = {w: sum(t["widths"][w]["launches"] for t in stages) for w in WIDTHS}
        return dict(
            rows=n,
            unique=len(seen),
            seed=seed,
            bitwise=True,
            untouched=True,
            total_us=total,
            bundles=counts,
            launches=calls,
            stages=stages,
            device=d.hip.name,
            modules=d.hashes,
        )
    finally:
        if owner is not None:
            owner.close()
        if ref is not None:
            ref.close()
        d.close()


def run(args):
    check_local_tree(args.bank)
    with args.tags.open("rb") as f:
        require_regular_local(f.fileno())
        ids = np.fromfile(f, "u1").reshape(-1, 40, 8)[:64, 0, :].astype("<u4", order="C")
    if len(ids) != 64:
        raise ValueError("need 64 prompt rows")
    repeated = np.stack([np.roll(ids[0], k) for k in range(64)])
    return dict(
        scope="Warm Strix events, authenticated layer 0. Synthetic activations. "
        "Gate+up, fused activation/rotation and down scatter only. Same resident "
        "ticket for each comparison. Excludes input FWHT, router, mixing, reader and scheduling.",
        console_qualified=False,
        rounds=ROUNDS,
        batch=BATCH,
        trace_sha256=digest(args.tags),
        source_sha256=digest(Path(__file__)),
        included_kernel_sha256=digest(ROOT / "kernels/loyal/pups.cl"),
        trace=case(args, ids, 20261228),
        repeated=case(args, repeated, 20261229),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("bank", type=Path)
    p.add_argument("tags", type=Path)
    p.add_argument("--lab", type=Path, default=Path("lab"))
    print(json.dumps(run(p.parse_args()), indent=2))
