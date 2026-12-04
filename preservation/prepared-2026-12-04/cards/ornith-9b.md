---
base_model: ornith-ai/Ornith-1.5-9B-GGUF
tags:
- bonaire
- prepared-weights
- research
- original-2013-ps4
---

# Ornith 1.5 9B Bonaire preparation held for licence material

**Publication is held.** The publisher's model cards declare MIT, but the linked standalone licence is unavailable. This draft must not be used to publish the prepared weight payload until its licence material is resolved.

These files preserve the complete published model in the reversible `BONAIRE-PREPARED-WEIGHTS-1` format, intended for the original 2013 PS4's Liverpool GPU and Bonaire's gfx704 toolchain. They are offline preparation artifacts.

**`contains_weights: true`; `inference_supported: false`; `console_qualified: false`.** A complete executable graph, tokenizer and chat-template integration, end-to-end numerical checks and per-console qualification are still required. This repository supplies no ready-to-run PS4 inference command.

The existing Ornith K-quant groundwork remains separate from a complete model graph and actual-console inference.

## Exact published sources

Source repository: [ornith-ai/Ornith-1.5-9B-GGUF](https://huggingface.co/ornith-ai/Ornith-1.5-9B-GGUF/tree/abdd624b12ebf020b767fff532ff44fe552b28c3), pinned at `abdd624b12ebf020b767fff532ff44fe552b28c3`. Each variant is a separate directory.

| Directory | Original GGUF file | Source bytes | Source SHA256 |
|---|---|---:|---|
| `ornith-1.5-9b-q4km` | `Ornith-1.5-9B-Q4_K_M.gguf` | 5,780,090,816 | `70c112196e0b7023803c9762752e46d29e612a92c83f995bc3ba1ceb07e8fab6` |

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

The upstream model card declares MIT, but the linked standalone `LICENSE` returned 404 in both the GGUF and base repositories. Preserve those declarations and failed-link evidence; do not fabricate a licence text or treat this draft as publication clearance.
