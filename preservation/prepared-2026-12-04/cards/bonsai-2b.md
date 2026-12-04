---
license: apache-2.0
base_model: prism-ml/Ternary-Bonsai-2-2B-gguf
tags:
- bonaire
- prepared-weights
- research
- original-2013-ps4
---

# Ternary Bonsai 2 2B Bonaire prepared weights

These files preserve the complete published model in the reversible `BONAIRE-PREPARED-WEIGHTS-1` format, intended for the original 2013 PS4's Liverpool GPU and Bonaire's gfx704 toolchain. They are offline preparation artifacts.

**`contains_weights: true`; `inference_supported: false`; `console_qualified: false`.** A complete executable graph, tokenizer and chat-template integration, end-to-end numerical checks and per-console qualification are still required. This repository supplies no ready-to-run PS4 inference command.

The smaller weight payload makes this a useful preparation and future qualification candidate. It has not been measured on the target console.

## Exact published sources

Source repository: [prism-ml/Ternary-Bonsai-2-2B-gguf](https://huggingface.co/prism-ml/Ternary-Bonsai-2-2B-gguf/tree/a6032a5089ac27e96be3a80c7b42d1ad0bd89887), pinned at `a6032a5089ac27e96be3a80c7b42d1ad0bd89887`. Each variant is a separate directory.

| Directory | Original GGUF file | Source bytes | Source SHA256 |
|---|---|---:|---|
| `ternary-bonsai-2-2b-ptq` | `Ternary-Bonsai-2-2B-PTQ1_0.gguf` | 429,183,456 | `36061ad406df8a4903a6db005be350c50fabfaf717f9ef0acf4b76adcd9929fa` |
| `ternary-bonsai-2-2b-pq2` | `Ternary-Bonsai-2-2B-PQ2_0.gguf` | 517,312,992 | `d5f01a4ecaf49239653308ee732ad1a0c5f802c0ddb997549fc7b694c8b45928` |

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
