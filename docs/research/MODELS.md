> Historical research snapshot, 27 November 2026. Private operator/harness locators were removed or replaced with portable placeholders. Original technical claims and superseded proposals are retained as research history. Current repository status, package manifests and qualification records take precedence. See [snapshot policy](README.md).

# PS4 model feasibility, Bonsai packing, and long-context engineering

Research date: 2026-11-27. Scope: two first-generation consoles used for inference. The binding target is Bonsai 2.5 at published precision using the physical 8 GB GDDR5; stronger quantization and older/smaller Bonsai substitutions are excluded from the proposed path. This lane inspected model metadata, checkpoint headers, upstream runtime source, and model-author documentation. It did not run models, contact either console, or benchmark PS4 hardware.

Evidence labels: **MEASURED** means independently read or calculated from an identified public artifact in this research; **REPORTED** means the model/runtime author says it; **INFERRED** means an engineering deduction that still needs implementation or hardware qualification. File sizes use decimal bytes; MiB = 2^20 bytes; GiB = 2^30 bytes.

## Findings that determine the choice

**MEASURED:** Bonsai 2.5 27B is real and was published on 24 November 2026. Its smallest released language artifact is 5,993,834,848 bytes, or 5.582 GiB. This is the Prism-specific `PTQ1_0` packing, not the stock-compatible `Q2_0` file. The latter is 7.146 GiB. The difference matters on a machine with only 8 GB physical RAM. [Release](https://prismml.com/news/bonsai-2-5-27b), [artifact metadata](https://huggingface.co/api/models/prism-ml/Ternary-Bonsai-2.5-27B-GGUF?blobs=true).

**MEASURED, cross-lane:** The current Fanom native Garlic engine caps its base-console allocation probe at 4608 MiB, then subtracts a margin. When the 32 MiB UI screen pool succeeds, main.c sets this margin to 32 MiB; otherwise it is 64 MiB. The arena equals the successful probe minus that margin. The 4544 MiB used below is an illustrative successful arena, not a hardware ceiling or a quantity derived from the cap alone. That implementation does not offer the 6.5-7 GB native GPU arena assumed repeatedly in Gemini's answers. See the Garlic engine lane for allocator details and the distinction between this selected cap and a proved hardware maximum. [Fanom engine](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782/chat/engine.c).

**INFERRED:** Unchanged Bonsai 2.5 PTQ1_0 cannot fit that arena even at zero context. Removing the chat UI and streaming only input embeddings cannot close the gap. This does not establish that all possible native allocations are impossible; it establishes that the current code and checkpoint do not fit.

**MEASURED:** A materially different 27B opportunity exists already: Prism's earlier **binary Bonsai 27B**, based on Qwen3.6, has a 3,803,452,480-byte `Q1_0` file, or 3.542 GiB. Its tensor payload is 3616.771 MiB. It is a real low-memory 27B checkpoint to port and evaluate, although its quality is not equivalent to the newer ternary Bonsai 2.5. [Binary model](https://huggingface.co/prism-ml/Bonsai-27B-gguf), [exact metadata](https://huggingface.co/api/models/prism-ml/Bonsai-27B-gguf?blobs=true).

**MEASURED / INFERRED:** Other Bonsai artifacts below establish format and architecture differences. They remain comparison evidence, with no recommendation to replace the chosen Bonsai 2.5 checkpoint. The proposed engineering route changes the execution environment and memory access.

## Exact released artifacts

**MEASURED:** Sizes below come from Hugging Face file metadata, not parameter-count estimates. All Bonsai language files exclude optional image projectors. MTP files are replacement full-model files, not tiny heads loaded alongside the plain full model.

| Model / file | Bytes | GiB | Runtime implication |
|---|---:|---:|---|
| Bonsai 2.5 27B PTQ1_0 | 5,993,834,848 | 5.582 | Prism fork, group-128 packed trits and Hadamard graph |
| Bonsai 2.5 27B PTQ1_0 MTP | 6,232,818,944 | 5.805 | Extra draft layer and speculative runtime |
| Bonsai 2.5 27B PQ2_0 | 7,253,354,848 | 6.755 | Prism fork; two-bit slots rather than dense trits |
| Bonsai 2.5 27B Q2_0 | 7,673,194,848 | 7.146 | Upstream llama.cpp b11556+ |
| Bonsai 2 9B PTQ1_0 | 1,997,486,976 | 1.860 | Same Hadamard requirement, small enough for native port |
| Bonsai 2 9B PQ2_0 | 2,416,851,840 | 2.251 | Prism fork |
| Bonsai 2 9B Q2_0 | 2,556,640,128 | 2.381 | Upstream b11556+ |
| Bonsai 2 4B PTQ1_0 | 949,549,920 | 0.884 | More room for context and sidecars after port |
| Bonsai 2 2B PTQ1_0 | 429,183,456 | 0.400 | Very small weights; task quality needs evaluation |
| Earlier binary Bonsai 27B Q1_0 | 3,803,452,480 | 3.542 | Different checkpoint, binary kernels, 64-layer graph |
| Maple TQ1_0 + Q4_K head GGUF | 4,984,016,416 | 4.642 | Contains disk-streamable F16 input embedding |

Sources: [27B metadata](https://huggingface.co/api/models/prism-ml/Ternary-Bonsai-2.5-27B-GGUF?blobs=true), [9B metadata](https://huggingface.co/api/models/prism-ml/Ternary-Bonsai-2-9B-gguf?blobs=true), [4B metadata](https://huggingface.co/api/models/prism-ml/Ternary-Bonsai-2-4B-gguf?blobs=true), [2B metadata](https://huggingface.co/api/models/prism-ml/Ternary-Bonsai-2-2B-gguf?blobs=true), [Maple metadata](https://huggingface.co/api/models/deepgrove/maple-preview-GGUF?blobs=true).

**MEASURED:** The 27B Q8 image projector is another 629,246,976 bytes. The 9B projector is 624,229,664 bytes; 4B and 2B projectors are about 367 MB and 365 MB. Text-only operation can omit these. This does not eliminate the language model's own input embedding and output head.

Pinned artifact revisions inspected:

- Bonsai 2.5 GGUF: `28a7093cc25bc151cc2b284c5570f12ce343fdcf`.
- Bonsai 2.5 MLX config: `aa432fd0e17612f6684e728d4d3c42b6656bcabb`.
- Bonsai 2 9B GGUF: `82265ccc78ddaac4700286a35e9badcc32376dd9`.
- Maple original: `ac1ddd79d2b5cb4406f5d2bebdf95406ce505a07`; GGUF: `f5466f918e0c50cdb9d4d47a6f35813509a42a30`.
- Binary Bonsai 27B: `f10afb355f104535e3e3e98cf7ab7795c72bd292`.

## Bonsai 2.5's architecture is known, not hypothetical

**MEASURED:** The released [configuration](https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-mlx-2bit/blob/aa432fd0e17612f6684e728d4d3c42b6656bcabb/config.json) and GGUF header agree on these text-model values:

| Property | Value |
|---|---:|
| Total layers | 64 |
| Full attention / Gated DeltaNet layers | 16 / 48 |
| Hidden / FFN intermediate dimension | 5120 / 17408 |
| Full attention Q heads / KV heads | 24 / 4 |
| Full attention head dimension | 256 |
| DeltaNet K heads / V heads | 16 / 48 |
| DeltaNet K and V dimensions | 128 / 128 |
| Convolution width | 4 |
| Vocabulary | 248,320 |
| Input/output embeddings | Untied |
| Trained maximum context | 262,144 tokens |
| RoPE | theta 10,000,000; partial rotary 0.25 |

**MEASURED:** The header's architecture identifier is `qwen35`, even though the model card names Qwen3.8-27B as the base. This is not an inconsistency requiring speculative new attention math: the actual release graph is explicitly a Qwen3.5-style hybrid. Model naming alone must never substitute for reading this config.

**INFERRED:** The existing Fanom engine still needs 64-layer support, a full-attention mask wider than 32 bits, GQA ratio 6 rather than an assumed maximum of 4, wider/different DeltaNet geometry, the correct Hadamard basis operations, a compatible packed weight decoder, and a new memory ledger. Passing a model ID and converting bytes will not implement those differences.

## What the 5.582 GiB actually contains

**MEASURED:** A bounded 16 MiB HTTP range read of the PTQ1_0 file was enough to parse the entire GGUF header. No complete model was downloaded. The header ends at byte 11,120,961 and tensor data starts at byte 11,120,992. There are 851 tensors: 402 PTQ1_0 tensors and 449 F32 tensors.

| Component | Bytes | MiB |
|---|---:|---:|
| All tensor payload | 5,982,713,856 | 5705.561 |
| All PTQ1_0 matrix payload | 5,877,760,000 | 5605.469 |
| All F32 tensor payload | 104,953,856 | 100.092 |
| Input embedding, already PTQ1_0 | 278,118,400 | 265.234 |
| Output head, already PTQ1_0 | 278,118,400 | 265.234 |
| Tensor payload after input embedding streaming | 5,704,595,456 | 5440.326 |
| Tensor payload excluding both input embedding and head | 5,426,477,056 | 5175.092 |

**INFERRED:** Streaming the input embedding can be efficient because a decoded token requires one embedding row. Streaming the output head is different: ordinary exact next-token sampling needs scores over the entire vocabulary every token. Treating these as equivalent offload opportunities is an error.

**MEASURED:** Both large matrices are already about 1.75 bits per weight. Gemini's proposal to shrink an FP16/Q8 head to Q4 is inapplicable to these release files; Q4 would make the matrices larger. Embedding tying would also change the learned model because the actual two matrices are untied.

Against a 4544 MiB selected arena, the static tensor payload exceeds capacity by 1161.561 MiB, or 896.326 MiB after input-embedding streaming. These gaps precede every byte of recurrent state, KV, work, code, and safety margin.

## Can better ternary packing close the gap?

**MEASURED:** PTQ1_0 stores 128 weights as 24 bytes holding five trits per byte, two bytes holding four trits per byte, and a two-byte FP16 scale. That is 28 bytes per 128 weights, exactly 1.75 bits per matrix weight. PQ2_0 uses 34 bytes per 128 weights, or 2.125 bits. [Block layouts](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/ggml/src/ggml-common.h#L211).

**INFERRED:** For equiprobable trits, `log2(3)` is 1.584963 bits per symbol. Retaining one FP16 scale per 128 weights gives 1.709963 bits per weight. Across the 26,869,760,000 ternary matrix parameters in this actual file, replacing PTQ1_0 by ideal uniform-trit entropy coding would save only **128.245 MiB**. All tensors would still occupy **5577.315 MiB**, before context. This does not close the direct-memory gap.

`log2(3)` is not a strict entropy lower bound for this checkpoint. If zeros or signs are strongly biased, actual Shannon entropy can be lower. A proper study must count symbol frequencies per tensor/block and include scales, lookup tables, block offsets, random access, and decoder work. A global compression ratio alone would not show that GPU matvec can consume the compressed representation efficiently. This research did not download and histogram all weights, so it makes no claim of sufficient sparsity.

**INFERRED:** Tom has excluded additional weight quantization. The selected route is to expose more of the existing physical GDDR5 through the execution environment and to preserve packed PTQ1_0 semantics. Lossless repacking could be investigated later if useful, but no sufficient entropy gain is established. Further binary conversion, mixed-bit compression, pruning and distillation are not proposed deployment steps.

## Correct long-context memory math

For full attention only, KV bytes per token are:

`full_attention_layers × 2 (K,V) × KV_heads × head_dim × bytes_per_element`.

**MEASURED calculation from config:** Bonsai 2.5 27B therefore requires 64 KiB/token for F16, 34 KiB/token for standard Q8_0 including its block scales, and 18 KiB/token for standard Q4_0 including scales. Ideal four-bit storage with no scales is 16 KiB/token. These are different codecs; a bespoke TurboQuant implementation has its own accounting.

| Context | F16 KV | Q8_0 KV | Q4_0 KV | Ideal nibble KV |
|---:|---:|---:|---:|---:|
| 4,096 | 256 MiB | 136 MiB | 72 MiB | 64 MiB |
| 8,192 | 512 MiB | 272 MiB | 144 MiB | 128 MiB |
| 16,384 | 1024 MiB | 544 MiB | 288 MiB | 256 MiB |
| 32,768 | 2048 MiB | 1088 MiB | 576 MiB | 512 MiB |
| 65,536 | 4096 MiB | 2176 MiB | 1152 MiB | 1024 MiB |
| 131,072 | 8192 MiB | 4352 MiB | 2304 MiB | 2048 MiB |

**MEASURED calculation:** DeltaNet recurrent matrices add `48 layers × 48 value_heads × 128 × 128 × 4 bytes` = **144 MiB** at F32, independent of sequence length. F16 storage would halve this, but changes precision and requires validated kernels. A conventional three-token convolution state adds about 5.625 MiB; activation scratch, prefill buffers, rollback state, cache snapshots, batching, and logits are additional. The exact production ledger depends on the engine, so these are tensor-state estimates rather than a complete process RSS claim.

**INFERRED:** Hybrid attention greatly reduces KV compared with 64 full-attention layers. It does not make 27B long context fit an arena already smaller than its weights. Gemini's 16K-32K native Bonsai 2.5 guarantee was unsupported.

For the earlier binary 27B checkpoint, tensor payload 3616.771 MiB + F32 recurrent state 144 MiB + Q4_0 KV at 32K 576 MiB = **4336.771 MiB**, before convolution and work buffers. This is a concrete, tight 32K port target under a 4544 MiB arena, with about 207 MiB remaining for the rest. It is not yet a successful PS4 run. F16 KV at 16K would exceed that arena; Q8_0 at 16K leaves more plausible work headroom. A 64K Q4_0 cache would exceed the same budget without further changes.

For Bonsai 2 9B / Qwen3.5-9B, there are 8 full-attention layers, four KV heads, and D=256. KV is exactly half the table above. F32 DeltaNet matrices add 48 MiB, conventional convolution state about 2.25 MiB. A PTQ1 9B native port can plausibly target 32K/64K with ample room compared with 27B, but current engine constants, cache format, prefill time, attention kernels, and actual task accuracy still need testing. [Qwen config](https://huggingface.co/Qwen/Qwen3.5-9B/blob/c202236235762e1c871ad0ccb60c8ee5ba337b9a/config.json).

## Why Maple is a different success case

**MEASURED:** Maple's original config is 24 layers with 18 sliding-window attention layers and six global layers, hidden 2048, 16 Q heads, four KV heads, D=128, 256 experts with eight selected, and 512 intermediate dimensions per expert. The advertised context is 131,072. It is MIT licensed. The model card cautions that this preview has limited agentic post-training. [Config](https://huggingface.co/deepgrove/maple-preview/blob/ac1ddd79d2b5cb4406f5d2bebdf95406ce505a07/config.json), [author card](https://huggingface.co/deepgrove/maple-preview).

**MEASURED:** The author's TQ1_0/Q4_K-head GGUF contains 4,978,065,408 bytes of tensor data. Its input embedding alone is 622,329,856 bytes of F16 rows. Excluding that embedding leaves **4,355,735,552 bytes = 4153.953 MiB** of GPU tensors. Its Q4_K output head is 175,030,272 bytes. This explains how the native fork can stream one input row and retain the important tensors inside a much smaller arena than the whole GGUF size suggests. The original unpacked safetensors tree is about 40.4 GB, so the model card's packed-checkpoint number is not the size of the downloadable original BF16 weights. [Exact GGUF artifact](https://huggingface.co/deepgrove/maple-preview-GGUF/blob/f5466f918e0c50cdb9d4d47a6f35813509a42a30/maple-preview-TQ1_0-head-Q4_K.gguf).

**MEASURED calculation:** Global F16 KV grows at 12 KiB/token. Standard 512-token SWA rings consume 18 MiB. The Fanom implementation instead allocates a 576-slot ring, making that 20.25 MiB, so a 16K cache totals **212.25 MiB** before the two SWA snapshots and other work buffers described in the engine lane.

**INFERRED:** Maple's 20B total parameters all need storage; only selected experts are read for each token. Its fit comes from compressed resident experts and embedding treatment, not from treating active parameters as total resident memory. `176 GB/s ÷ 0.22 GB` is about 800, not 104 tokens/s. Neither value predicts a measured speed: dispatch, unpacking, full head, scratch, attention, and compute have real costs. PS4 throughput claims belong to author measurements and must retain their prompt length, generated length, cache state, and settings.

**MEASURED:** Maple artifacts were created in August 2026, not first released alongside Garlic in November. Current upstream llama.cpp also has a Maple graph and converter, so the claim that Linux has no architectural path is stale. [Upstream Maple graph](https://github.com/ggml-org/llama.cpp/blob/ed2153e708de813c35559102aed43b3085179c27/src/models/maple.cpp).

## Other requested small models

### LFM3

**MEASURED:** LFM3-1.7B is real, published in October. Config: 24 layers comprising 13 gated short convolutions, five SWA layers at window 256, and six global-attention layers; hidden 2048, KV heads four, D=128, tied embeddings, advertised 256K context. The author's recommended QAD Q4_0 GGUF is 1,049,615,680 bytes; Q4_K_M is 1,099,627,808 bytes. It uses the LFM Open License v1.0 rather than Apache 2.0. [Config](https://huggingface.co/LiquidAI/LFM3-1.7B/blob/1da06bec6a819da10b54c67e5c90972b46d81871/config.json), [GGUF files](https://huggingface.co/LiquidAI/LFM3-1.7B-GGUF/tree/cd0c74c575b5c416f3011b5b4c298077f26ca8c2).

**REPORTED:** Liquid requires llama.cpp b11960 or newer and explicitly does not recommend this small model for agentic coding or difficult multi-step reasoning. It is aimed at specialized tools, structured outputs, and fine-tuning. [Official runtime/task guidance](https://docs.liquid.ai/lfm/models/lfm3-1.7b).

**INFERRED:** F16 global KV grows at 12 KiB/token plus about 2.5 MiB of SWA rings if the runtime retains only the window. A native Garlic port needs the new convolution graph, sandwich norms, SWA, per-attention RoPE, tokenizer/template, and converter; being a GGUF does not supply these. Linux is the more direct initial qualification path. Native LFM3 vision/audio/omni variants require their encoders/decoders and preprocessing as separate engineering work. [Current upstream graph](https://github.com/ggml-org/llama.cpp/blob/ed2153e708de813c35559102aed43b3085179c27/src/models/lfm3.cpp).

### EmbeddingGemma 2

**MEASURED:** The official checkpoint is multimodal, not one undifferentiated 740M text model. The text backbone is about 271M, vision about 167M, audio about 305M; output width is 768. The ggml-org text Q8_0 GGUF is **309,855,456 bytes** and multimodal Q8 projector another **554,821,056 bytes**. The full BF16 safetensors file is 1,488,915,288 bytes. [Google config](https://huggingface.co/google/embeddinggemma-2/blob/f9972ac22e696a105c482202646979e33e4b5a1e/config.json), [official GGUF files](https://huggingface.co/ggml-org/embeddinggemma-2-GGUF/tree/6ea3e3a309d12a4779cfda98b8c19800d2d5da71).

**REPORTED:** The intended embedding input limit is 8K, despite an architectural positional range of 262K in config. It uses pooling and embedding-task formatting, not causal chat generation. [Google model card](https://huggingface.co/google/embeddinggemma-2/blob/f9972ac22e696a105c482202646979e33e4b5a1e/README.md).

**INFERRED:** It is a sensible Linux CPU sidecar candidate because upstream supports `gemma-embedding2`. Native Garlic would need a bidirectional embedding graph, Gemma-specific layers, pooling, task prefixes and optional modality encoders. No supplied evidence establishes that this port exists. [Upstream graph](https://github.com/ggml-org/llama.cpp/blob/ed2153e708de813c35559102aed43b3085179c27/src/models/gemma-embedding2.cpp).

### Qwen3 ASR / TTS

**MEASURED:** Qwen3-ASR-0.6B's official safetensors file is **1,876,091,704 bytes**. Its architecture includes an audio encoder as well as a decoder, so the `0.6B` label is not a complete pipeline-memory prediction. Qwen3-TTS-12Hz-0.6B-Base has **1,829,344,272 bytes** of main weights and a separate **682,293,092-byte** speech tokenizer. Both families are Apache 2.0. [ASR files](https://huggingface.co/Qwen/Qwen3-ASR-0.6B/tree/5eb144179a02acc5e5ba31e748d22b0cf3e303b0), [TTS files](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-0.6B-Base/tree/5d83992436eae1d760afd27aff78a71d676296fc).

**MEASURED:** There are now non-Python paths: [antirez/qwen-asr](https://github.com/antirez/qwen-asr) implements both ASR sizes with C and BLAS; [predict-woo/qwen3-asr.cpp](https://github.com/predict-woo/qwen3-asr.cpp) is a separate GGML implementation with a transcription API. Current upstream llama.cpp contains [a Qwen3-TTS model graph](https://github.com/ggml-org/llama.cpp/blob/ed2153e708de813c35559102aed43b3085179c27/src/models/qwen3tts.cpp) and speech-generation support. The older statement that Qwen3-TTS is essentially only a Python/safetensors path is incomplete.

**INFERRED:** Neither fitting these weight files nor having an x86 Linux build establishes real-time audio on Jaguar. Native Garlic's existing Parakeet/Chatterbox does not implement Qwen3-ASR/TTS. The second console should qualify ASR and TTS separately, then combined, measuring full model+tokenizer/codec residency, short utterance latency, warm/cold start, transcription accuracy and TTS real-time factor. Tom's already managed Strix Qwen services are the comparison baseline, not proof of a PS4 port. A separate source lane should select the exact runtime and audit its ISA/build assumptions.

## Larger MoE names from the prelude

**MEASURED:** These identities exist, but their actual released files reject the idea that `Mini`, `A3B`, or an OGA/HIP tag makes them small native-Garlic models.

| Model | Actual distinguishing architecture | Concrete file checked | Capacity implication |
|---|---|---|---|
| Inkling-2-Mini | 26.4B physical, 3.4B active; 24 physical layers with middle 12 repeated three times; 128 experts, eight selected | Unsloth UD-Q4_K_M 16,610,544,608 B; UD-IQ2_XXS 8,486,237,632 B; UD-IQ1_S 7,764,293,056 B | Even smallest checked file is 7.231 GiB before runtime; native 4.438GiB cannot hold it |
| Laguna-XS-2.1 | 33B, 40 layers, 256 experts/eight selected, hybrid full/SWA, 48 Q/8 KV heads | Official Q4_K_M 20,274,300,032 B | No resident native or single 8 GB Linux fit for this file |
| Nemotron3.5 Lightning30B-A3B | Mamba2+MoE+attention, 52 layers, 128 routed experts/six selected | Official ggml-org Q4_0 about18.9GB; community ternary file9,472,656,320 B | Even checked ternary file8.822GiB exceeds physical8GB before state |

Sources: [Inkling config/card](https://huggingface.co/thinkingmachines/Inkling-2-Mini), [exact Unsloth Inkling files](https://huggingface.co/api/models/unsloth/Inkling-2-Mini-GGUF?blobs=true), [Laguna config](https://huggingface.co/poolside/Laguna-XS-2.1/blob/c5f36269bbdbd3f27fddc9a9f9dbae0cf2cf57db/config.json), [Laguna files](https://huggingface.co/api/models/poolside/Laguna-XS-2.1-GGUF?blobs=true), [NVIDIA architecture](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-BF16), [ggml-org files](https://huggingface.co/ggml-org/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-GGUF), [community ternary](https://huggingface.co/boro64/Ternary-Nemotron-3.5-Lightning-30B-A3B-GGUF).

**INFERRED:** A future more aggressive checkpoint might fit; the correct conclusion is about identified artifacts, not a categorical impossibility for MoE. mmap can allow CPU demand paging of some models on Linux, but it does not make all working memory fit and does not guarantee successful completion without an OOM or acceptable speed. Native Garlic has no generic Linux page-cache expert system. Model-layer/expert caching is an explicit engine feature to build.

**MEASURED:** Gemma 4 E2B/E4B are also real, but the effective-size labels are not stored parameter counts. Their BF16 multimodal checkpoint files are 10.247GB and15.993GB respectively. Native conversion needs the actual Gemma4 graph, including per-layer inputs, attention differences and encoders. Use a verified text GGUF plus optional projector and count bytes before assigning native feasibility. [E2B source](https://huggingface.co/google/gemma-4-E2B-it), [E4B source](https://huggingface.co/google/gemma-4-E4B-it).

## Fine-tuning and conversion without losing the model

**MEASURED:** Bonsai 2/2.5 weights use a blockwise signed Hadamard basis; runtime activation transformations and model graph rewrites are required. PTQ1_0 and PQ2_0 need Prism's fork. Q2_0 works on stock llama.cpp only from b11556 onward; older builds may recognize and load the file yet generate invalid output. [Compatibility audit](https://github.com/PrismML-Eng/Bonsai-demo/blob/534484e6ac9a9c2264c9c67f68d272b6d4fd7915/BACKEND-SUPPORT.md).

**MEASURED:** The Prism fork supplies CPU PTQ1_0 reference dot-product code that unpacks to 128 temporary int8 values and computes against Q8_0 activation blocks. That provides a correctness path on CPUs without assuming AVX2, but no Jaguar speed result. [CPU code](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/ggml/src/ggml-cpu/quants.c#L335).

**INFERRED engineering sequence:**

1. Preserve a frozen target checkpoint, its tokenizer, chat template, model config, rotation/sign metadata, group scales, tensor names and hashes.
2. Establish a reference logits/perplexity/task baseline in a supported runtime on compute. Conversion validation should compare logits/token probabilities, not merely readable generated text.
3. For fine-tuning, use a trainable/unpacked or quantization-aware model with the correct rotated modules. Training a standard unrotated Qwen adapter and attaching it directly to Bonsai's rotated matrices is not automatically equivalent.
4. An unmerged LoRA adapter can preserve the ternary base, but native Garlic must implement the adapter computations and allocate its extra matrices/work. Merging a floating update into ternary weights breaks exact ternarity; returning to a compact checkpoint requires calibrated requantization or recovery/QAT with task re-evaluation.
5. Do not assume Prism publishes a complete turnkey Bonsai 2.5 QAT recipe. The inspected public demo/docs primarily cover inference. Liquid does publish explicit LFM3 fine-tuning guidance; that does not transfer automatically to Bonsai.
6. Separate format tests from graph tests: block dequantization, Hadamard sign/axis order, normalization, attention/DeltaNet outputs, whole-layer outputs, final logits, then end-to-end task quality. Run all runtime-sensitive tests in the required `runtime-test` wrapper and heavy compute on BUILD_HOST.

## Qualification of the chosen precision

1. Record the exact console, firmware, boot path and physical memory map. Retain Garlic's known Qwen/Maple engine as a performance and correctness reference.
2. Expose near-full GDDR5 to GPU compute in the headless environment. Measure VRAM/GTT and host-import allocations without counting shared physical pages twice or keeping two complete model copies.
3. Load the exact published Bonsai 2.5 PTQ1_0 artifact in a backend that implements its packing, Hadamard transforms and hybrid graph. Preserve the tokenizer, template, rotation metadata and numerical state precision.
4. Validate block decoding, transforms, individual operators and whole-model outputs against the supported Strix reference before optimizing. Measure loading peaks and prefill work buffers as well as steady state.
5. Qualify 16K, then pursue 32K and longer by engineering allocation, prefill, checkpoint and cache placement. Keep FP16 KV and FP32 recurrent state explicit in the first baseline; changes to cache precision must be identified separately.
6. Qualify Qwen ASR and TTS individually, then select coexistence or role scheduling on the second appliance from measured latency, correctness and memory use.

**INFERRED:** These are implementation gates, not successful PS4 results. Every performance report should separate load time, cold prefill, cached continuation, time to first token and sustained decode, with exact prompt and output lengths and allocation high-water marks. A strong generation rate alone does not qualify agent workload latency.

## Unknowns and proposed defaults

- Actual exploitable firmware, available allocations, and thermal stability on Tom's Japanese and European consoles remain unmeasured. Default: no promise of deployability until baseline qualification on each.
- A larger native direct/flexible memory path is not disproved by the selected current 4608MiB cap. Default: separate memory-recovery experiments from ordinary engine porting and record the allocator evidence.
- Published Bonsai 2.5 precision is binding. Default: preserve that checkpoint and solve execution-environment and memory-access constraints; older models and further quantization are not substitutes.
- Whether64K is useful depends on prefill/decode latency and task retention, not capacity alone. Default: evaluate 16K/32K and longer with representative tool traces, keeping memory engineering and precision choices explicit.
- Qwen ASR/TTSreal-time performance and concurrent memory on Jaguar are unknown. Default: separate role benchmarks and keep the managed Strix services as baseline/fallback during qualification.
- Checkpoint-specific entropy statistics were not collected. Default: no claim that lossless entropy compression closes the gap; measure the distribution before designing a compressed GPU format.
