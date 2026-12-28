# SPDX-License-Identifier: GPL-3.0-only
"""Cold-start experiment for an immutable, local main or draft package.

One trusted SHA-256 per catalog. Each dense tensor or expert record is
authenticated on demand, before first use. The two large embedding tables
use clipped, file-aligned 16 KiB extents. No trusted external offsets.
"""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import stat

from engines.qwen4 import pack

LOOKUPS = ("per_layer_token_embd.weight", "token_embd.weight")
LEAF = 16384
BATCH = 256
# Digests are recorded only after reproducing the canonical package SHA-256.
ROOTS = {
    "main": "7114db83267918be320f19082ddd9efa12df5fccb2530e82660ef5ada037d674",
    "draft": "29698f7be056d76b253efddd81c6d3e08de1fcf2e85558dcb38babbaeaef6516",
}


def layout_from(fd, kind):
    pack.require_regular_local(fd)
    pin = pack.PINS[kind]
    info = os.fstat(fd)
    if not stat.S_ISREG(info.st_mode):
        raise ValueError("expected immutable model file")
    if pack.read(fd, 0, len(pack.MAGIC)) != pack.MAGIC:
        raise ValueError("model magic")
    layout = pack.Layout(pack.read(fd, len(pack.MAGIC), pin.header_bytes), pin)
    if info.st_size != layout.size:
        raise ValueError("bad model size")
    if layout.pad and any(pack.read(fd, layout.bank - layout.pad, layout.pad)):
        raise ValueError("alignment fill")
    return layout


def pages(start, length):
    return (start % LEAF + length + LEAF - 1) // LEAF


def build(fd, kind):
    """Single sequential offline preparation pass, independent from inference."""
    layout = layout_from(fd, kind)
    h = sha256()
    catalog = bytearray()
    cursor = 0

    def take(offset, length):
        nonlocal cursor
        if offset != cursor:
            raise ValueError("coverage error")
        buf = pack.read(fd, offset, length)
        cursor += length
        h.update(buf)
        return buf

    take(0, len(pack.MAGIC) + layout.pin.header_bytes)
    for k, start in layout.dense.items():
        n = layout.tensors[k]["bytes"]
        if k not in LOOKUPS:
            digest = sha256()
            for off in range(0, n, pack.CHUNK):
                digest.update(take(start + off, min(n - off, pack.CHUNK)))
            catalog.extend(digest.digest())
            continue
        end = start + n
        while cursor < end:
            base = cursor
            stop = min(end, (cursor // LEAF + BATCH) * LEAF)
            data = memoryview(take(cursor, stop - base))
            while base < stop:
                count = min(stop - base, LEAF - base % LEAF)
                catalog.extend(sha256(data[:count]).digest())
                data = data[count:]
                base += count
    if layout.pad:
        take(cursor, layout.pad)
    for layer in layout.pin.layers:
        for i in range(256):
            catalog.extend(sha256(take(*layout.record(layer, i))).digest())
    if cursor != layout.size or h.hexdigest() != pack.CANONICAL[kind]:
        raise ValueError("canonical model mismatch")
    return bytes(catalog)


class Indexed:
    """Expose the normal layout API with mandatory digest checks on payloads."""

    def __init__(self, fd, kind, catalog):
        layout = layout_from(fd, kind)
        self.model = layout
        self.fd = fd
        self.pin, self.tensors, self.dense, self.stride = (
            layout.pin,
            layout.tensors,
            layout.dense,
            layout.stride,
        )
        self.index = {}
        self.read_bytes = 0
        self.read_calls = 0
        pos = 0
        for k, start in layout.dense.items():
            self.index[k] = pos
            pos += pages(start, layout.tensors[k]["bytes"]) if k in LOOKUPS else 1
        self.records = pos
        expected = 32 * (pos + 256 * len(layout.pin.layers))
        pack.require_regular_local(catalog.fileno())
        if os.fstat(catalog.fileno()).st_size != expected:
            raise ValueError("bad index size")
        data = pack.read(catalog.fileno(), 0, expected)
        if sha256(data).hexdigest() != ROOTS[kind]:
            raise ValueError("untrusted index")
        self.digests = memoryview(data)

    def checked(self, fd, start, n, idx):
        if fd != self.fd:
            raise ValueError("changed package descriptor")
        buf = pack.read(fd, start, n)
        if sha256(buf).digest() != self.digests[32 * idx : 32 * idx + 32]:
            raise ValueError(f"payload digest failed at {start}")
        self.read_bytes += n
        self.read_calls += 1
        return buf

    def record(self, layer, expert):
        return self.model.record(layer, expert)

    def expert(self, fd, layer, expert):
        start, n = self.record(layer, expert)
        idx = self.records + 256 * (layer - self.pin.layers.start) + expert
        return self.checked(fd, start, n, idx)

    def weight(self, fd, key):
        if key in LOOKUPS:
            raise ValueError("lookup requires one row")
        return self.checked(fd, self.dense[key], self.tensors[key]["bytes"], self.index[key])

    def row(self, fd, key, i):
        if key not in LOOKUPS or type(i) is not int or not 0 <= i < self.tensors[key]["dims"][1]:
            raise ValueError("invalid lookup")
        base = self.dense[key]
        n = self.tensors[key]["bytes"]
        size = n // self.tensors[key]["dims"][1]
        start = base + size * i
        end = start + size
        result = bytearray()
        for page in range(start // LEAF, (end - 1) // LEAF + 1):
            p = max(base, page * LEAF)
            stop = min(base + n, (page + 1) * LEAF)
            leaf = self.checked(fd, p, stop - p, self.index[key] + page - base // LEAF)
            result.extend(leaf[max(p, start) - p : min(end, stop) - p])
        if len(result) != size:
            raise ValueError("truncated row")
        return bytes(result)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("kind", choices=pack.PINS)
    ap.add_argument("package", type=Path)
    ap.add_argument("index", type=Path)
    a = ap.parse_args()
    with a.package.open("rb") as f:
        blob = build(f.fileno(), a.kind)
    root = sha256(blob).hexdigest()
    if a.kind in ROOTS and root != ROOTS[a.kind]:
        raise ValueError("index build changed")
    with a.index.open("xb") as f:
        pack.require_regular_local(f.fileno())
        f.write(blob)
    print(
        json.dumps(
            dict(
                kind=a.kind,
                bytes=len(blob),
                sha256=root,
                canonical=pack.CANONICAL[a.kind],
                leaf=LEAF,
            ),
            indent=2,
        )
    )
