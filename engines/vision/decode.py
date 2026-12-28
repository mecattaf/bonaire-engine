# SPDX-License-Identifier: GPL-3.0-only
"""Granite Vision 5.0 4B. Isolated CPU mtmd frontend, packed Q4_K_M HIP decode."""

import argparse
from contextlib import ExitStack
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import socket
import struct
import subprocess
import sys
import time

import numpy as np
from engines.common.image_decode import ImageDecode, BATCH, LIMIT, summarize, offset
from engines.common.local_files import check_local_tree, require_regular_local
from packages.gguf_inventory import Header
from references.loyal_gpu.device import Device

REVISION = "ece35908dd121d0c881e24aab3808aac13653b67"
MODEL = "granite-vision-5.0-4b-Q4_K_M.gguf"
PROJECTOR = "mmproj-model-bf16.gguf"
PINS = {
    MODEL: "8cb1bfa5965ae5c5693c3d648287f512c70319a2c3fc56841c4abea7247622f9",
    PROJECTOR: "1b407f55d5659e6e50e58c02540b47b956d60b20b369460341b3003eec0127ef",
}
D = 2560
V = 100352
KV = 512
HIDDEN = 8192
LAYERS = 40
STRIDE = LIMIT * KV * 2
PROMPT = "Read this receipt. Return only the order number and total amount."


def parse(data):
    ids = []
    images = []
    cursor = 0
    while cursor < len(data):
        if cursor + 4 > len(data):
            raise ValueError("truncated stream")
        (n,) = struct.unpack_from("<i", data, cursor)
        cursor += 4
        if not n or abs(n) + len(ids) > LIMIT:
            raise ValueError("invalid input length")
        if n > 0:
            tokens = np.frombuffer(data, "<i4", n, cursor)
            if tokens.min() < 0 or tokens.max() >= V:
                raise ValueError("invalid token")
            ids.extend(tokens.tolist())
            cursor += 4 * n
        else:
            ids.extend([-1] * (-n))
            count = -n * 8 * D
            x = np.frombuffer(data, "<f4", count, cursor).reshape(-n, 8, D)
            if not np.isfinite(x).all():
                raise ValueError("nonfinite image")
            images.append(x)
            cursor += 4 * count
    if not images or not ids or ids[-1] < 0:
        raise ValueError("incomplete prompt")
    return ids, np.concatenate(images, axis=0).transpose(1, 0, 2)


def descriptor(tokens, number, limit):
    if not 1 <= len(tokens) <= BATCH or not 0 <= number <= limit:
        raise ValueError("invalid tile")
    desc = np.full((BATCH, 2), 0xFFFFFFFF, np.uint32)
    for i, tok in enumerate(tokens):
        if type(tok) is not int or tok < -1 or tok >= V:
            raise ValueError("invalid token")
        if tok == -1:
            if number == limit:
                raise ValueError("image overrun")
            desc[i, 1] = number
            number += 1
        else:
            desc[i, 0] = tok
    return desc, number


class Graph(ImageDecode):
    def __init__(self, d, stream, image, staged=False):
        self.d = d
        self.pos = self.nimage = 0
        self.limit = image.shape[1]
        self.w = {}
        self.norm = {}
        theta = np.float32(1e7) ** (-np.arange(32, dtype=np.float32) / 32)
        a = np.outer(np.arange(LIMIT, dtype=np.float32), theta)
        self.cs = d.write("cs", np.stack([np.cos(a), np.sin(a)], axis=2))
        tensors = Header(os.pread(stream.fileno(), 3575360, 0)).inventory(2099508800)["tensors"]
        for t in tensors:
            key = t["name"]
            raw = os.pread(stream.fileno(), t["bytes"], t["absolute_offset"])
            if len(raw) != t["bytes"]:
                raise ValueError("short read")
            p = d.buffer(("weight", key), len(raw), np.frombuffer(raw, "u1"))
            if t["codec"] == "F32":
                self.norm[key] = p
            else:
                kernel = {"Q4_K": "vision_q4", "Q6_K": "vision_q6"}[t["codec"]]
                self.w[key] = (p, kernel, *t["dims"])
        self.img = self.images(image, staged)
        self.kv = [(d.buffer(("k", i), STRIDE), d.buffer(("v", i), STRIDE)) for i in range(LAYERS)]
        self.part = d.buffer("part", BATCH * 40 * (LIMIT // 64) * 66 * 4)
        self.buf = {
            name: d.buffer(name, 4 * BATCH * dim)
            for name, dim in (
                ("x", D),
                ("h", D),
                ("q", D),
                ("k", KV),
                ("v", KV),
                ("attn", D),
                ("proj", D),
                ("gate", HIDDEN),
                ("up", HIDDEN),
            )
        }
        self.out = d.buffer("output", V * 4)

    def linear(self, key, x, dst, b):
        ptr, fn, cols, rows = self.w[key + ".weight"]
        self.d.launch(fn if b == 1 else fn + "_rows", rows, ptr, x, dst, cols, rows, b)

    def step(self, tokens, head=True):
        b = len(tokens)
        if self.pos + b > LIMIT:
            raise ValueError("context")
        d = self.d
        descriptor_data, new_image = descriptor(tokens, self.nimage, self.limit)
        self.stage(descriptor_data, new_image)
        info = d.write("descriptor", descriptor_data)
        tiles = (self.pos + b + 63) // 64
        a = self.buf
        x = a["x"]
        h = a["h"]
        d.launch("vision_embed", b * 40, self.w["token_embd.weight"][0], info, self.img[0], x)
        for i, (keys, values) in enumerate(self.kv):
            p = f"blk.{i}."
            d.launch("vision_norm", b, x, self.norm[p + "attn_norm.weight"], h)
            for letter in "qkv":
                self.linear(p + "attn_" + letter, h, a[letter], b)
            d.launch(
                "vision_rotate", 24 * b, a["q"], a["k"], a["v"], self.cs, keys, values, self.pos
            )
            d.launch("vision_part", 8 * b * tiles, a["q"], keys, values, self.part, self.pos, tiles)
            d.launch("vision_merge", 40 * b, self.part, a["attn"], self.pos, tiles)
            self.linear(p + "attn_output", a["attn"], a["proj"], b)
            d.launch("vision_add", 40 * b, x, a["proj"], info, self.img[0], 0)
            d.launch("vision_norm", b, x, self.norm[p + "ffn_norm.weight"], h)
            self.linear(p + "ffn_gate", h, a["gate"], b)
            self.linear(p + "ffn_up", h, a["up"], b)
            d.launch("vision_silu", 128 * b, a["gate"], a["up"])
            self.linear(p + "ffn_down", a["gate"], a["proj"], b)
            stream = (i + 1) // 3 if i % 3 == 2 and i < 21 else 0
            d.launch("vision_add", 40 * b, x, a["proj"], info, self.img[stream], int(stream > 0))
        self.pos += b
        self.nimage = new_image
        if head:
            d.launch(
                "vision_norm", 1, offset(x, (b - 1) * D * 4), self.norm["output_norm.weight"], h
            )
            self.linear("token_embd", h, self.out, 1)
            y = d.read("output") * np.float32(0.1)
            if not np.isfinite(y).all():
                raise ValueError("nonfinite logits")
            return y
        return None


def run(args):
    if sys.byteorder != "little" or [n for i, n in socket.if_nameindex()] != ["lo"]:
        raise ValueError("requires isolated test namespace")
    check_local_tree(args.modules / "vision")
    with ExitStack() as stack:
        start = time.monotonic()

        def checked(path, pin=None):
            f = stack.enter_context(path.open("rb"))
            require_regular_local(f.fileno())
            if pin and file_digest(f, "sha256").hexdigest() != pin:
                raise ValueError("wrong GGUF")
            return f

        m, p = [checked(args.root / name, pin) for name, pin in PINS.items()]
        img = checked(args.image)
        if img.read(8) != b"\x89PNG\r\n\x1a\n":
            raise ValueError("expected trusted PNG")
        img.seek(0)
        digest = file_digest(img, "sha256").hexdigest()
        helper = checked(args.helper)

        def invoke(files, args=(), body=b""):
            return subprocess.run(
                [
                    f"/proc/self/fd/{helper.fileno()}",
                    *[f"/proc/self/fd/{f.fileno()}" for f in files],
                    *args,
                ],
                pass_fds=[f.fileno() for f in [helper, *files]],
                input=body,
                stdout=subprocess.PIPE,
                check=True,
            ).stdout

        raw = invoke([m, p, img], [args.prompt])
        tokens, image = parse(raw)
        features = sha256(raw).hexdigest()
        ready = time.monotonic()
        d = Device(args.modules, None)
        try:
            d.load("vision", "vision.cl")
            graph = Graph(d, m, image, args.stage_images)
            d.sync()
            loaded = time.monotonic()
            result = graph.run(tokens, args.steps, args.width)
            return dict(
                model=REVISION,
                device=d.hip.name,
                modules=d.hashes,
                console_qualified=False,
                prompt_text=args.prompt,
                image_sha256=digest,
                features_sha256=features,
                tile_width=args.width,
                stage_images=args.stage_images,
                memory=summarize(d),
                image_tokens=image.shape[1],
                verify_encode_seconds=ready - start,
                load_seconds=loaded - ready,
                launches=dict(d.launches),
                text=invoke([m], body=" ".join(map(str, result["output"])).encode()).decode(
                    "utf-8", errors="replace"
                ),
                **result,
            )
        finally:
            d.close()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("image", type=Path)
    p.add_argument("--helper", type=Path, required=True)
    p.add_argument("--modules", type=Path, required=True)
    p.add_argument("--prompt", default=PROMPT)
    p.add_argument("--steps", type=int, default=72)
    p.add_argument(
        "--stage-images", action="store_true", help="upload at most eight image rows per plane"
    )
    p.add_argument("--width", type=int, default=BATCH)
    print(json.dumps(run(p.parse_args()), indent=2))
