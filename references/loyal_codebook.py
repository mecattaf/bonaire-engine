"""Read-only statistics on the original v2 expert codebook. No model outputs."""
import argparse
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from engines.loyal.plan import EXPERTS, LAYERS, REVISION, SLOT
from engines.loyal.prepare import ASSETS, PLANES, SUMS, shard, step_lut, streams, verify


# A quartet is an integer 0..80 in low-digit-first order. The top-level
# index is 81 * ratio_code + quartet. Keep every stored code, even when
# an all-zero quartet makes the step irrelevant to its decoded value.
DIGITS = (np.arange(243)[:, None] // (1, 3, 9, 27, 81) % 3).astype("u1")
RATIOS = (np.arange(256)[:, None] >> (0, 2, 4, 6) & 3).astype("u1")
PATTERNS = DIGITS[:81, :4].astype("i2") - 1
USED = np.count_nonzero(PATTERNS, axis=1)
GROUPS = 4096 * 5  # scale blocks per chunk, divisible by the five-trit stride


def entropy(hist):
    x = hist[hist > 0] / hist.sum()
    return float(-np.sum(x * np.log2(x)))


def steps(meta):
    levels = np.asarray(meta["levels"], dtype="<f4")
    factors = np.clip(1 + levels[:, None] / np.sqrt(np.maximum(1, USED).astype("<f4")), .125, 2)
    oracle = step_lut(levels)
    if (sha256(oracle.tobytes()).hexdigest() != ASSETS["steps.f32"]
            or not np.array_equal(oracle, factors[:, :, None] * PATTERNS)):
        raise ValueError("step formula differs from authenticated LUT")
    return factors.astype("f8")


def rotation(meta):
    parts = {}
    for width in (512, 2048):
        signs = np.asarray(meta["signs"][str(width)], dtype="<f4")
        if (signs.shape != (width,) or not np.all(np.abs(signs) == 1)
                or sha256(signs.tobytes()).hexdigest() != ASSETS[f"signs-{width}.f32"]):
            raise ValueError("bad signs")
        parts[width] = int(np.sum(signs < 0))
    h = np.ones((1, 1))
    for _ in range(9):
        h = np.block([[h, h], [h, -h]])
    if not np.array_equal(h.T @ h, np.eye(512) * 512):
        raise ValueError("non-orthogonal Hadamard matrix")
    return dict(block=512, order="signs then normalized Hadamard",
                minus_signs_by_width=parts, gram_equals_512I=True,
                fp32_coefficient_norm_squared=512 * float(np.float32(512 ** -.5)) ** 2)


class Counts:
    def __init__(self):
        self.count = np.zeros(324, "i8")
        self.mass = np.zeros(324, "f8")
        self.scales = np.zeros(65536, "i8")
        self.zero_counts = np.zeros(257, "i8")
        self.fitted_energy = 0.
        self.bytes = np.zeros(3, "i8")

    def add(self, other):
        self.count += other.count
        self.mass += other.mass
        self.scales += other.scales
        self.zero_counts += other.zero_counts
        self.fitted_energy += other.fitted_energy
        self.bytes += other.bytes

    def scan(self, planes, factors):
        self.bytes += [size for _, _, size in planes]
        trits, half, ratios = [np.frombuffer(buf, dtype="u1", count=size, offset=off)
                               for buf, off, size in planes]
        scale = half.view("<f2")
        if not np.isfinite(scale).all() or np.any(scale < 0) or trits.max() >= 243:
            raise ValueError("invalid trit byte or scale")
        self.scales += np.bincount(half.view("<u2"), minlength=65536)
        used = np.tile(USED, 4)
        moments = used * factors.ravel()
        for start in range(0, len(scale), GROUPS):
            stop = min(start + GROUPS, len(scale))
            n = (stop - start) * 256
            a = trits[start * 256 // 5:(stop * 256 + 4) // 5]
            digits = DIGITS[a].reshape(-1)[:n].reshape(-1, 4)
            quartet = digits[:, 0] + 3 * digits[:, 1] + 9 * digits[:, 2] + 27 * digits[:, 3]
            codes = RATIOS[ratios[start * 16:stop * 16]].reshape(-1)
            key = codes.astype("i2") * 81 + quartet
            square = scale[start:stop].astype("f8") ** 2
            self.count += np.bincount(key, minlength=324)
            self.mass += np.bincount(key, weights=np.repeat(square, 64), minlength=324)
            # Projection energy of the closest scalar multiple of the
            # original trits for each 256 entries. No fitted weights made.
            numerator = moments[key].reshape(-1, 64).sum(axis=1)
            denominator = used[key].reshape(-1, 64).sum(axis=1)
            self.zero_counts += np.bincount(256 - denominator, minlength=257)
            self.fitted_energy += float(np.sum(square * numerator**2 / np.maximum(denominator, 1)))

    def report(self, factors, full=False):
        count = self.count.reshape(4, 81)
        mass = self.mass.reshape(4, 81)
        weights = int(count.sum()) * 4
        if weights != self.scales.sum() * 256 or weights != self.bytes[2] * 16:
            raise ValueError("inconsistent group counts")
        letters = np.array([int((count.sum(axis=0) * (PATTERNS == i).sum(axis=1)).sum())
                            for i in (-1, 0, 1)])
        by_code = count.sum(axis=1)
        if (self.zero_counts.sum() != self.scales.sum()
                or np.dot(np.arange(257), self.zero_counts) != letters[1]):
            raise ValueError("inconsistent block sparsity")
        usage = np.array([count[:, USED == k].sum(axis=1) for k in range(5)])
        energy = float(np.sum(mass * USED * factors**2))
        residual = float(np.sum(mass * USED * (factors - 1)**2))
        unit = float(np.sum(mass * USED))
        cosine = float(np.sum(mass * USED * factors) / np.sqrt(energy * unit))
        quantiles = np.array([0, .01, .5, .99, 1.])
        ranked = np.searchsorted(self.scales.cumsum(), quantiles * (self.scales.sum() - 1),
                                 side="right").astype("<u2").view("<f2")
        result = dict(entries=weights, payload_bytes=self.bytes.tolist(),
                      bits_per_entry=float(self.bytes.sum() * 8 / weights),
                      trits=letters.tolist(), zeros=float(letters[1] / weights),
                      blocks_by_zero_count={str(i): int(self.zero_counts[i])
                                            for i in np.flatnonzero(self.zero_counts)},
                      ratio_counts=by_code.tolist(), used_by_code=usage.tolist(),
                      scales=int(self.scales.sum()), scale_zero=int(self.scales[0]),
                      scale_p0_p1_p50_p99_p100=ranked.tolist(),
                      trit_entropy_bits=entropy(letters), ratio_entropy_bits=entropy(by_code),
                      quartet_with_code_entropy_bits=entropy(self.count),
                      scale_entropy_bits=entropy(self.scales), occupied_quartet_codes=int((count > 0).sum()),
                      published_energy=energy, unit_step_energy=unit,
                      unit_step_error_energy=residual, unit_step_error_fraction=residual / energy,
                      unit_step_relative_l2=float(np.sqrt(residual / energy)), unit_step_cosine=cosine,
                      best_one_scale_error_fraction=1 - self.fitted_energy / energy)
        if full:
            result["joint_ratio_quartet_counts"] = count.tolist()
            result["joint_ratio_quartet_sum_scale_squared"] = mass.tolist()
        return result


def run(source):
    checked = verify(source)
    meta = json.loads((source / "pack.json").read_text())
    factors = steps(meta)
    rotations = rotation(meta)
    totals = Counts()
    by_proj = {name: Counts() for name in PLANES}
    layers = []
    with ExitStack() as stack:
        pairs = [(shard(stack, source / f"experts-{i:05}-of-00004.safetensors"),
                  shard(stack, source / f"expert-steps-{i:05}-of-00004.safetensors"))
                 for i in range(1, 5)]
        for layer in range(LAYERS):
            combined = Counts()
            for proj in PLANES:
                part = Counts()
                for pair in pairs:
                    part.scan(streams(pair, layer, proj), factors)
                combined.add(part)
                by_proj[proj].add(part)
            totals.add(combined)
            layers.append(combined.report(factors))
            print(layer, layers[-1]["unit_step_error_fraction"], flush=True)
    total = totals.report(factors, full=True)
    if total["entries"] != EXPERTS * LAYERS * sum(r * c for r, c, *_ in PLANES.values()):
        raise ValueError("unexpected expert weight count")
    return dict(scope="Pinned raw v2 routed experts, no model changes or inference",
                revision=REVISION, sums_sha256=SUMS, verified_files=checked,
                unpack_sha256=sha256((source / "unpack.py").read_bytes()).hexdigest(),
                console_qualified=False, payload_order=["trits", "fp16_scales", "ratio"],
                trit_order=[-1, 0, 1], levels=meta["levels"], rotation=rotations,
                factors_by_code_and_used=factors[:, [int(np.flatnonzero(USED == k)[0])
                                                    for k in range(5)]].tolist(),
                shard_files_bytes=sum((source / f"{stem}-{i:05}-of-00004.safetensors").stat().st_size
                                      for stem in ("experts", "expert-steps") for i in range(1, 5)),
                aligned_bank_bytes=EXPERTS * LAYERS * SLOT, total=total,
                projections={p: v.report(factors) for p, v in by_proj.items()}, layers=layers)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = run(args.source)
    with args.output.open("x") as f:
        json.dump(result, f, indent=2, allow_nan=False)
        f.write("\n")
