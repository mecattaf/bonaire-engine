"""Bounded read-only probe of precision at published expert decision boundaries."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import numpy as np

from engines.loyal.prepare import verify, REVISION
from references.loyal_pair.compare import SHARDS, INDEX, QWEN, digest, require, TensorFile
from references.loyal_pair.assignments import windows, slice_bf16, transform, decode


def batches(a):
    path = a.original / "model.safetensors.index.json"
    require(digest(path) == INDEX and verify(a.source) == 149, "unverified inputs")
    index = json.loads(path.read_bytes())["weight_map"]
    p = json.loads((a.source / "pack.json").read_bytes())
    main = [TensorFile(a.source/name) for name in p["files"] if name.startswith("experts-")]
    extra = [TensorFile(a.source/name) for name in p["files"] if name.startswith("expert-steps-")]
    require(len(main) == len(extra) == 4, "expected four expert parts")
    by_file = defaultdict(list)
    for name in p["expert_shapes"]:
        if not name.startswith("model.language_model.layers.0."):
            by_file[index[name]].append(name)
    for file, names in sorted(by_file.items()):
        proof = json.loads((a.receipts/(file+".json")).read_bytes())
        require(proof["qwen_sha256"] == SHARDS[file] and proof["loyal"] == REVISION, "unverified file")
        path = a.original/file
        st = path.stat()
        require(not path.is_symlink() and not (st.st_mode & 0o222)
                and set(names) <= proof["tensors"].keys(), "read-only verified original required")
        shard = TensorFile(path)
        for name in names:
            orig = shard.get(name, "BF16")
            _, n, w = orig.shape
            signs = np.array(p["signs"][str(w)])
            for part, (weights, ratio) in enumerate(zip(main, extra, strict=True)):
                raw = weights.get(name+".trits")
                half = weights.get(name+".scale")
                codes = ratio.get(name+".ratio").reshape(-1)
                for local, j in zip((0, 21, 42, 63), windows(n, 64), strict=True):
                    x = slice_bf16(path, shard, orig[64*part+local, j:j+64])
                    off = (local*n+j)*w
                    t = decode(raw, off, 64*w).reshape(-1, 256)
                    scale = half[local*n+j:local*n+j+64].astype(np.float64).ravel()
                    packed = codes[off//16:(off+64*w)//16]
                    code = ((packed[:, None] >> np.arange(0, 8, 2)) & 3).reshape(-1, 64)
                    yield name, x, signs, t, scale, code
        end = path.stat()
        require((st.st_ino, st.st_size, st.st_ctime_ns) == (end.st_ino, end.st_size, end.st_ctime_ns),
                "source changed during measurement")

CUTS = np.array([[0, 0, 0], [-.375, .075, .675], [-.225, .075, .525],
                 [-.225, .075, .375], [-.225, .075, .375]])


def ratio_grid(y, nz, scale, code):
    """Use y's arithmetic precision for sums, decisions, and cut points."""
    f = y.dtype.type
    count = nz.reshape(-1, 64, 4).sum(axis=2)
    unit = (y*nz).reshape(-1, 64, 4).sum(axis=2)
    mean = unit.sum(axis=1, keepdims=True)/f(172)
    offset = unit/np.maximum(count, 1).astype(f)-mean
    obs = f(1.02)*offset/scale[:, None].astype(f)
    residual = obs[:, :, None]-CUTS.astype(f)[count]
    predicted = (residual > 0).sum(axis=2)
    predicted[count == 0] = 1
    errors = code != predicted
    distance = np.min(abs(residual), axis=2)
    return predicted, errors, distance


def bounds(y, nz):
    lo = np.where(nz, y, np.inf).min(axis=1)
    hi = np.where(nz, -np.inf, y).max(axis=1)
    return lo, hi


def transform32(x, signs):
    y = x.astype("f4").reshape(-1, 512)
    for i in range(9):
        pair = y.reshape(-1, 2, 1 << i)
        a = pair[:, 0].copy()
        pair[:, 0] += pair[:, 1]
        pair[:, 1] = a - pair[:, 1]
    return y.reshape(x.shape)*signs.astype("f4")/np.sqrt(np.float32(512))


def stats(x, signs, t, scale, code):
    nz = t != 0
    require(np.all(nz.sum(axis=1) == 172), "unexpected support")
    require(np.isfinite(scale).all() and (scale > 0).all(), "invalid scale")
    signed = transform(x, signs).reshape(-1, 256)
    y = abs(signed)
    require(np.isfinite(y).all(), "nonfinite projection")
    # Same nine unnormalized butterflies. Keep the final normalization in
    # FP32 too. The assignments helper promotes just this step to FP64.
    y32 = abs(transform32(x, signs)).reshape(-1, 256)
    lo, hi = bounds(y, nz)
    lo32, hi32 = bounds(y32, nz)
    inv = lo < hi
    tie = lo == hi
    n = np.count_nonzero
    c = Counter(blocks=len(y), quartets=code.size, strict=int(n(lo > hi)),
                tied=int(n(tie)), inverted=int(n(inv)), inverted_fp32=int(n(lo32 < hi32)),
                inversion_status_changes=int(n(inv != (lo32 < hi32))),
                fp32_new_ties=int(n((lo32 == hi32) & ~tie)),
                fp32_ties_split=int(n((lo32 != hi32) & tie)))
    pred, err, dist = ratio_grid(y, nz, scale, code)
    pred32, err32, dist32 = ratio_grid(y32, nz, scale, code)
    c.update(grid_errors=int(n(err)), grid_errors_inverted=int(n(err & inv[:, None])),
             grid_errors_away=int(n(err & (dist > 1e-5))),
             grid_errors_fp32=int(n(err32)), grid_errors_away_fp32=int(n(err32 & (dist32 > 1e-5))),
             fixed_fp32=int(n(err & ~err32)), new_fp32=int(n(~err & err32)),
             changed_predictions=int(n(pred != pred32)))

    # For finite positive numbers this is BF16 round-to-nearest-even.
    def bf16(v):
        b = v.astype("<f4").view("<u4")
        return (b + 32767 + ((b >> 16) & 1)) >> 16

    for key, rounded in (("fp16", lambda v: v.astype("<f2")), ("bf16", bf16)):
        same = rounded(lo) == rounded(hi)
        c[key+"_shared_bin"] = int(n(same))
        c[key+"_inverted_shared_bin"] = int(n(inv & same))
    c.update(inverted_lo_earlier=0, inverted_same_quartet=0, one_swap_suffices=0,
             inverted_opposite_sign=0, inverted_same_code=0, inverted_supports_smaller_code=0,
             inverted_supports_larger_code=0)
    if inv.any():
        kept = np.where(nz[inv], y[inv], np.inf)
        dropped = np.where(~nz[inv], y[inv], -np.inf)
        l = kept.argmin(axis=1)
        h = dropped.argmax(axis=1)
        r = np.arange(len(l))
        # Count how often removing both offending extrema restores order
        # on the remaining 254 entries. No model or code is changed.
        kept[r, l] = np.inf
        dropped[r, h] = -np.inf
        lc, hc = code[inv][r, l//4], code[inv][r, h//4]
        c.update(inverted_lo_earlier=int(n(l < h)), inverted_same_quartet=int(n(l//4 == h//4)),
                 one_swap_suffices=int(n(kept.min(axis=1) >= dropped.max(axis=1))),
                 inverted_same_code=int(n(lc == hc)),
                 inverted_supports_smaller_code=int(n(lc < hc)),
                 inverted_supports_larger_code=int(n(lc > hc)))
        signed = signed[inv]
        c["inverted_opposite_sign"] = int(n(signed[r, l]*signed[r, h] < 0))
    return c, (hi[inv]-lo[inv])/lo[inv], dist[err]


def distribution(parts):
    data = np.concatenate(parts)
    if not len(data):
        return None
    return dict(zip(("min", "p25", "median", "p75", "p99", "max"),
                    np.quantile(data, [0, .25, .5, .75, .99, 1]).tolist(), strict=True))


def experiment(a):
    total = Counter()
    layers = defaultdict(Counter)
    projections = defaultdict(Counter)
    gap, misses = [], []
    for name, *batch in batches(a):
        layer = int(name.split(".")[3])
        counts, rel, near = stats(*batch)
        total.update(counts)
        layers[layer].update(counts)
        projections[name.split(".")[-1]].update(counts)
        gap.append(rel)
        misses.append(near)
    require(set(layers) == set(range(1, 40)) and
            all(c["blocks"] == 10240 for c in layers.values()), "incomplete sample")
    return dict(scope="Post hoc precision diagnostics on the published assignments windows. "
                      "No weight changes or inference. Layers are zero-based.",
                qwen=QWEN, loyal=REVISION, numpy=np.__version__, console_qualified=False,
                total=total, projections=projections,
                relative_inversion_gap=distribution(gap), ratio_cut_distance_at_errors=distribution(misses),
                layers={i: layers[i] for i in sorted(layers)})


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("original", "source", "receipts", "out"):
        p.add_argument(key, type=Path)
    opt = p.parse_args()
    data = experiment(opt)
    with opt.out.open("x") as f:
        json.dump(data, f, indent=2, allow_nan=False)
        f.write("\n")
