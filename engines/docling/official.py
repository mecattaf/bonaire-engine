# SPDX-License-Identifier: GPL-3.0-only
"""Read the pinned IBM Granite Docling V2 2B MLX 8-bit release on little endian Linux.

The vision tensors are BF16. Each language projection uses unsigned 8-bit
affine groups of 64 with BF16 scales and biases. No Apple runtime dependency.
"""

from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import socket
import sys

import numpy as np
from engines.common.local_files import require_regular_local

REVISION = "893a0b601f59a2d0415f683236c02b69f99fd8c5"
PINS = {
    "model.safetensors": "67715245e9e615bfa8c39c401605cbc9d8a826f907d72eb82c107fe08066611b",
    "config.json": "491d7f5c6a019fb7fd8e38892994e1fa7436450d68afa04c829b58735b978b95",
    "tokenizer.json": "15021f1dcf6a15acdd41da0894165be39af26e75ca96b0bcd9db9a444fa62461",
    "tokenizer_config.json": "bd6d42822612120f084dfedaf9774a6ea66df8ad262e90ec3a0855c87cde56ca",
    "processor_config.json": "b3a681c77881e9281d68d3e88f525f48242f2eec4cb311b73a4686507c1a5437",
    "chat_template.jinja": "a4b0bf4348b014acca131da664d05b61e39d5dc8af980f1913846a57ccc6d289",
}
IMAGE_ID = 100337
EOS = 100257
VOCAB = 133800
LIMIT = 16384


def verify(stream, expected):
    require_regular_local(stream.fileno())
    if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
        raise ValueError(f"wrong local input: {Path(stream.name).name}")


def directory(stream):
    stream.seek(0)
    n = int.from_bytes(stream.read(8), "little")
    if n < 1 or n > 1 << 20:
        raise ValueError("header size")
    header = json.loads(stream.read(n))
    header.pop("__metadata__", None)
    base = n + 8
    cursor = 0
    for v in sorted(header.values(), key=lambda x: x["data_offsets"][0]):
        a, b = v["data_offsets"]
        size = {"BF16": 2, "U32": 4}[v["dtype"]]
        if a != cursor or b <= a or b - a != int(np.prod(v["shape"])) * size:
            raise ValueError("unexpected span")
        cursor = b
    if base + cursor != os.fstat(stream.fileno()).st_size:
        raise ValueError("unexpected file size")
    return base, header


class Weights:
    def __init__(self, f):
        self.fd = f.fileno()
        self.base, self.tensors = directory(f)
        if len(self.tensors) != 1019:
            raise ValueError("expected IBM 8-bit MLX base model")

    def get(self, name):
        t = self.tensors[name]
        a, b = t["data_offsets"]
        raw = os.pread(self.fd, b - a, self.base + a)
        if len(raw) != b - a:
            raise ValueError("short read")
        return np.frombuffer(raw, {"BF16": "<u2", "U32": "<u4"}[t["dtype"]]).reshape(t["shape"])


@contextmanager
def admitted(root):
    if sys.byteorder != "little" or [n for i, n in socket.if_nameindex()] != ["lo"]:
        raise ValueError("requires little endian isolated test namespace")
    root = Path(root)
    for name, pin in PINS.items():
        if name != "model.safetensors":
            with (root / name).open("rb") as f:
                verify(f, pin)
    with (root / "model.safetensors").open("rb") as f:
        verify(f, PINS["model.safetensors"])
        yield Weights(f)
