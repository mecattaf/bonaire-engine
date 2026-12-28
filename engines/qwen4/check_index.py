# SPDX-License-Identifier: GPL-3.0-only
"""Compare lazy and full admission on real packaged bytes, including seam cases."""

from pathlib import Path
import argparse
import json
from unittest.mock import patch

from engines.qwen4 import pack, integrity


def corrupt_read(call):
    original = pack.read

    def damaged(fd, off, n):
        data = original(fd, off, n)
        return bytes([data[0] ^ 1]) + data[1:]

    with patch.object(pack, "read", damaged):
        try:
            call()
        except ValueError as exc:
            if "payload digest failed" in str(exc):
                return
            raise
    raise AssertionError("modified payload accepted")


def check(path, kind):
    with path.open("rb") as f, Path(str(path) + ".index").open("rb") as c:
        fd = f.fileno()
        idx = integrity.Indexed(fd, kind, c)
        layout = idx.model
        n = 0
        for key in integrity.LOOKUPS:
            if key not in layout.dense:
                continue
            t = layout.tensors[key]
            width = t["bytes"] // t["dims"][1]
            crosses = next(
                i
                for i in range(integrity.LEAF)
                if (layout.dense[key] + width * i) % integrity.LEAF + width > integrity.LEAF
            )
            for i in (0, 1, crosses, t["dims"][1] // 2, t["dims"][1] - 1):
                if idx.row(fd, key, i) != layout.row(fd, key, i):
                    raise AssertionError("row mismatch")
                n += 1
            corrupt_read(lambda: idx.row(fd, key, crosses))
        for layer in layout.pin.layers:
            for e in (0, 127, 255):
                if idx.expert(fd, layer, e) != layout.expert(fd, layer, e):
                    raise AssertionError("expert mismatch")
        first = layout.pin.layers.start
        corrupt_read(lambda: idx.expert(fd, first, 255))
        corrupt_read(lambda: idx.weight(fd, f"blk.{first}.hc_ffn_norm.weight"))
        return dict(
            kind=kind,
            lookups=n,
            records=len(layout.pin.layers) * 3,
            injected_failures_rejected=n // 5 + 2,
            bytes_read=idx.read_bytes,
            calls=idx.read_calls,
        )


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("models", type=Path)
    folder = ap.parse_args().models
    print(json.dumps([check(folder / (k + ".bq4"), k) for k in pack.PINS], indent=2))
