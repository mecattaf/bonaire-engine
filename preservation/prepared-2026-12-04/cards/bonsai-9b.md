---
license: apache-2.0
base_model: prism-ml/Ternary-Bonsai-2-9B-gguf
tags:
- bonaire
- prepared-weights
- research
- original-2013-ps4
---

# Ternary Bonsai 2 9B Bonaire prepared weights

These files preserve the complete published model in the reversible `BONAIRE-PREPARED-WEIGHTS-1` format, intended for the original 2013 PS4's Liverpool GPU and Bonaire's gfx704 toolchain. They are offline preparation artifacts.

**`contains_weights: true`; `inference_supported: false`; `console_qualified: false`.** A complete executable graph, tokenizer and chat-template integration, end-to-end numerical checks and per-console qualification are still required. This repository supplies no ready-to-run PS4 inference command.

This is the published Bonsai checkpoint, not Garlic's custom Qwen3.5 Q3/Q4 model. Codec preservation does not establish that the models share a complete executable graph.

## Exact published sources

Source repository: [prism-ml/Ternary-Bonsai-2-9B-gguf](https://huggingface.co/prism-ml/Ternary-Bonsai-2-9B-gguf/tree/82265ccc78ddaac4700286a35e9badcc32376dd9), pinned at `82265ccc78ddaac4700286a35e9badcc32376dd9`. Each variant is a separate directory.

| Directory | Original GGUF file | Source bytes | Source SHA256 |
|---|---|---:|---|
| `ternary-bonsai-2-9b-ptq` | `Ternary-Bonsai-2-9B-PTQ1_0.gguf` | 1,997,486,976 | `3561df7ac7d26a71ffa991ac2db740b10841c3a350aa2676ccd3ff5d428b4e8b` |
| `ternary-bonsai-2-9b-pq2` | `Ternary-Bonsai-2-9B-PQ2_0.gguf` | 2,416,851,840 | `7a89ab48f5038c704480f60781f9b8d4035351f5f6beb7d11fad80001fde23f9` |

The preparation verifies reconstruction of the entire original GGUF: every tensor, original metadata/header, alignment gap and trailing byte. Published codecs, tensor values and scale bits are preserved; preparation is not training or another quantization. Each variant's `verification.json` records its actual reconstruction result and tool hashes.

## Files and validation

`weights.bin` contains all tensors. `weights.index.json` uses the offline `BNR-WEIGHT-IDX-1` index and records each physical layout and any explicit one-time import action. `source.header.bin` and `source.padding.bin` retain the rest of the original file. `manifest.json` binds those four payloads; `publication-files.json` binds the variant documentation. `checksums.json` at this repository's root binds every uploaded file except itself.

PTQ1_0 matrices may use the checked 64-row preparation layout; Maple TQ1_0 has its own codec/interleave. Other codecs retain exact published source blocks. A convention or head-row import is applied only when explicitly bound in the index. Retained tokenizer bytes are not a tokenizer implementation. The offline index cannot substitute for the runnable `BNR-MODEL-IDX-1`.

The exact published [Bonaire source](https://github.com/mecattaf/bonaire-engine) commit and tool closure are recorded in `engine-source.json`. After selecting that source revision, verify a downloaded variant on the preparation host:

```sh
python3 packages/prepare_weights.py verify /absolute/path/to/variant
```

There is no throughput, thermal, memory-fit or original-console execution claim. Runtime admission retains the 16K validation floor, FP16 KV, FP32 recurrent state and the unit's own cooling, memory and recovery gates.

## Attribution and licences

Model weights retain the upstream Apache-2.0 licence. The exact upstream `LICENSE.model.txt`, `NOTICE.model.txt`, source model card and their pinned provenance are retained with each variant. Created using Bonsai by Prism ML. The engineering tools are GPL-3.0 and are referenced separately, not relicensed by this model card.
