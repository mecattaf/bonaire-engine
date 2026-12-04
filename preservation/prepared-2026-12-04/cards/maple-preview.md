---
license: mit
base_model: deepgrove/maple-preview-GGUF
tags:
- bonaire
- prepared-weights
- research
- original-2013-ps4
---

# Maple Preview Bonaire prepared weights

These files preserve the complete published model in the reversible `BONAIRE-PREPARED-WEIGHTS-1` format, intended for the original 2013 PS4's Liverpool GPU and Bonaire's gfx704 toolchain. They are offline preparation artifacts.

**`contains_weights: true`; `inference_supported: false`; `console_qualified: false`.** A complete executable graph, tokenizer and chat-template integration, end-to-end numerical checks and per-console qualification are still required. This repository supplies no ready-to-run PS4 inference command.

Maple's `TQ1_0` codec is distinct from Prism `PTQ1_0`. Its MoE routing, attention and executable graph require their own provider and numerical validation. Offline kernel candidates are separate artifacts; rejected resource audits do not become runnable kernels in this package.

## Exact published sources

Source repository: [deepgrove/maple-preview-GGUF](https://huggingface.co/deepgrove/maple-preview-GGUF/tree/f5466f918e0c50cdb9d4d47a6f35813509a42a30), pinned at `f5466f918e0c50cdb9d4d47a6f35813509a42a30`. Each variant is a separate directory.

| Directory | Original GGUF file | Source bytes | Source SHA256 |
|---|---|---:|---|
| `maple-preview-tq1` | `maple-preview-TQ1_0-head-Q4_K.gguf` | 4,984,016,416 | `54016e4d543bd688829e67103fc85b8396db94b7f8eb3f81fa95884e44393872` |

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

Model weights retain the MIT licence declared by DeepGrove. The GGUF card links the base checkpoint; its exact MIT licence at revision `ac1ddd79d2b5cb4406f5d2bebdf95406ce505a07` is retained as `LICENSE.model.txt`, with pinned provenance and the source model card. Bonaire's GPL-3.0 engineering code remains separate.
