"""One group per token. Run only a matching Strix lab module through HIP."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from tools.compile.lab_hip import Hip


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def synthetic():
    rng = np.random.default_rng(42)
    yield np.zeros(256, dtype=np.float32)
    yield np.linspace(-100, 100, 256, dtype=np.float32)
    yield np.tile(np.array([0., -0., 1e-45, -1e-45], dtype=np.float32), 64)
    huge = np.finfo(np.float32).max
    extreme = np.full(256, -huge, dtype=np.float32)
    extreme[255] = huge
    yield extreme
    for _ in range(64):
        yield rng.standard_normal(256).astype(np.float32)
        yield rng.integers(-16, 16, 256).astype(np.float32)
    for invalid in [np.nan, np.inf, -np.inf]:
        for pos in [0, 63, 64, 128, 255]:
            x = np.arange(256, dtype=np.float32)
            x[pos] = invalid
            yield x


def check(hip, x):
    ids = np.full(8, 999, dtype=np.uint32)
    weights = np.full(8, np.nan, dtype=np.float32)
    valid = np.array([3], dtype=np.uint32)
    arrays = [ids, weights, valid]
    buffers = list(map(hip.buffer, arrays))
    hip.launch('loyal_router', 1, 256, [hip.buffer(x), *buffers])
    for buf, out in zip(buffers, arrays):
        hip.read(buf, out)
    if not np.isfinite(x).all():
        if valid[0] or np.any(ids != 0xffffffff) or np.any(weights != 0):
            raise ValueError('nonfinite route admitted')
        return None
    ref = x.astype(np.float64)
    top = np.argsort(-ref, kind='stable')[:8]
    if valid[0] != 1 or not np.array_equal(ids, top):
        raise ValueError(f'wrong top eight {ids} vs {top}')
    probs = np.exp(ref[top] - ref[top[0]])
    err = float(np.max(np.abs(weights - probs / probs.sum())))
    if not err <= 5e-7 or (weights < 0).any() or abs(float(weights.sum()) - 1) > 5e-7:
        raise ValueError(f'wrong weights {weights} error {err}')
    return err


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('lab', type=Path)
    parser.add_argument('--logits', type=Path)
    args = parser.parse_args()
    manifest = args.lab / 'manifest.json'
    meta = json.loads(manifest.read_text())
    module = args.lab / 'kernels.hsaco'
    if (meta['target'] != 'gfx1151' or meta['wavefront_size'] != 64 or
            meta['source_sha256'] != digest(HERE / 'router.cl') or
            meta['module_sha256'] != digest(module)):
        raise ValueError('expected matching Strix module')
    hip = Hip()
    try:
        hip.load(module)
        tests = [check(hip, x) for x in synthetic()]
        real = []
        if args.logits:
            rows = np.load(args.logits, allow_pickle=False)
            if rows.dtype != np.float32 or rows.shape != (40, 256) or not np.isfinite(rows).all():
                raise ValueError('expected 40 finite FP32 router rows')
            real = [check(hip, np.ascontiguousarray(x)) for x in rows]
        print(json.dumps(dict(device=hip.name, lab_manifest_sha256=digest(manifest),
                              check_sha256=digest(Path(__file__)), console_qualified=False,
                              synthetic_valid=len(tests)-tests.count(None), rejected=tests.count(None),
                              synthetic_max_abs=max(e for e in tests if e is not None),
                              real_layers=len(real), real_max_abs=max(real, default=None),
                              logits_sha256=digest(args.logits) if args.logits else None,
                              exact_ordered_ids=True, reference='stable FP64 sort and softmax'), indent=2))
    finally:
        hip.close()


if __name__ == '__main__':
    main()
