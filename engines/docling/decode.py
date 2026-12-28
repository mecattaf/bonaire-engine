# SPDX-License-Identifier: GPL-3.0-only
"""Granite Docling V2 dense decoder on Strix HIP with packed U8/BF16 weights.

Disjoint 16K KV per layer. One sequence per instance. The input fixture comes
from the isolated image frontend. No CPU weight fetch after admission.
"""

from engines.common.local_files import check_local_tree
from engines.common.image_decode import ImageDecode, BATCH, offset, summarize
from hashlib import sha256
import json
from pathlib import Path
import time
import argparse

import numpy as np
from engines.docling.official import (
    IMAGE_ID,
    VOCAB,
    LIMIT,
    REVISION,
    admitted,
    require_regular_local,
)
from references.loyal_gpu.device import Device

D = 2048
HIDDEN = 8192
KV = 512
LAYERS = 24
STRIDE = LIMIT * KV * 2
E = "language_model.model."
EMBED = E + "embed_tokens"
NORM = E + "norm.weight"


def rotations():
    j = np.arange(64, dtype=np.float32)
    freq = 1 / (np.float32(1e7) ** (j / np.float32(64)))
    a = np.outer(np.arange(LIMIT, dtype=np.float32), freq)
    return np.stack((np.cos(a), np.sin(a)), axis=1).reshape(LIMIT, 128)


def image_inputs(folder, stem):
    """Read trusted vision lab outputs and cross-check token and feature spans."""
    if not stem or Path(stem).name != stem or stem in (".", ".."):
        raise ValueError("invalid stem")
    with (folder / (stem + ".json")).open("rb") as f:
        require_regular_local(f.fileno())
        if f.seek(0, 2) > 1 << 20:
            raise ValueError("oversized record")
        f.seek(0)
        record = json.load(f)
    if record["model"] != REVISION or record["mode"] != "vision":
        raise ValueError("unrecognized image input")
    with (folder / (stem + ".npy")).open("rb") as f:
        require_regular_local(f.fileno())
        if f.seek(0, 2) > 4 * 8192 * D * 4 + 4096:
            raise ValueError("image tensor too large")
        f.seek(0)
        data = np.load(f, allow_pickle=False)
    if (
        data.dtype != np.float32
        or not data.flags.c_contiguous
        or not np.isfinite(data).all()
        or sha256(data.tobytes()).hexdigest() != record["features_sha256"]
    ):
        raise ValueError("invalid input tensor")
    ids = record["input_ids"]
    if (
        not 0 < len(ids) <= LIMIT
        or any(type(i) is not int or not 0 <= i < VOCAB for i in ids)
        or not 1 <= record["tiles"] <= 32
        or ids.count(IMAGE_ID) != record["tiles"] * 256
        or data.shape != (4, ids.count(IMAGE_ID), D)
    ):
        raise ValueError("invalid image positions")
    return ids, data, record


def layout():
    yield EMBED, D, VOCAB
    for layer in range(LAYERS):
        p = E + f"layers.{layer}."
        for name, rows in [("q", D), ("k", KV), ("v", KV), ("o", D)]:
            yield p + "self_attn." + name + "_proj", D, rows
        yield p + "mlp.up_proj", D, HIDDEN
        yield p + "mlp.gate_proj", D, HIDDEN
        yield p + "mlp.down_proj", HIDDEN, D


def descriptors(tokens, image_offset, image_count):
    if not 1 <= len(tokens) <= BATCH or not 0 <= image_offset <= image_count:
        raise ValueError("invalid tile")
    result = np.full((BATCH, 2), 0xFFFFFFFF, np.uint32)
    for i, tok in enumerate(tokens):
        if type(tok) is not int or not 0 <= tok < VOCAB:
            raise ValueError("bad input token")
        result[i, 0] = tok
        if tok == IMAGE_ID:
            if image_offset >= image_count:
                raise ValueError("excess image token")
            result[i, 1] = image_offset
            image_offset += 1
    return result, image_offset


class Graph(ImageDecode):
    def __init__(self, d, w):
        self.d = d
        self.pos = 0
        self.nimage = 0
        self.w = {}
        self.norm = {}
        self.width = BATCH
        self.cs = d.write("cs", rotations())
        for name, cols, rows in layout():
            ptr = []
            for key, shape, dt in [
                (".weight", (rows, cols // 4), np.uint32),
                (".scales", (rows, cols // 64), np.uint16),
                (".biases", (rows, cols // 64), np.uint16),
            ]:
                t = w.get(name + key)
                if t.shape != shape or t.dtype != dt:
                    raise ValueError("unexpected projection shape")
                ptr.append(d.buffer(("weight", name, key), t.nbytes, t))
            self.w[name] = (tuple(ptr), cols, rows)
        names = [
            E + f"layers.{layer}." + n + ".weight"
            for layer in range(LAYERS)
            for n in ("input_layernorm", "post_attention_layernorm")
        ]
        for name in names + [NORM]:
            t = w.get(name)
            if t.shape != (D,) or t.dtype != np.uint16:
                raise ValueError("bad norm weight")
            self.norm[name] = d.buffer(("norm", name), t.nbytes, t)
        self.kv = [
            (d.buffer(("k", layer), STRIDE), d.buffer(("v", layer), STRIDE))
            for layer in range(LAYERS)
        ]
        self.scores = d.buffer("scores", BATCH * 16 * LIMIT * 4)
        self.part = d.buffer("partial", BATCH * 16 * (LIMIT // 64) * 130 * 4)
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
        self.out = d.buffer("output", VOCAB * 4)
        self.limit = 0

    def begin(self, data, staged=False):
        if (
            self.pos != 0
            or self.limit
            or data.shape[0] != 4
            or data.ndim != 3
            or data.shape[2] != D
            or data.dtype != np.float32
            or not 1 <= data.shape[1] <= 8192
        ):
            raise ValueError("invalid image")
        self.image = self.images(data, staged)
        self.limit = data.shape[1]

    def linear(self, k, x, dst, b):
        ptr, cols, rows = self.w[k]
        self.d.launch("doc_linear" if b == 1 else "doc_tile", rows, *ptr, x, dst, cols, rows, b)

    def step(self, tokens, head=True):
        if self.pos + len(tokens) > LIMIT or not self.limit:
            raise ValueError("invalid context")
        desc, new_image = descriptors(tokens, self.nimage, self.limit)
        self.stage(desc, new_image)
        info = self.d.write("descriptor", desc)
        self.dispatch(info, len(tokens), head)
        self.pos += len(tokens)
        self.nimage = new_image
        if head:
            logits = self.d.read("output") * np.float32(0.125)
            if not np.isfinite(logits).all():
                raise ValueError("nonfinite logits")
            return logits
        return None

    def dispatch(self, info, b, head):
        a = self.buf
        d = self.d
        n = self.pos + b
        x = a["x"]
        h = a["h"]
        d.launch("doc_embed", b * 32, *self.w[EMBED][0], info, self.image[0], x)
        for layer, (keys, values) in enumerate(self.kv):
            p = E + f"layers.{layer}."
            d.launch("doc_norm", b, x, self.norm[p + "input_layernorm.weight"], h)
            for letter in "qkv":
                self.linear(p + "self_attn." + letter + "_proj", h, a[letter], b)
            d.launch("doc_rotate", 20 * b, a["q"], a["k"], a["v"], self.cs, keys, values, self.pos)
            d.launch("doc_score", 16 * b * n, a["q"], keys, self.scores, n)
            d.launch(
                "doc_part", 16 * b * ((n + 63) // 64), self.scores, values, self.part, self.pos, n
            )
            d.launch("doc_merge", 16 * b, self.part, a["attn"], self.pos, n)
            self.linear(p + "self_attn.o_proj", a["attn"], a["proj"], b)
            d.launch("doc_add", 32 * b, x, a["proj"], info, self.image[0], 0)
            d.launch("doc_norm", b, x, self.norm[p + "post_attention_layernorm.weight"], h)
            self.linear(p + "mlp.gate_proj", h, a["gate"], b)
            self.linear(p + "mlp.up_proj", h, a["up"], b)
            d.launch("doc_silu", 128 * b, a["gate"], a["up"])
            self.linear(p + "mlp.down_proj", a["gate"], a["proj"], b)
            d.launch(
                "doc_add",
                32 * b,
                x,
                a["proj"],
                info,
                self.image[layer + 1 if layer < 3 else 0],
                int(layer < 3),
            )
        if head:
            d.launch("doc_norm", 1, offset(x, (b - 1) * D * 4), self.norm[NORM], h)
            self.linear(EMBED, h, self.out, 1)


def run(args):
    from tokenizers import Tokenizer

    start = time.perf_counter()
    with admitted(args.model) as w:
        check_local_tree(args.modules / "docling")
        ids, data, info = image_inputs(args.vision, args.stem)
        d = Device(args.modules, None)
        try:
            d.load("docling", "docling.cl")
            vocab = Tokenizer.from_file(str(args.model / "tokenizer.json"))
            g = Graph(d, w)
            g.begin(data, args.stage_images)
            d.sync()
            load = time.perf_counter() - start
            result = g.run(ids, args.steps, args.width)
            return dict(
                model=REVISION,
                device=d.hip.name,
                modules=d.hashes,
                console_qualified=False,
                image_tokens=data.shape[1],
                single_tile=info.get("single_tile", False),
                image_sha256=info["image_sha256"],
                features_sha256=info["features_sha256"],
                tile_width=args.width,
                stage_images=args.stage_images,
                memory=summarize(d),
                load_seconds=load,
                launches=dict(d.launches),
                doclang=vocab.decode(result["output"], skip_special_tokens=False),
                **result,
            )
        finally:
            d.close()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("model", type=Path)
    p.add_argument("vision", type=Path)
    p.add_argument("stem")
    p.add_argument("--steps", type=int, default=200)
    p.add_argument(
        "--stage-images", action="store_true", help="upload at most eight image rows per plane"
    )
    p.add_argument("--width", type=int, default=BATCH)
    p.add_argument("--modules", type=Path, default=Path("lab"))
    print(json.dumps(run(p.parse_args()), indent=2))
