"""NumPy projections for LoyalAI/Pack-of-Pups v2 (Apache-2.0).

Reference formulas from pack.json and unpack.py at
0fd0bfd5114e9bb85a1423a2908c6eac22ccdc66. Only one routed expert or a
contiguous slice of its rows is evaluated. This checks projection error,
without certifying logits, model quality, device execution or speed.
"""
from functools import lru_cache

import numpy as np


LEVELS = (-0.478715181350708, -0.10835796594619751,
          0.3102559745311737, 0.83894282579422)


def _flat(value, dtype):
    if isinstance(value, np.ndarray):
        if value.dtype != np.dtype(dtype):
            raise ValueError(f'expected {dtype}, got {value.dtype}')
        return value.reshape(-1)
    return np.frombuffer(value, dtype=dtype)


def _bf16(values):
    """Round finite FP32 to nearest BF16, ties to even, represented as FP32."""
    bits = values.view(np.uint32)
    rounded = bits + 0x7fff + ((bits >> 16) & 1)
    return (rounded & 0xffff0000).view(np.float32)


@lru_cache(maxsize=1)
def _rotation():
    h = np.ones((1, 1), dtype=np.float64)
    for _ in range(9):
        h = np.block([[h, h], [h, -h]])
    return (h / np.sqrt(512)).astype(np.float32)


def _donor_weights(trits, scale, ratio, signs, phase, levels):
    """Follow unpack.py through the dense weight-side rotation in FP32."""
    cols = signs.size
    digits = []
    for _ in range(5):
        trits, digit = np.divmod(trits, 3)
        digits.append(digit)
    q = np.stack(digits, axis=1).reshape(-1)[phase:phase + 256 * scale.size]
    q = q.astype(np.float32).reshape(-1, 4) - 1
    codes = np.stack([(ratio >> i) & 3 for i in (0, 2, 4, 6)], axis=1).reshape(-1)
    used = np.maximum(1, np.count_nonzero(q, axis=1)).astype(np.float32)
    steps = np.clip(1 + levels[codes] / np.sqrt(used), 0.125, 2)
    w = q * (scale[:, None] * steps.reshape(-1, 64)).reshape(-1, 1)
    signed = w.reshape(-1, cols) * signs
    return (signed.reshape(-1, 512) @ _rotation()).reshape(-1, cols)


def rotate_input(x, signs):
    """Apply 512-wide normalized butterflies, then the input-width signs."""
    x = np.asarray(x, dtype=np.float32)
    signs = np.asarray(signs)
    if x.ndim != 1 or x.size not in (512, 2048) or not np.isfinite(x).all():
        raise ValueError('expected a finite input of width 512 or 2048')
    if signs.shape != x.shape or not np.isin(signs, (-1, 1)).all():
        raise ValueError('expected one +/-1 sign per input')
    y = x.copy()
    for stage in range(9):
        pair = y.reshape(-1, 2, 1 << stage)
        a = pair[:, 0].copy()
        pair[:, 0] += pair[:, 1]
        pair[:, 1] = a - pair[:, 1]
    y *= np.float32(1 / np.sqrt(512))
    return y * signs.astype(np.float32)


def _fast_projection(trits, scale, ratio, rotated, phase, levels):
    """Independent byte lookup and quartet dots in the published basis."""
    table = np.arange(243)[:, None] // (1, 3, 9, 27, 81) % 3 - 1
    digits = table.astype(np.int8)[trits].reshape(-1)
    q = digits[phase:phase + 256 * scale.size].reshape(-1, 4)
    code_table = np.arange(256)[:, None] // (1, 4, 16, 64) % 4
    code = code_table[ratio].reshape(-1)
    roots = np.sqrt(np.array([1, 1, 2, 3, 4], dtype=np.float32))
    factors = np.clip(1 + levels[:, None] / roots, 0.125, 2)
    step = factors[code, (q * q).sum(axis=1)]
    dots = (q.reshape(-1, rotated.size) * rotated).reshape(-1, 4).sum(axis=1)
    blocks = (dots * step).reshape(-1, 64).sum(axis=1) * scale
    return blocks.reshape(-1, rotated.size // 256).sum(axis=1)


def projections(trits, scale, ratio, signs, x, *, phase=0, levels=LEVELS):
    """Return fast, fp32 and bf16 projections for native row slices.

    The first byte starts at floor(first_weight / 5) within this shard,
    phase is first_weight % 5. Include both partial endpoint bytes. Scale
    and ratio slices start at first_weight / 256 and / 16 respectively.
    FP16 scales and uint8 streams may be bytes or arrays. BF16 rounds
    the donor weights after rotation. All three dot products use FP32.
    """
    rotated = rotate_input(x, signs)
    x = np.asarray(x, dtype=np.float32)
    signs = np.asarray(signs, dtype=np.float32)
    levels = np.asarray(levels, dtype=np.float32)
    if levels.shape != (4,) or not np.isfinite(levels).all():
        raise ValueError('expected four finite step levels')
    if not isinstance(phase, (int, np.integer)) or not 0 <= phase < 5:
        raise ValueError('invalid trit phase')
    phase = int(phase)
    trits = _flat(trits, 'u1')
    scale = _flat(scale, '<f2').astype(np.float32)
    ratio = _flat(ratio, 'u1')
    rows, remainder = divmod(256 * scale.size, x.size)
    if remainder or not 1 <= rows <= (2048 if x.size == 512 else 1024):
        raise ValueError('expected complete rows of a single routed expert')
    if trits.size != (phase + scale.size * 256 + 4) // 5 or ratio.size != scale.size * 16:
        raise ValueError('inconsistent packed expert lengths')
    if np.any(trits >= 243) or not np.isfinite(scale).all():
        raise ValueError('invalid packed byte or nonfinite scale')
    with np.errstate(over='raise', invalid='raise'):
        fast = _fast_projection(trits, scale, ratio, rotated, phase, levels)
        w = _donor_weights(trits, scale, ratio, signs, phase, levels)
        return dict(fast=fast, fp32=w @ x, bf16=_bf16(w) @ x)


def error_metrics(actual, reference):
    """Measure projection error in FP64. An undefined cosine is JSON null."""
    a = np.asarray(actual, dtype=np.float64)
    b = np.asarray(reference, dtype=np.float64)
    if a.shape != b.shape or a.ndim != 1 or not a.size or not np.isfinite([a, b]).all():
        raise ValueError('expected two finite vectors with the same nonzero length')
    err = a - b
    nmse = float(err @ err) / max(float(b @ b), 1e-30)
    denominator = np.linalg.norm(a) * np.linalg.norm(b)
    return dict(max_abs=float(np.max(np.abs(err))),
                rmse=float(np.sqrt(np.mean(err * err))),
                relative_l2=float(np.sqrt(nmse)), nmse=nmse,
                cosine=float((a @ b) / denominator) if denominator else None)


def compare(trits, scale, ratio, signs, x, *, phase=0, levels=LEVELS):
    out = projections(trits, scale, ratio, signs, x, phase=phase, levels=levels)
    return dict(rows=out['fast'].size, cols=len(x),
                fast_vs_fp32=error_metrics(out['fast'], out['fp32']),
                fast_vs_bf16=error_metrics(out['fast'], out['bf16']))
