# SPDX-License-Identifier: GPL-3.0-only
"""Local-only lossless layout for the pinned OpenUncensored Qwen4 GGUF pair.

Output contains weights. Never publish it with the source. The immutable
layout is derived solely from the pinned GGUF header, not a second index.
"""

import argparse
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import stat
import tempfile

from packages.gguf_inventory import Header
from engines.common.local_files import require_regular_local

REVISION = "81a0b3d826fcfb27cdc3a04ee91df94218a451d7"
BASENAME = "Qwen4-35B-A3B-Uncensored-Q4_K_M.gguf"
PAGE = 4096
MAGIC = b"BONAIRE-Q4EXP-1\0"
CHUNK = 4 << 20
OPS = ("gate", "up", "down")


@dataclass(frozen=True)
class Pin:
    name: str
    size: int
    header_bytes: int
    header_sha256: str
    sha256: str
    layers: range


PINS = {
    "main": Pin(
        BASENAME,
        36007915296,
        11005216,
        "302c59200793df1ed7b0fb94a93aa65291cb144bf3e33f97d2a3d91b2cbb1c7e",
        "15de1f950864ffa55ab2dcfe1da06addb69cff87e83538afed2165024d329e05",
        range(40),
    ),
    "draft": Pin(
        "mtp-" + BASENAME,
        1288913056,
        10949792,
        "9629eeb815682be63cfc610175859a40b7e43fa5018af60df2369d773f9b7548",
        "81a51bab19ea053589b42350408b6b0d8248fb49ee410c2f8d028791db90a780",
        range(40, 41),
    ),
}


def read(fd, offset, size):
    if offset < 0 or size <= 0 or size > 1 << 29:
        raise ValueError("bad read bounds")
    data = os.pread(fd, size, offset)
    if len(data) != size:
        raise ValueError(f"short read at {offset}")
    return data


def chunks(fd, offset, size):
    for i in range(0, size, CHUNK):
        yield read(fd, offset + i, min(size - i, CHUNK))


class Layout:
    """Canonical source order except expert planes, which move to the end."""

    def __init__(self, header, pin):
        if (
            len(header) != pin.header_bytes
            or hashlib.sha256(header).hexdigest() != pin.header_sha256
        ):
            raise ValueError("wrong GGUF header")
        self.pin = pin
        inv = Header(header).inventory(pin.size)
        self.tensors = {t["name"]: t for t in sorted(inv["tensors"], key=lambda t: t["offset"])}
        self.start = {}
        self.stride = {}
        self.planes = {}
        self.dense = {}
        cursor = len(MAGIC) + len(header)
        original = len(header)
        for k, t in self.tensors.items():
            if original != t["absolute_offset"]:
                raise ValueError("non-contiguous tensor table")
            original += t["bytes"]
            if not k.endswith("_exps.weight"):
                self.dense[k] = cursor
                cursor += t["bytes"]
        if original != pin.size:
            raise ValueError("bad source size")
        self.pad = -cursor % PAGE
        cursor += self.pad
        self.bank = cursor
        for layer in pin.layers:
            self.start[layer] = cursor
            size = 0
            for op in OPS:
                k = f"blk.{layer}.ffn_{op}_exps.weight"
                t = self.tensors[k]
                dims = [512, 2048, 256] if op == "down" else [2048, 512, 256]
                if t["dims"] != dims or t["codec"] not in (
                    ("Q4_K", "Q6_K") if op == "down" else ("Q4_K",)
                ):
                    raise ValueError("unsupported expert layout")
                n = t["bytes"] // 256
                if n % PAGE:
                    raise ValueError("unaligned plane")
                self.planes[k] = (layer, size, n)
                size += n
            self.stride[layer] = size
            cursor += 256 * size
        if set(self.planes) | set(self.dense) != set(self.tensors):
            raise ValueError("unaccounted plane")
        self.size = cursor

    def record(self, layer, expert):
        if layer not in self.start or type(expert) is not int or not 0 <= expert < 256:
            raise ValueError("bad expert address")
        n = self.stride[layer]
        return self.start[layer] + n * expert, n

    def weight(self, fd, key):
        return read(fd, self.dense[key], self.tensors[key]["bytes"])

    def row(self, fd, key, i):
        if key not in ("token_embd.weight", "per_layer_token_embd.weight"):
            raise ValueError("not an embedding")
        t = self.tensors[key]
        if type(i) is not int or not 0 <= i < t["dims"][1]:
            raise ValueError("row outside table")
        n = t["bytes"] // t["dims"][1]
        return read(fd, self.dense[key] + n * i, n)

    def expert(self, fd, layer, expert):
        return read(fd, *self.record(layer, expert))

    def source_order(self, fd):
        """Iterate the original GGUF bytes without creating an unpacked copy."""
        yield read(fd, len(MAGIC), self.pin.header_bytes)
        for k, t in self.tensors.items():
            if k in self.dense:
                yield from chunks(fd, self.dense[k], t["bytes"])
            else:
                layer, delta, n = self.planes[k]
                for expert in range(256):
                    yield read(fd, self.record(layer, expert)[0] + delta, n)


def verify(fd, pin):
    require_regular_local(fd)
    if read(fd, 0, len(MAGIC)) != MAGIC:
        raise ValueError("bad layout version")
    layout = Layout(read(fd, len(MAGIC), pin.header_bytes), pin)
    if os.fstat(fd).st_size != layout.size:
        raise ValueError("bad package size")
    if layout.pad and any(read(fd, layout.bank - layout.pad, layout.pad)):
        raise ValueError("bad alignment padding")
    digest = hashlib.sha256()
    for block in layout.source_order(fd):
        digest.update(block)
    if digest.hexdigest() != pin.sha256:
        raise ValueError("reconstructed GGUF digest mismatch")
    return layout


def prepare(source, target, pin):
    """Stream from a local GGUF. Publish a new filename only on full verification."""
    target = Path(target)
    if target.exists():
        raise FileExistsError(target)
    with Path(source).open("rb") as src, tempfile.NamedTemporaryFile(dir=target.parent) as tmp:
        fd = src.fileno()
        require_regular_local(fd)
        require_regular_local(tmp.fileno())
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_size != pin.size:
            raise ValueError("expected complete local GGUF")
        header = read(fd, 0, pin.header_bytes)
        layout = Layout(header, pin)
        tmp.write(MAGIC + header)
        for k in layout.dense:
            t = layout.tensors[k]
            for part in chunks(fd, t["absolute_offset"], t["bytes"]):
                tmp.write(part)
        tmp.write(bytes(layout.pad))
        for layer in pin.layers:
            for expert in range(256):
                if tmp.tell() != layout.record(layer, expert)[0]:
                    raise ValueError("incorrect record offset")
                for op in OPS:
                    k = f"blk.{layer}.ffn_{op}_exps.weight"
                    n = layout.planes[k][2]
                    tmp.write(read(fd, layout.tensors[k]["absolute_offset"] + expert * n, n))
        tmp.flush()
        os.fsync(tmp.fileno())
        result = verify(tmp.fileno(), pin)
        os.link(tmp.name, target)
        return result


def report(layout):
    return dict(
        source=layout.pin.name,
        revision=REVISION,
        reconstructed_sha256=layout.pin.sha256,
        file_bytes=layout.size,
        records=256 * len(layout.start),
        expert_bytes=layout.size - layout.bank,
        strides=sorted(set(layout.stride.values())),
        bank_offset=layout.bank,
        contains_weights=True,
        console_qualified=False,
        inference_supported=False,
    )


# These digests were measured only after reconstructing the publisher's entire GGUF.
CANONICAL = {
    "main": "ac9130ca2e7904b6aa3d093777e073cfcf70943c601544e4a048feaa664d806e",
    "draft": "1201501229cb5d99fb6033ac91a80f914c28ac5cac1c5064bc3340cfc252a0c1",
}


def admit(file, kind):
    """Authenticate an immutable local artifact before any GPU submission."""
    fd = file.fileno()
    pin = PINS[kind]
    require_regular_local(fd)
    info = os.fstat(fd)
    if not stat.S_ISREG(info.st_mode):
        raise ValueError("not a regular model file")
    layout = Layout(read(fd, len(MAGIC), pin.header_bytes), pin)
    if info.st_size != layout.size:
        raise ValueError("bad artifact length")
    h = hashlib.sha256()
    for part in chunks(fd, 0, info.st_size):
        h.update(part)
    if h.hexdigest() != CANONICAL[kind]:
        raise ValueError("incorrect packed model")
    return layout


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("kind", choices=PINS)
    ap.add_argument("package", type=Path)
    ap.add_argument(
        "--from-gguf", type=Path, help="Create a new file. Omit for read-only verification."
    )
    args = ap.parse_args()
    pin = PINS[args.kind]
    if args.from_gguf:
        result = prepare(args.from_gguf, args.package, pin)
    else:
        with args.package.open("rb") as f:
            result = verify(f.fileno(), pin)
    print(json.dumps(report(result), indent=2))
