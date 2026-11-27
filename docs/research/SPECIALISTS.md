> Historical research snapshot, 27 November 2026. Private operator/harness locators were removed or replaced with portable placeholders. Original technical claims and superseded proposals are retained as research history. Current repository status, package manifests and qualification records take precedence. See [snapshot policy](README.md).

# PS4 specialist findings: Bonsai, Gemma and Qwen speech

27 November 2026. Three dedicated source inspections are preserved in [Bonsai adaptation](BONSAI-ADAPTATION.md), [Gemma multimodal](GEMMA-MULTIMODAL.md) and [Qwen3 audio](QWEN3-AUDIO.md). Sizes are artifact inspection or source-derived arithmetic. No PS4 benchmark, memory peak, build or hardware change is claimed.

Target: two original 500 GB PS4s running fully headless NixOS, serving the Ethernet gateway through the BE550. The friend's Slim is the prototype. Orbis may remain on disk for recovery and the boot handoff, inactive during inference. Preserve Bonsai's published weights, FP16 attention cache and FP32 recurrent/convolution state, with at least 16,384 total text tokens. Other quantizations below are published alternatives, with Unsloth preferred; no new quantization is proposed.

## Selectively transfer both Bonsai implementations

Build a PS4-specialized Garlic-lineage execution path using both references. MLX supplies readable codec, shared-transform, embedding and grouped-state mechanisms. Prism llama.cpp supplies the exact PTQ graph, Vulkan implementations and cache ownership. Garlic and the Maple 20B-A1B fork supply PS4 wave64 scheduling, packed matrix tiling, fused recurrence, dispatch and row-I/O methods. Retain correct reference kernels while specializing the dominant families for GCN. Integrating behind GGML/Vulkan reuses its Linux host and model graph; an independent Linux Garlic host would additionally own GPU buffers, GPUVM, shader loading, submissions, fences and cache visibility.

| Source mechanism | Concrete PS4 adaptation |
| --- | --- |
| MLX codec and Prism PTQ accessor | Read the published 28-byte/128-weight groups directly; preserve trits, scales and row order while adapting Garlic's packed matrix tiling. |
| Signed block-1024 Hadamard | Wave64 kernels and shared transformed inputs for compatible Q/K/V, GDN QKV/Z and FFN gate/up projections. Embedding lookup uses the inverse transform after row lookup. |
| MLX grouped DeltaNet and Prism layout conversion | Keep V, Z, gates, convolution history and FP32 state in one consistent head order. Compare intermediate state after explicit layout conversion. |
| Existing attention and recurrent graphs | Adapt Garlic's 32-layer geometry to 64 layers, including 16 full-attention layers, six query heads per KV head and 48 DeltaNet value heads. |
| Prism prefix aliasing and recurrent copy-on-write | Share one physical prefix KV pool, with writable recurrent state and suffix cells for each continuation. |

MLX's affine packing uses **36 bytes per 128 weights**, versus PTQ's **28**. Applying that expansion to all PTQ payload would add approximately **1,602 MiB**. Transfer its decoder/layout knowledge while retaining the denser PTQ representation. MLX also defaults some paths to FP16 and uses a different Q/K normalization convention at the inspected version. Preserve the chosen published GGUF/F32 numerical contract while transferring compatible mechanisms. [MLX codec](https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-mlx-2bit/blob/aa432fd0e17612f6684e728d4d3c42b6656bcabb/runtime/codec.py), [MLX runtime](https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-mlx-2bit/blob/aa432fd0e17612f6684e728d4d3c42b6656bcabb/runtime/runtime.py), [Prism graph](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/src/models/qwen35.cpp).

The release is named Qwen3.8-derived; its actual GGUF architecture is `qwen35`, with the released hybrid DeltaNet/full-attention structure. The required work has identifiable geometry, representation and backend changes. Maple demonstrates the conversion, kernel and measurement process. Its sparse expert traffic has a different performance profile from dense Bonsai 27B. [Detailed change and parity map](BONSAI-ADAPTATION.md), [Garlic/Maple methodology](METHODOLOGY.md).

## Bonsai capacity and the three main optimizations

The PTQ file is **5,993,834,848 bytes**, including **5,705.561 MiB** of tensor payload. One sequence adds **149.625 MiB** of FP32 recurrent/convolution state and **64 KiB of FP16 KV per token**. Current Prism also generates **4.109 MiB** of GPU transform tensors; an implicit Hadamard kernel can omit its 4 MiB dense matrix.

| Scenario | Weights + generated transforms + KV + state | Remaining against inspected 8,046 MiB Linux map |
| --- | ---: | ---: |
| One sequence, 16K total | **6,883 MiB** | **1,163 MiB** |
| One sequence, 24K total | **7,395 MiB** | **651 MiB** |
| One sequence, 32K total | **7,907 MiB** | **139 MiB** |
| Shared 16K prefix, two 512-token continuations | **7,097 MiB** | **949 MiB** |

These are lower live subtotals. The remainder must cover NixOS, driver, tokenizer, allocator/command overhead and workspaces. 16K and shared-prefix branching are credible first targets. 24K is tighter. Fully resident 32K leaves too little operating headroom for the baseline. Streaming unchanged input-embedding rows releases about **265 MiB** before cache/staging; each packed row is 1,120 bytes. The full output head still runs every decode step.

Concentrate on:

1. **Full GPU access to shared GDDR5, one packed copy:** qualify loader arguments, TTM backing-page ceiling, RADV heap presentation and bounded loading. Set checkpoint/host-snapshot limits explicitly.
2. **Direct packed execution with bounded workspaces:** adapt PTQ, shared signed Hadamard, ratio-six attention and wider DeltaNet. Inspect prefill and decode separately; avoid fallback full-matrix expansion. Start text microbatches at 64 without reducing context.
3. **Exact prefix reuse and branching:** share prefix cells with correct recurrent copy-on-write, suffix ownership and cancellation. Measure useful output throughput and per-branch latency.

Garlic's old approximately 4.5 GiB arena is an Orbis implementation boundary. Linux is evaluated against its own physical map, counting CPU and GPU backing in the same GDDR5 pool. The disk supports the model roster, fixtures, recovery, bounded embedding I/O and state storage. [Memory audit](MEMORY.md), [Linux GPU audit](LINUX-GPU.md).

## Gemma's native multimodal architecture

Gemma 4 **12B Unified** takes raw 16 kHz waveform in 40 ms frames and raw 48×48 image patches through lightweight projections into its shared decoder. Its input path has no separate ASR, mel frontend, Conformer, audio codec tokenizer or vision transformer tower. Its complete published F16-named multimodal projector has **167 MiB** of tensor payload; E4B's perception package needs **944 MiB**. Both produce text; spoken responses need TTS. [Google developer guide](https://developers.googleblog.com/gemma-4-12b-the-developer-guide/), [implemented waveform graph](https://github.com/ggml-org/llama.cpp/blob/ed2153e708de813c35559102aed43b3085179c27/tools/mtmd/models/gemma4ua.cpp).

| Published Unsloth choice | Full 16K multimodal weight/cache subtotal | With nonflash/transposed-cache padding |
| --- | ---: | ---: |
| E4B Q4_K_M | **5,972 MiB** | **5,992 MiB** |
| E4B QAT UD-Q4_K_XL | **5,246 MiB** | **5,266 MiB** |
| 12B UD-IQ3_XXS | **5,313 MiB** | **5,697 MiB** |
| 12B IQ4_XS | **6,968 MiB** | **7,352 MiB** |

These include the matched complete projector and FP16 cache with compact sliding-window allocation, at microbatch 512. Add OS, attention/media scratch and loading peaks. Audio/image positions and the reply share total context; 30 seconds of audio uses about 750 positions before markers.

The graph exists in current llama.cpp/MTMD. Work consists of GFX7 operator qualification, correct visual masks, bounded media input and gateway integration. Unified audio remains experimental and absent from the streaming-audio allowlist. Uploaded Gemma video also needs explicit soundtrack extraction/attachment. Start with completed utterances and images capped at 280 visual tokens; a whole noncausal image must fit one microbatch. IQ3 has comfortable arithmetic headroom relative to IQ4; model-quality testing determines which published quant to choose. [Full multimodal report](GEMMA-MULTIMODAL.md).

## Qwen3 speech sizes and difficulty

| Pipeline | Complete published artifact choice | Weight/artifact size |
| --- | --- | ---: |
| ASR 0.6B | Unsloth backup-account Q8 text GGUF + matched Q8 mmproj | **0.949 GiB** |
| ASR 1.7B | Same split Q8 package | **2.348 GiB** |
| TTS 0.6B Base | qwentts.cpp Q8 talker + full F32 codec | **1.527 GiB** |
| TTS 1.7B Base | Same precision/package choice | **2.539 GiB** |

The ASR publisher is verified through Unsloth's official catalog. TTS totals include predictor, speaker/reference functionality and waveform codec. Original ASR 1.7B plus original TTS 1.7B Base/codec total **8.604 GiB** of stored weight files; each original service remains a plausible solo choice. The listed published Q8/F32 pair totals **4.887 GiB**, plus roughly **0.54 GiB** of example configured KV/codec state, then working/system/loading memory. Two resident speech services with serialized GPU admission are a credible second-node configuration to qualify. These sizes establish neither recognition quality nor latency.

**ASR is a bounded integration:** current llama.cpp supplies the frontend, encoder, decoder and transcription API. qwenasr.cpp is another complete Vulkan donor with a distinct GGUF layout. Use compatible artifacts, bounded utterances, cancellation and quality checks against Parakeet. Gufo's manual-commit WebSocket service is an orchestration donor; true rolling recognition is additional work.

**TTS has more integration work:** talker, code predictor, waveform decoder, streaming state and voice conditioning. qwentts.cpp already implements all five official checkpoints, including Base, CustomVoice and VoiceDesign where offered, and frame-level PCM output. Keep its F32 codec initially. Gufo contributes voice caches, service behavior and cancellation; its Strix HIP/WMMA backend needs substantial replacement on GCN, while existing Vulkan graphs reuse more implementation.

Current llama.cpp also implements TTS. Its helper, however, duplicates approximately **1.18 GiB** of projected embeddings in host FP32 and uses regular chunks of 72 codec frames, about **5.76 seconds** of generated audio, with shorter tails flushed at EOS. That audio duration is not a wall-time prediction. Its inspected published Base sidecar lacks the reference codec encoder for transcript-conditioned ICL cloning; source supports a newly converted sidecar. These are concrete optimization and route-selection issues. Full waveform correctness and latency still need GFX7 qualification. [Current llama.cpp TTS documentation](https://github.com/ggml-org/llama.cpp/blob/f89a243d53c741cecc2b3630e491de61f459294c/docs/multimodal/tts.md), [qwentts.cpp](https://github.com/ServeurpersoCom/qwentts.cpp/tree/2edb35f87b709a070b2d5379f77e5c52a1daa585), [full audio report](QWEN3-AUDIO.md).

## Implementation sequence

Establish reproducible headless NixOS boot and GPU memory access on the Slim, then both originals. Produce exact-artifact reference fixtures on compute. Qualify the packed GPU graph and record cold-load, 16K prefill and decode allocation lifetimes. Adapt the dominant Garlic-lineage kernels against those fixtures, then prove shared-prefix variants. Speech packages reuse the platform qualification, with complete waveform and cancellation tests. No performance estimate replaces measurement.

A useful initial fleet division is Bonsai/shared-prompt variants on one console, speech services on the other, with Gemma 12B multimodal as a role-switched alternative. Disk storage supports the roster; resident roles follow measured demand and peak memory. These are implementation recommendations, not fleet changes made during research.

## Unknowns and proposed defaults

- **Physical capacity:** qualify each console's GPU-visible backing, coherence, buffer limits and sustained packed bandwidth. Start with the inspected 128 MiB carveout.
- **Bonsai:** published PTQ/full vocabulary, FP16 KV, FP32 recurrent/convolution state, 16K total, one slot, microbatch 64, no MTP/retained snapshots. Then qualify shared 16K plus two 512-token continuations.
- **Numerical validation:** compare codec/layout exactly and floating intermediates with explicit tolerances; retain the chosen reference normalization contract.
- **Gemma:** compare published 12B IQ3/IQ4 quality, including the matched full projector. Bound clips/images and preserve visual masks.
- **Speech:** use original 1.7B solo services as controls; published Q8 ASR/talker with F32 codec is a separate co-residency candidate. Begin with committed utterances and complete-text PCM streaming.
