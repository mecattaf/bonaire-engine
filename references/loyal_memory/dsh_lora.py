# SPDX-License-Identifier: GPL-3.0-only
"""Audit the one pinned public dsh LoRA, offline. No model or hub client."""
import hashlib
import json
import math
from pathlib import Path
import struct

EVIDENCE = Path(__file__).resolve().parents[2] / "qualification/evidence/2026-12-21/loyal"
REVISION = "b9620df2d09738fbf84b5a641cfa7086c59bf2d1"
CONFIG = "d6bcb292250204a51ed592cb3f23d650bf7e744bf414cc3bae802169d58865e5"
WEIGHTS = "919c6168ec4a209092a9495306631eb0748d5fade7273a4ceee2a0498534a287"
HEADER, SIZE = 11936, 27537056
PREFIX = "base_model.model.model.language_model.layers."
DIMS = {"k": (2048, 512), "o": (4096, 2048), "q": (2048, 8192), "v": (2048, 512)}


def checked(path, size, digest):
    if path.is_symlink() or not path.is_file() or path.stat().st_size != size:
        raise ValueError(f"invalid {path.name}")
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError(f"checksum of {path.name}")
    return raw


def layout():
    # The C++ map uses string order, including layer 3 between 27 and 31.
    shapes = {}
    for layer in range(3, 40, 4):
        for kind, (inputs, outputs) in DIMS.items():
            name = f"{PREFIX}{layer}.self_attn.{kind}_proj"
            shapes[name + ".lora_A.weight"] = [32, inputs]
            shapes[name + ".lora_B.weight"] = [outputs, 32]
    result = {}
    pos = 0
    for name in sorted(shapes):
        end = pos + 4 * math.prod(shapes[name])
        result[name] = dict(dtype="F32", shape=shapes[name], data_offsets=[pos, end])
        pos = end
    return result


def parse(header):
    doc = json.loads(header)
    if doc.pop("__metadata__", None) != {"format": "pt"} or doc != layout():
        raise ValueError("unexpected adapter layout")
    return doc


def energy(a, b):
    """Frobenius norm squared of 2 BA via rank-space Gram matrices."""
    return float(4 * ((a @ a.T) * (b.T @ b)).sum())


def audit(root):
    import numpy as np
    config = json.loads(checked(root / "adapter_config.json", 1149, CONFIG))
    raw = checked(root / "adapter_model.safetensors", SIZE, WEIGHTS)
    if struct.unpack_from("<Q", raw)[0] + 8 != HEADER:
        raise ValueError("unexpected header size")
    info = parse(raw[8:HEADER])
    pair = json.loads((EVIDENCE / "pair/all.json").read_bytes())["detail"]

    def matrix(name):
        item = info[name]
        lo, hi = item["data_offsets"]
        x = np.frombuffer(raw, "<f4", (hi-lo)//4, HEADER+lo).reshape(item["shape"])
        if not np.isfinite(x).all():
            raise ValueError("nonfinite projection")
        return x.astype(np.float64)

    groups = {}
    for kind in DIMS:
        delta = base = gate = 0.0
        for layer in range(3, 40, 4):
            stem = f"{PREFIX}{layer}.self_attn.{kind}_proj"
            a, b = [matrix(stem + f".lora_{side}.weight") for side in "AB"]
            tensor = pair[stem.removeprefix("base_model.model.") + ".weight"]
            if tensor["group"] != "u8" or tensor["entries"] != b.shape[0]*a.shape[1]:
                raise ValueError("unmatched Loyal projection")
            base += tensor["decoded_energy"]
            delta += energy(a, b)
            if kind == "q":
                gate += energy(a, b.reshape(16, 512, 32)[:, 256:].reshape(-1, 32))
        groups[kind] = dict(delta_over_loyal_l2=round(math.sqrt(delta/base), 10))
        if kind == "q":
            groups[kind]["gate_fraction_squared"] = round(gate/delta, 10)

    return dict(revision=REVISION, weights_sha256=WEIGHTS, config_sha256=CONFIG,
                base=config["base_model_name_or_path"], rank=config["r"],
                alpha=config["lora_alpha"], tensors=len(info), dtype="F32",
                bytes=SIZE, scalars=(SIZE-HEADER)//4, groups=groups,
                console_qualified=False)


if __name__ == "__main__":
    import sys
    print(json.dumps(audit(Path(sys.argv[1])), indent=2))
