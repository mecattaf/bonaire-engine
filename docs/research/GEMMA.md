> Historical research snapshot, 27 November 2026. Private operator/harness locators were removed or replaced with portable placeholders. Original technical claims and superseded proposals are retained as research history. Current repository status, package manifests and qualification records take precedence. See [snapshot policy](README.md).

# Gemma 4 E4B and 12B for the headless PS4 roster

Latest architecture and runtime update: [Gemma multimodal specialist report](GEMMA-MULTIMODAL.md) covers 12B Unified's raw waveform/image input, the complete 167 MiB projector, E4B's 944 MiB projector, matched artifacts, FP16 cache layouts and current audio/video integration gaps. This earlier report's primary scope is text generation; use the specialist's full multimodal ledger when budgeting audio or vision.

Research snapshot: 2026-11-27. Scope: text generation on a PS4 running headless NixOS, with the machine's near-full 8 GiB shared GDDR5 available to Linux subject to firmware, kernel, driver and runtime allocations. This is source and artifact inspection, not a PS4 benchmark. Public quant candidates below default to **Unsloth**, following Tom's latest preference; official Google QAT artifacts are controls. Nothing here changes the separate requirement to preserve Bonsai's published weights and FP16 cache.

## Identity and what the names conceal

The requested “gemini e4b” is interpreted as **Gemma 4 E4B**. **Gemma 4 12B Unified is also a real model**, announced by Google on June 3, 2026; it is not a substitution of Gemma 3 12B. Google's subsequent QAT release provides desktop GGUF Q4_0 artifacts as well as other deployment formats. The mobile wNa8o8 format includes different activation/cache assumptions and is not the desktop GGUF route evaluated here. [Google 12B announcement](https://blog.google/innovation-and-ai/technology/developers-tools/introducing-gemma-4-12B/), [Google QAT announcement](https://blog.google/innovation-and-ai/technology/developers-tools/quantization-aware-training-gemma-4/).

E4B's effective-size name does not mean four billion stored parameters. Inspection of the official safetensors headers gives **7,996,157,418 total parameters**, including **7,518,069,034 in the text model**. The full original checkpoint is 15,992,595,884 bytes. Its per-layer embedding table (PLE), shape `[262144,10752]`, contains 2,818,572,288 parameters and occupies 5,637,144,576 BF16 bytes by itself. The ordinary token embedding adds 1,342,177,280 BF16 bytes. These tables explain much of the difference between an effective compute label and memory cost. [Pinned E4B repository](https://huggingface.co/google/gemma-4-E4B-it/tree/4ecc2ba63bcac23ba4a767fc87025b1450f84c9c).

The 12B header contains **11,959,730,224 total parameters**, of which **11,907,350,320 are text parameters**. The full original checkpoint is 23,919,549,408 bytes; its ordinary token embedding is 2,013,265,920 BF16 bytes. Its unified vision/audio path does not bring E4B's separate large encoder towers. Both original checkpoints exceed the PS4 budget before cache. The published quantized text GGUFs are the relevant artifacts. [Pinned 12B repository](https://huggingface.co/google/gemma-4-12B-it/tree/43c9d014b231474fa7212dbb48a762566c2b255d).

## Exact published artifact shortlist

File bytes come from pinned Hugging Face metadata. Tensor payload is summed from GGUF tensor shapes/types, including dense embeddings and norms; it excludes the roughly 15 MiB GGUF metadata/tokenizer header. Neither number is a complete process resident-set measurement. All rows are text-model files: no multimodal projector or speculative MTP model is silently included.

| Model / publisher preset | GGUF file bytes | Tensor payload MiB | Repository revision |
|---|---:|---:|---|
| E4B Unsloth Q4_K_M | 4,977,171,584 | 4,731.507 | `bfc15c382204943c3a8fff0c750b94ae2364d7a3` |
| E4B Unsloth UD-IQ2_M | 3,545,083,008 | 3,365.761 | same |
| E4B Unsloth QAT UD-Q4_K_XL | 4,215,695,776 | 4,005.311 | `8c5a9e4fd5482e2be20fe0bf013b4c262a8f4265` |
| E4B Google QAT Q4_0 control | 5,154,941,280 | 4,901.045 | `4b4a2c1d584be7264f87aac328a1bc739ce81b6c` |
| 12B Unsloth IQ4_XS | 6,375,734,080 | 6,065.283 | `fc034cfff751157913579611efad8462ac1be606` |
| 12B Unsloth UD-IQ3_XXS | 4,639,716,160 | 4,409.687 | same |
| 12B Unsloth UD-IQ2_M | 4,213,353,280 | 4,003.076 | same |
| 12B Google QAT Q4_0 control | 6,975,879,296 | 6,637.626 | `29d097773436b69ff9feafd636ab4cf873786537` |

Primary artifact directories: [Unsloth E4B](https://huggingface.co/unsloth/gemma-4-E4B-it-GGUF/tree/bfc15c382204943c3a8fff0c750b94ae2364d7a3), [Unsloth E4B QAT](https://huggingface.co/unsloth/gemma-4-E4B-it-qat-GGUF/tree/8c5a9e4fd5482e2be20fe0bf013b4c262a8f4265), [Google E4B QAT](https://huggingface.co/google/gemma-4-E4B-it-qat-q4_0-gguf/tree/4b4a2c1d584be7264f87aac328a1bc739ce81b6c), [Unsloth 12B](https://huggingface.co/unsloth/gemma-4-12b-it-GGUF/tree/fc034cfff751157913579611efad8462ac1be606), [Google 12B QAT](https://huggingface.co/google/gemma-4-12B-it-qat-q4_0-gguf/tree/29d097773436b69ff9feafd636ab4cf873786537).

Preset names are not uniform tensor bit widths. Google's E4B QAT keeps both token and PLE embeddings in Q6_K; Unsloth's smaller QAT UD-Q4_K_XL stores these in Q4_0. Its header actually contains Q4_0 matrices despite the preset name. Original-model Unsloth E4B Q4_K_M instead uses Q5_K for PLE and Q4_K for the token embedding. The 12B IQ4_XS has Q4_K token embeddings and IQ4_XS transformer matrices. The IQ2/IQ3 dynamic presets mix several quant types. E4B QAT files omit unused K/V tensors from the 18 KV-sharing layers; the approximately 55 million parameter-count difference from other conversions is not evidence of a different smaller architecture. These differences make direct artifact testing necessary.

Text-only operation can omit mmproj. Adding modalities is a separate budget: Unsloth E4B's BF16 projector is **991,552,320 bytes**, versus **175,115,840 bytes** for 12B. Optional MTP files also consume additional memory and graph work and are excluded here. The 500 GB disk accommodates several published candidates and retained Orbis storage; it cannot replace hot DRAM/GDDR5 for efficient decode.

## FP16 cache at the required context lengths

Source-pinned configurations give the following geometry. E4B has 42 layers, 35 sliding and seven global, but **only the first 24 own KV**: 20 sliding and four global layers. The last 18 reuse earlier caches. Local heads have dimension 256, global heads 512, with two KV heads. Its sliding window is 512. The 12B has 48 layers, 40 sliding and eight global, no cross-layer KV sharing, local KV head count eight at dimension 256, global KV head count one at dimension 512, and window 1024. Its `attention_k_eq_v=true` ties projection weights; it does **not** eliminate V cache, since K and V follow different normalization/position operations. [E4B config](https://huggingface.co/google/gemma-4-E4B-it/blob/4ecc2ba63bcac23ba4a767fc87025b1450f84c9c/config.json), [12B config](https://huggingface.co/google/gemma-4-12B-it/blob/43c9d014b231474fa7212dbb48a762566c2b255d/config.json).

Both models' global FP16 K+V consumes 16 KiB per context token. Compact sliding caches are padded to include the microbatch. At **one sequence, `n_ubatch=512`, FP16 K and V, compact SWA and an untransposed V cache**, runtime-derived cache sizes are:

| Model | 16,384 tokens | 24,576 tokens |
|---|---:|---:|
| E4B | 296 MiB | 424 MiB |
| 12B | 736 MiB | 864 MiB |

The cache implementation uses `PAD256(min(context, window + n_ubatch))` for the sliding allocation in this one-sequence case. Thus E4B's sliding portion is 40 MiB, 12B's 480 MiB. Merely multiplying window by layers would understate the runtime allocation. Shared layers skip new allocations. [Pinned compact-SWA implementation](https://github.com/ggml-org/llama.cpp/blob/ed2153e708de813c35559102aed43b3085179c27/src/llama-kv-cache-iswa.cpp), [cache allocation and V padding](https://github.com/ggml-org/llama.cpp/blob/ed2153e708de813c35559102aed43b3085179c27/src/llama-kv-cache.cpp).

If the chosen backend cannot use the flash/untransposed route, variable-width transposed V padding increases the totals: **E4B 316/444 MiB**, **12B 1120/1440 MiB**, respectively. This is material for 12B. `--swa-full` would lose the compact-cache saving and is excluded. A smaller microbatch can lower sliding allocation but changes prompt processing behavior and needs separate qualification; the table keeps one explicit baseline.

| Artifact | Payload + FP16 cache at 16K, MiB | At 24K, MiB |
|---|---:|---:|
| E4B Unsloth Q4_K_M | 5,027.507 | 5,155.507 |
| E4B Unsloth UD-IQ2_M | 3,661.761 | 3,789.761 |
| E4B Unsloth QAT UD-Q4_K_XL | 4,301.311 | 4,429.311 |
| E4B Google QAT control | 5,197.045 | 5,325.045 |
| 12B Unsloth IQ4_XS | 6,801.283 | 6,929.283 |
| 12B Unsloth UD-IQ3_XXS | 5,145.687 | 5,273.687 |
| 12B Unsloth UD-IQ2_M | 4,739.076 | 4,867.076 |
| 12B Google QAT control | 7,373.626 | 7,501.626 |

These are **lower subtotals**, excluding driver/kernel/process allocations, metadata residency, attention/prefill scratch, graph buffers and loading peaks. The Linux lane's approximately 8046 MiB ordinary-RAM map is before those costs. At 16K, Google's 12B control leaves only about 672 MiB on that map, falling to about 288 MiB with transposed V. At 24K with transposed V it exceeds even that pre-overhead map. Unsloth IQ4_XS leaves about 1245 MiB at 16K in the favorable route, while UD-IQ3_XXS leaves about 2900 MiB. These bounds motivate different qualification priorities; none proves fit or throughput.

## Runtime and quality gates

Current upstream llama.cpp has the Gemma 4 graph, PLE lookup/projection, KV-source reuse, proportional RoPE, Q/K normalization, GELU, postnorm and softcap logic. This is a standard GGUF operator route, unlike Bonsai's particular PTQ/Hadamard implementation. The graph and converter still need to agree about E4B sharing and the 12B Unified architecture. Prefer the inspected current upstream pin over a minimum-version assertion copied from an older model card. [Pinned Gemma graph](https://github.com/ggml-org/llama.cpp/blob/ed2153e708de813c35559102aed43b3085179c27/src/models/gemma4.cpp).

Prism's Gemma implementation is another source donor, but inheriting Bonsai's Prism launch settings does not establish Gemma correctness. Linux RADV/GFX7 offers the 16-bit storage needed by ggml Vulkan, while shader FP16 arithmetic is unavailable; scalar FP32 arithmetic paths must remain viable. Verify **each selected quant type**, D=512 global attention, shared caches, compact SWA and the flash/nonflash graph on the actual patched driver. A CPU fallback must target Jaguar's available instruction set and must not require AVX2/FMA. Neither GPU capability advertising nor source support measures PS4 speed. See the companion Linux GPU report for the memory-heap/TTM route and console allocation gates.

Published quality evidence exists, but is narrower than general task quality. Xylolabs reports E4B IQ2_M chat KL divergence 0.120633 / top-token agreement 88.990%, versus Q4_K_M 0.020117 / 95.412% against BF16. For 12B, its own imatrix IQ4_XS test reports mean KL 0.081309 / top-token agreement 90.386%, versus imatrix Q3_K_M 0.220635 / 84.198% across eight English/Korean chat conversations. These are that contributor's artifacts and token-distribution tests, **not Unsloth artifact scores or task pass rates**. They establish a measurable compression tradeoff, not a universal winner. [E4B contributor measurements](https://huggingface.co/Xylolabs/gemma-4-E4B-it-GGUF/blob/bcf3536d7368ab846765b66828ec840079c42f9d/README.md), [12B contributor measurements](https://huggingface.co/Xylolabs/gemma-4-12B-it-GGUF/blob/229d17eb766384d5b3321e981834f13e1db66852/README.md).

The useful experiment order is therefore **Unsloth E4B Q4_K_M**, then its QAT UD-Q4_K_XL against Google's QAT control; **Unsloth 12B IQ4_XS** if its live scratch fits, followed by **UD-IQ3_XXS** as a deliberate smaller candidate. IQ2 is a further quality/space experiment, not the automatic preference. Compare the exact artifacts on Tom's short decisions, structured responses, tool calls, relevant languages and longer retrieval prompts. Include answer quality and refusal/error behavior, not just perplexity or tokens/second. A QAT model is a retrained variant, not a numerically unchanged original checkpoint.

For each candidate, first establish CPU/reference correctness, then GPU correctness, allocation peak, cold load and steady-state resident memory at 16K and 24K. Compare flash/nonflash outputs within a defined numerical tolerance. Measure prompt latency and decode separately, including near-full-context prompts and cancellation. Admit one sequence initially; do not interpret a second model file on disk as concurrent service capacity. Do not retain duplicate full host/GPU weight copies or original BF16 tensors during quantized inference. Record any unavoidable staging buffer in peak memory. No such experiments were run in this research lane.

## Unknowns and proposed defaults

- **Default identity:** Gemma 4 E4B and Gemma 4 12B Unified; keep the original wording visible if a later correction names another family.
- **Default artifacts:** pinned Unsloth releases, official Google QAT as controls. No local requantization. Published IQ presets are separately qualified choices; the Bonsai precision rule remains unchanged.
- **Default workload:** text only, one sequence, 16K context first, FP16 K/V, compact SWA, microbatch 512, no projector/MTP. Test 24K after measuring scratch and loading peaks.
- **Likely memory sweet spot:** E4B Q4 has generous relative headroom; 12B IQ4 is a conditional near-full-memory candidate, while 12B IQ3 has appreciably more working room. These are memory statements, not demonstrated quality or speed rankings.
- **Unresolved backend gate:** actual Liverpool RADV execution of the D=512 flash path and every chosen quant kernel. Budget the larger nonflash cache until proved otherwise. Do not compress the cache to hide a failed fit.
- **Unresolved capacity gate:** actual console free-memory map, TTM/unified heap behavior, Vulkan allocation limits, page-cache duplication and prefill scratch. Physical 8 GiB and “weights fit” are insufficient admission criteria.

Local evidence: `/tmp/ps4-gemma-meta/` contains repository metadata, official safetensors header counts, eight parsed GGUF headers and the inspected source files. Source observations are reproducible from the pinned links above; arithmetic is derived from those observations; all PS4 execution and performance claims remain untested.
