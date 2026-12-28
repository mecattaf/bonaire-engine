# SPDX-License-Identifier: GPL-3.0-only
"""Isolated CPU reference and image frontend for IBM's 8-bit Docling checkpoint.

Transformers 5.23.0 implements vision, connector, DeepStack and DocLang.
This comparison expands language weights only for the CPU numerical oracle.
"""

import argparse
import hashlib
import json
from pathlib import Path
import time
import numpy as np
from PIL import Image
import torch
from transformers import AutoProcessor
from transformers.models.granite_docling.configuration_granite_docling import GraniteDoclingConfig
from transformers.models.granite_docling.modeling_granite_docling import (
    GraniteDoclingForConditionalGeneration,
    GraniteDoclingVisionModel,
)
from engines.common.local_files import check_directory
from engines.docling.official import admitted, REVISION, IMAGE_ID, EOS, LIMIT, require_regular_local


def tensor(w, name):
    x = torch.from_numpy(w.get(name).copy())
    if x.dtype == torch.uint32:
        # Comparison only. Reconstruct in FP32, round once for CPU BF16.
        scales = tensor(w, name[:-6] + "scales")
        biases = tensor(w, name[:-6] + "biases")
        q = x.view(torch.uint8).reshape(len(x), -1, 64)
        out = torch.empty((len(x), q.shape[1] * 64), dtype=torch.bfloat16)
        for start in range(0, len(x), 512):
            idx = slice(start, start + 512)
            out[idx] = (
                q[idx].float() * scales[idx, :, None].float() + biases[idx, :, None].float()
            ).flatten(1)
        return out
    x = x.view(torch.bfloat16)
    if name == "vision_model.embeddings.patch_embedding.weight":
        x = x.permute(0, 3, 1, 2).contiguous()
    return x


def load(root, w, vision_only=False):
    cfg = json.loads((root / "config.json").read_text())
    for k in ("quantization", "quantization_config"):
        if cfg.pop(k) != {"group_size": 64, "bits": 8, "mode": "affine"}:
            raise ValueError("wrong quantization")
    cfg.pop("generation_config", None)
    config = GraniteDoclingConfig.from_dict(cfg)
    # Construct one submodule at a time for the production-shaped image path.
    if vision_only:
        model = GraniteDoclingVisionModel._from_config(config.vision_config, dtype=torch.bfloat16)
    else:
        model = GraniteDoclingForConditionalGeneration._from_config(config, dtype=torch.bfloat16)
    used = set()
    with torch.no_grad():
        for key, p in model.named_parameters():
            name = (
                "vision_model." + key
                if vision_only
                else key.replace("model.text_model.", "language_model.model.").replace(
                    "model.vision_model.", "vision_model."
                )
            )
            data = tensor(w, name)
            if data.shape != p.shape:
                raise ValueError((name, data.shape, p.shape))
            p.copy_(data)
            used.add(name)
    needed = {
        k
        for k in w.tensors
        if not k.endswith((".scales", ".biases"))
        and (not vision_only or k.startswith("vision_model."))
    }
    if used != needed:
        raise ValueError(sorted(needed ^ used)[:8])
    return model.eval()


def inputs(root, path, single_tile=False):
    processor = AutoProcessor.from_pretrained(root, local_files_only=True, backend="pil")
    if single_tile:
        processor.image_processor.max_patches = 1
    with path.open("rb") as f:
        require_regular_local(f.fileno())
        digest = hashlib.file_digest(f, "sha256").hexdigest()
        f.seek(0)
        img = Image.open(f).convert("RGB")
    msg = [
        dict(
            role="user",
            content=[dict(type="image", image=img), dict(type="text", text="<doclang>")],
        )
    ]
    inp = processor.apply_chat_template(
        msg, add_generation_prompt=True, tokenize=True, return_dict=True, return_tensors="pt"
    ).to("cpu", dtype=torch.bfloat16)
    return processor, inp, digest


def features(encoder, inp):
    encoded = encoder(
        inp["pixel_values"][inp["pixel_attention_mask"].bool()], fine=False, return_dict=True
    )
    channels = [encoded.pooler_output, *encoded.deepstack_features]
    data = torch.stack(channels).float().cpu().numpy()
    if (
        data.shape != (4, int((inp["input_ids"] == IMAGE_ID).sum()), 2048)
        or not np.isfinite(data).all()
    ):
        raise ValueError("invalid encoder result")
    return data


@torch.inference_mode()
def run(root, paths, limit, mode, out, single_tile=False):
    if len(set(p.stem for p in paths)) != len(paths):
        raise ValueError("duplicate output stem")
    info = []
    with admitted(root) as w:
        check_directory(out.parent)
        out.mkdir(mode=0o700, exist_ok=False)
        model = load(root, w, mode == "vision")
    for path in paths:
        t = time.monotonic()
        processor, inp, digest = inputs(root, path, single_tile)
        tokens = inp.input_ids[0].tolist()
        n = len(tokens)
        if single_tile and inp.pixel_values.size(1) != 1:
            raise ValueError("unexpected tiling")
        if inp.pixel_values.size(1) > 32:
            raise ValueError("too many tiles for lab")
        if n + limit > LIMIT or limit <= 0:
            raise ValueError("prompt budget")
        row = dict(
            model=REVISION,
            mode=mode,
            single_tile=single_tile,
            image=path.name,
            image_sha256=digest,
            input_ids=tokens,
            tiles=inp.pixel_values.size(1),
            console_qualified=False,
        )
        if mode == "vision":
            data = features(model, inp)
            np.save(out / (path.stem + ".npy"), data)
            row.update(
                shape=list(data.shape), features_sha256=hashlib.sha256(data.tobytes()).hexdigest()
            )
        else:
            result = model.generate(
                **inp, max_new_tokens=limit, do_sample=False, pad_token_id=100256, eos_token_id=EOS
            )
            ids = result[0, n:].tolist()
            text = processor.decode(ids, skip_special_tokens=False)
            row.update(output=ids, doclang=text, ended=ids[-1] == EOS)
        row["elapsed"] = time.monotonic() - t
        print(row.get("doclang", row.get("shape")), flush=True)
        (out / (path.stem + ".json")).write_text(json.dumps(row, indent=2) + "\n")
        info.append(row)
    return info


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("images", type=Path, nargs="+")
    p.add_argument("--limit", type=int, default=200)
    p.add_argument("--mode", choices=("vision", "oracle"), default="vision")
    p.add_argument("--single-tile", action="store_true")
    a = p.parse_args()
    run(a.root, a.images, a.limit, a.mode, a.out, a.single_tile)
