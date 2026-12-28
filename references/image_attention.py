# SPDX-License-Identifier: GPL-3.0-only
"""Compare causal GPU tiles with CPU softmax including a seeded 16K endpoint."""

import argparse
import json
from pathlib import Path
import numpy as np
from engines.common.image_decode import LIMIT
from references.loyal_gpu.device import Device


def check(d, model, rng, first, b):
    v = model == "vision"
    heads, groups, size = (40, 8, 64) if v else (16, 4, 128)
    n = first + b
    tiles = (n + 63) // 64
    q = rng.normal(size=(b, heads, size)).astype("<f4")
    k = rng.normal(size=(n, groups, size)).astype("<f2")
    value = rng.normal(size=(n, groups, size)).astype("<f2")
    key = (model, first, b)

    def ptr(name, data):
        return d.buffer((key, name), data.nbytes, data)

    x = ptr("q", q)
    y = ptr("k", k)
    z = ptr("v", value)
    p = d.buffer((key, "part"), b * heads * tiles * (size + 2) * 4)
    out = d.buffer((key, "out"), q.nbytes)
    if v:
        d.launch("vision_part", b * groups * tiles, x, y, z, p, first, tiles)
        d.launch("vision_merge", b * heads, p, out, first, tiles)
    else:
        s = d.buffer((key, "scores"), b * heads * n * 4)
        d.launch("doc_score", b * heads * n, x, y, s, n)
        d.launch("doc_part", b * heads * tiles, s, z, p, first, n)
        d.launch("doc_merge", b * heads, p, out, first, n)
    actual = d.read((key, "out")).reshape(q.shape)
    ref = np.zeros(q.shape, dtype=np.float64)
    for group in range(groups):
        segment = slice(group * (heads // groups), (group + 1) * (heads // groups))
        scores = q[:, segment].astype(np.float64) @ k[:, group].astype(np.float64).T / size
        for row in range(b):
            scores[row, :, first + row + 1 :] = -np.inf
        prob = np.exp(scores - scores.max(axis=2, keepdims=True))
        ref[:, segment] = (prob / prob.sum(axis=2, keepdims=True)) @ value[:, group].astype(
            np.float64
        )
    err = float(np.abs(ref - actual).max())
    if not err < 2e-5:
        raise ValueError((model, first, b, err))
    return dict(model=model, first=first, count=b, max_abs=err)


def run(doc, vision):
    rng = np.random.default_rng(20261228)
    rows = []
    for model, path in (("vision", vision), ("docling", doc)):
        d = Device(path, None)
        try:
            d.load(model, model + ".cl")
            for first, b in ((0, 1), (0, 8), (63, 8), (126, 3), (LIMIT - 8, 8)):
                rows.append(check(d, model, rng, first, b))
        finally:
            d.close()
    print(json.dumps(dict(console_qualified=False, seed=20261228, cases=rows), indent=2))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("doc", type=Path)
    p.add_argument("vision", type=Path)
    args = p.parse_args()
    run(args.doc, args.vision)
