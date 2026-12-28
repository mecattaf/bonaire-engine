# SPDX-License-Identifier: GPL-3.0-only
"""Compare main graph with scalar llama.cpp observations on fixed token IDs."""

import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from engines.qwen4 import pack
from engines.qwen4.graph import Graph, MODULES
from references.loyal_gpu.device import Device


def metrics(x, y):
    if x.shape != y.shape or not np.isfinite(x).all() or not np.isfinite(y).all():
        raise ValueError("shape or finite check")
    x = x.astype(np.float64)
    y = y.astype(np.float64)
    return dict(
        cos=float(x @ y / (np.linalg.norm(x) * np.linalg.norm(y))),
        rms=float(np.sqrt(np.mean((x - y) ** 2))),
        max_abs=float(np.max(np.abs(x - y))),
    )


def run(args):
    with args.package.open("rb") as f:
        layout = pack.admit(f, "main")
        d = Device(args.modules, None)
        try:
            for mod in MODULES:
                d.load(*mod)
            g = Graph(d, f, layout, args.slots)
            inputs = np.loadtxt(args.trace / "tokens.txt", dtype=int, ndmin=1).tolist()
            ref = np.loadtxt(args.trace / "predictions.txt", dtype=int, ndmin=1).tolist()
            ids = np.fromfile(args.trace / "routes.u8", "u1").reshape(len(inputs), 40, 8)
            rows = []
            greedy = []
            for p, token in enumerate(inputs[: args.limit]):
                if args.free and p >= args.prompt:
                    token = greedy[-1]
                routes, logits, hidden = g.append(token, capture=p < 2)
                greedy.append(int(np.argmax(logits)))
                per_layer = {}
                for name, vec in hidden.items():
                    path = args.trace / f"{p}-{name}.f32"
                    if path.exists():
                        per_layer[name] = metrics(vec, np.fromfile(path, "<f4"))
                overlap = sum(len(set(a) & set(b)) for a, b in zip(ids[p], routes, strict=True))
                row = dict(
                    pos=p,
                    token=token,
                    expected=ref[p],
                    got=greedy[-1],
                    matching_ids=overlap,
                    route_sha256=hashlib.sha256(routes.tobytes()).hexdigest(),
                    logits_sha256=hashlib.sha256(logits.tobytes()).hexdigest(),
                    activations=per_layer,
                )
                path = args.trace / f"{p}-logits.f32"
                if path.exists():
                    row["logits"] = metrics(logits, np.fromfile(path, "<f4"))
                rows.append(row)
            return dict(
                device=d.hip.name,
                console_qualified=False,
                main_only=True,
                modules=d.hashes,
                source=layout.pin.sha256,
                slots_per_stride=args.slots,
                free=args.free,
                prompt=args.prompt,
                correct=sum(r["got"] == r["expected"] for r in rows),
                positions=len(rows),
                launches=dict(d.launches),
                memory_bytes=sum(n for ptr, n in d.buffers.values()),
                pools={k: dict(v.counters) for k, v in g.pool.items()},
                rows=rows,
            )
        finally:
            d.close()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("package", type=Path)
    ap.add_argument("trace", type=Path)
    ap.add_argument("--prompt", type=int, required=True)
    ap.add_argument("--modules", type=Path, default=Path("lab"))
    ap.add_argument("--limit", type=int, default=1024)
    ap.add_argument("--slots", type=int, default=32)
    ap.add_argument("--free", action="store_true")
    args = ap.parse_args()
    if args.prompt < 1 or args.limit < 1:
        ap.error("positive length required")
    print(json.dumps(run(args), indent=2))
