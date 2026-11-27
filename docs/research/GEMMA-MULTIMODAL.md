> Historical research snapshot, 27 November 2026. Private operator/harness locators were removed or replaced with portable placeholders. Original technical claims and superseded proposals are retained as research history. Current repository status, package manifests and qualification records take precedence. See [snapshot policy](README.md).

# Gemma 4 on headless NixOS PS4: native audio is the reason to keep 12B Unified in the roster

Research snapshot: 27 November 2026. Source inspection and metadata arithmetic only: no builds, tests, model execution, console access or remote-host access. This report extends the existing `GEMMA.md`, `THEORETICAL-LIMITS.md` and `LINUX-GPU.md`; it does not replace the separate Bonsai precision requirements. Published Unsloth quants are the default, Google QAT artifacts are controls, and K/V remains FP16. The intended deployment is an Ethernet-connected, headless NixOS appliance with 8 GiB shared GDDR5 and 500 GB storage. The friend's Slim is the prototype; Tom's two original consoles require their own eventual qualification.

**12B Unified is a materially different multimodal design from E4B. Its native audio input already has a llama.cpp implementation. It does not need an ASR model, mel spectrogram, Conformer tower or learned audio codec in front of it.** It still needs media decoding/resampling, a small learned waveform projection, correct prompt markers, and the complete language-model prefill. The shipped GGUF package separates the projection weights into an `mmproj` file; “encoder-free” does not mean that the text GGUF alone can listen. Both Gemma variants produce text, not generated speech. [Google architecture announcement](https://developers.googleblog.com/gemma-4-12b-the-developer-guide/), [official model card](https://gemma.ai/models/gemma-4/model-card/).

## What E4B and 12B actually contain

The source checkpoints are pinned to Google E4B `4ecc2ba63bcac23ba4a767fc87025b1450f84c9c` and 12B `43c9d014b231474fa7212dbb48a762566c2b255d`. Counts below come from their safetensors headers, not rounded product labels.

| Component | Gemma 4 E4B | Gemma 4 12B Unified |
|---|---:|---:|
| Total stored parameters | 7,996,157,418 | 11,959,730,224 |
| Text parameters | 7,518,069,034 | 11,907,350,320 |
| Vision tower / patch embedder | 167,365,056; 16 ViT layers | 35,176,704; no transformer tower |
| Final vision-to-LM projection | 1,966,080 | 14,745,600 |
| Audio tower | 304,825,088; 12 Conformer layers | None |
| Final audio-to-LM projection | 3,932,160 | 2,457,600 |
| Text hidden width / layers | 2,560 / 42 | 3,840 / 48 |
| Per-layer embedding table | Present; 2,818,572,288 parameters | Absent |
| Trained maximum text context | 131,072 | 262,144 |

E4B's effective name describes compute rather than an approximately four-billion-parameter storage file. Its PLE and ordinary embeddings explain much of the memory cost. The original full checkpoints are 15,992,595,884 and 23,919,549,408 bytes respectively: neither is a PS4 inference format. [E4B config](https://huggingface.co/google/gemma-4-E4B-it/blob/4ecc2ba63bcac23ba4a767fc87025b1450f84c9c/config.json), [12B config](https://huggingface.co/google/gemma-4-12B-it/blob/43c9d014b231474fa7212dbb48a762566c2b255d/config.json).

For **E4B audio**, decode to 16 kHz mono floats, compute 128-bin log-mel features with a 20 ms window and 10 ms hop, apply two subsampling convolutions and twelve Conformer blocks, then project their continuous representations into the LLM. The effective output rate is approximately 25 soft tokens per second. No discrete codec tokenizer is involved here either. E4B vision processes 16×16 patches through its ViT and pools 3×3 patch groups before projection. These extra towers carry weights, working activations, and their own operator requirements. [Google technical report, §§2.1–2.3](https://arxiv.org/html/2607.02770v2#S2.SS1), [implemented E4B audio frontend](https://raw.githubusercontent.com/ggml-org/llama.cpp/ed2153e708de813c35559102aed43b3085179c27/tools/mtmd/mtmd-audio.cpp).

For **12B audio**, decode/downmix/resample into a mono 16,000-sample-per-second float waveform, conventionally in [-1,1]. Split it into non-overlapping groups of 640 samples, zero-pad only the last partial group, apply scale-free RMSNorm over each group, and multiply by a learned 640→3,840 matrix. Each group becomes one continuous input embedding. Thus 40 ms of sound becomes one language-model position, exactly 25 positions per second for whole seconds. There is no FFT, mel bank, ASR transcript, Conformer, audio token codebook, audio encoder transformer, or vocoder on this input path. Model sequence positions supply temporal order. The tensor type name `mtmd_audio_mel` and GGUF field `num_mel_bins` are reused internally; the implementation overrides the latter to 640 for this model. They do not imply that Unified secretly computes mel features. [Transformers waveform extractor](https://raw.githubusercontent.com/huggingface/transformers/fc1adcd98cb4fb95c0939c3e2123a673982f9e0e/src/transformers/models/gemma4_unified/feature_extraction_gemma4_unified.py), [actual llama.cpp audio graph](https://raw.githubusercontent.com/ggml-org/llama.cpp/ed2153e708de813c35559102aed43b3085179c27/tools/mtmd/models/gemma4ua.cpp).

For **12B vision**, resize while preserving aspect ratio within a selected visual token budget. Raw 48×48 RGB patches contain 6,912 values. The implemented path is LayerNorm → 6,912→3,840 linear+bias → LayerNorm → add learned X/Y position lookups → LayerNorm → scale-free RMSNorm → 3,840→3,840 linear. The advertised 35M vision embedder excludes that final 14.75M projection. There is no ViT tower. Supported budgets are 70, 140, 280, 560 and 1,120 soft tokens; the actual aspect-ratio-compatible count can be lower. The inherited `patch_size=16, pooling_kernel_size=3` fields express preprocessing layout; Unified ultimately feeds 48×48 patches directly. The converter also permutes RGB/CHW weight columns and first-norm entries to match ggml's input ordering. [Transformers embedder](https://raw.githubusercontent.com/huggingface/transformers/fc1adcd98cb4fb95c0939c3e2123a673982f9e0e/src/transformers/models/gemma4_unified/modeling_gemma4_unified.py), [llama.cpp vision graph](https://raw.githubusercontent.com/ggml-org/llama.cpp/ed2153e708de813c35559102aed43b3085179c27/tools/mtmd/models/gemma4uv.cpp), [conversion ordering](https://raw.githubusercontent.com/ggml-org/llama.cpp/ed2153e708de813c35559102aed43b3085179c27/conversion/gemma.py).

“Direct audio” therefore removes an entire learned perception stack and the ASR→text boundary. It does not remove waveform preparation, the learned input projection, language-model compute, context consumption, or the need for a different model to generate speech. It does not establish real-time PS4 operation. The shared decoder must still process every audio or image token.

## Current runtime support, including the gaps

The audited llama.cpp baseline is `ed2153e708de813c35559102aed43b3085179c27`. Fresh HEAD at inspection is `f89a243d53c741cecc2b3630e491de61f459294c`, one commit ahead; its change adds Inkling compact attention bias support and does not change Gemma or MTMD files. Transformers is pinned to `fc1adcd98cb4fb95c0939c3e2123a673982f9e0e`. A version string or an old April issue about missing Gemma audio is insufficient evidence of November capability.

| Service | Current implementation evidence | PS4 implication |
|---|---|---|
| Text generation | llama.cpp `gemma4` decoder; PLE, shared KV, proportional RoPE, local/global geometry and K=V-weight variant supported | Existing GGUF/Vulkan path; common driver and numerical qualification remains |
| Images | MTMD `gemma4v` / `gemma4uv`; corresponding published mmproj | Additional weights, image preprocessing, projection and correct visual attention mask |
| Sampled video frames | MTMD video helper and server `input_video`, with FFmpeg support | Frame sampling, timestamps, bounded media buffers and token admission are required |
| Native audio clips | MTMD `gemma4a` / `gemma4ua`; server `input_audio` | Unified path is already implemented; no new Conformer implementation needed for 12B |
| Incremental audio ingestion | Streaming allowlist includes E4B's `GEMMA4A`, but excludes Unified's `GEMMA4UA` | Start 12B with completed utterance/clip requests. Native waveform input is not yet a ready-made full-duplex streaming service at this pin |
| Soundtrack automatically extracted from uploaded video | `video_has_soundtrack()` currently enables this for LFM3-Omni only | Gemma video uploads supply frames. Explicitly extract and attach audio, or extend orchestration for aligned chunks |
| Speech/audio generation by these Gemmas | Model is text-output-only; no Gemma audio generator/vocoder | Add separate TTS if spoken replies are wanted |

The server supports typed image, audio and video content. Audio decoding uses miniaudio, requesting mono FP32 at the model sample rate; images use the image helper. FFmpeg video decoding is a separate build dependency/capability. The projector normally offloads to GPU and `--no-mmproj-offload` selects CPU handling. This flag does not eliminate its weights or create extra physical RAM on a UMA console. [Pinned server media API](https://raw.githubusercontent.com/ggml-org/llama.cpp/ed2153e708de813c35559102aed43b3085179c27/tools/server/README.md), [MTMD initialization, support queries and streaming allowlist](https://raw.githubusercontent.com/ggml-org/llama.cpp/ed2153e708de813c35559102aed43b3085179c27/tools/mtmd/mtmd.cpp), [decoding/resampling helper](https://raw.githubusercontent.com/ggml-org/llama.cpp/ed2153e708de813c35559102aed43b3085179c27/tools/mtmd/mtmd-helper.cpp).

MTMD explicitly warns that audio input is experimental and may have reduced quality. Its general documentation says multimodal interfaces are under heavy development. This is a qualification warning grounded in the implementation, not evidence that native 12B audio is absent. The documentation's model list also lags the actual `gemma4ua` and `gemma4uv` sources. [MTMD documentation](https://raw.githubusercontent.com/ggml-org/llama.cpp/ed2153e708de813c35559102aed43b3085179c27/tools/mtmd/README.md).

Transformers also has `Gemma4UnifiedForConditionalGeneration`, `AutoProcessor`, image/video processors and raw-waveform extraction. It is a useful reference for preparing fixtures and checking multimodal results on suitable hardware. Its original BF16 checkpoint is far too large for this PS4, and generic Transformers/PyTorch support is not evidence of a supported PS4 GFX7 accelerator. The pragmatic PS4 runtime is llama.cpp + MTMD + Vulkan/RADV, not porting a full PyTorch GPU stack. [Transformers Unified usage](https://huggingface.co/docs/transformers/model_doc/gemma4_unified).

## Required files and their exact bytes

The shipped **mmproj contains both input modalities**. In 12B it contains eleven tensors with no transformer blocks: one audio projection, vision patch weights/norms/position lookup, and the final vision projection. Metadata uses historical names `clip.has_vision_encoder=true` and `clip.has_audio_encoder=true` even though Unified's block counts are zero. An `mmproj` filename is packaging, not proof of a separate heavy encoder.

| Model package | Required multimodal file | File bytes | Tensor payload bytes / MiB |
|---|---|---:|---:|
| Unsloth E4B original or QAT | matched release `mmproj-F16.gguf` | 990,372,672 | 990,262,016 / 944.387 |
| Unsloth E4B original or QAT | alternative matched `mmproj-BF16.gguf` | 991,552,320 | Not the F16 payload; file also differs numerically |
| Unsloth 12B original or QAT | matched release `mmproj-F16.gguf` | 175,115,840 | 175,113,216 / 167.001 |
| Unsloth 12B original or QAT | alternative matched `mmproj-BF16.gguf` | 175,115,840 | Same file length does not mean same values/types |
| Google E4B QAT control | `gemma-4-E4B-it-mmproj.gguf` | 991,552,256 | 991,441,664 / 945.512 |
| Google 12B QAT control | `mmproj-gemma-4-12b-it-qat-q4_0.gguf` | 175,115,616 | 175,113,216 / 167.001 |

Even the Unsloth “F16” file is mixed precision: 12B's patch linear, position lookup and norms remain FP32, totaling 140,706,816 bytes; the two final projections use F16, totaling 34,406,400 bytes. The original BF16 checkpoint's 52,379,904 non-text parameters would occupy 104,759,808 BF16 bytes, so using that source count as the actual shipped GGUF footprint would undercount by approximately 67 MiB. F16 is a published artifact choice, not a request to requantize or lower the FP16 cache.

For 12B, the audio projection alone is **4,915,200 bytes / 4.6875 MiB**. Vision's remaining payload is 170,198,016 bytes / 162.3135 MiB. E4B's F16 package divides into approximately 591.315 MiB audio and 353.072 MiB vision. The inspected normal loader initializes both modalities from the combined file; budget the entire package even for an audio-first service. An audio-only repack/load mode could preserve identical values and omit unused vision tensors, but that is additional packaging/runtime work, not the published default or a demonstrated saving. Text-only operation can omit mmproj entirely. No second audio tower, external ASR checkpoint, speech tokenizer or vocoder is required for native Gemma input.

The text files below are independent alternatives; do not load all of them simultaneously. Their file bytes include metadata/tokenizer headers; payload counts in the later table count tensors instead. Pair each QAT model with its own release's projector, rather than mixing equal-sized files from different checkpoints.

| Text artifact | Exact file bytes | Projector for multimodal operation | Repository pin |
|---|---:|---|---|
| Unsloth E4B `Q4_K_M` | 4,977,171,584 | Its F16 file above | `bfc15c382204943c3a8fff0c750b94ae2364d7a3` |
| Unsloth E4B `UD-IQ2_M` | 3,545,083,008 | Same release | same |
| Unsloth E4B QAT `UD-Q4_K_XL` | 4,215,695,776 | QAT release F16 | `8c5a9e4fd5482e2be20fe0bf013b4c262a8f4265` |
| Google E4B QAT `Q4_0` control | 5,154,941,280 | Google E4B file above | `4b4a2c1d584be7264f87aac328a1bc739ce81b6c` |
| Unsloth 12B `IQ4_XS` | 6,375,734,080 | Its F16 file above | `fc034cfff751157913579611efad8462ac1be606` |
| Unsloth 12B `UD-IQ3_XXS` | 4,639,716,160 | Same release | same |
| Unsloth 12B `UD-IQ2_M` | 4,213,353,280 | Same release | same |
| Unsloth 12B QAT `UD-Q4_K_XL` | 6,716,356,800 | QAT release F16 | `980b060c40a8539ac159e0501a3e0f66a6365af3` |
| Google 12B QAT `Q4_0` control | 6,975,879,296 | Google 12B file above | `29d097773436b69ff9feafd636ab4cf873786537` |

Primary artifact sources: [Unsloth E4B](https://huggingface.co/unsloth/gemma-4-E4B-it-GGUF/tree/bfc15c382204943c3a8fff0c750b94ae2364d7a3), [Unsloth E4B QAT](https://huggingface.co/unsloth/gemma-4-E4B-it-qat-GGUF/tree/8c5a9e4fd5482e2be20fe0bf013b4c262a8f4265), [Unsloth 12B](https://huggingface.co/unsloth/gemma-4-12b-it-GGUF/tree/fc034cfff751157913579611efad8462ac1be606), [Unsloth 12B QAT](https://huggingface.co/unsloth/gemma-4-12b-it-qat-GGUF/tree/980b060c40a8539ac159e0501a3e0f66a6365af3), [Google E4B QAT](https://huggingface.co/google/gemma-4-E4B-it-qat-q4_0-gguf/tree/4b4a2c1d584be7264f87aac328a1bc739ce81b6c), [Google 12B QAT](https://huggingface.co/google/gemma-4-12B-it-qat-q4_0-gguf/tree/29d097773436b69ff9feafd636ab4cf873786537).

MTP is optional speculative generation, not a multimodal encoder and not required for audio. Published original-model Unsloth MTP files add 98,653,248 bytes for E4B Q8_0 or 171,766,848 F16, and 465,109,248 bytes for 12B Q8_0 or 861,520,128 F16. They add live graph/cache work as well as weights. Omit them in the PS4 baseline. The 500 GB disk can hold alternative models, fixtures and media; it does not enlarge the hot memory budget.

## FP16 K/V and complete multimodal weight subtotals

E4B owns caches in only its first 24 layers: twenty local and four global; the final eighteen layers reuse earlier caches. It has two KV heads, local width 256, global width 512, and local window 512. 12B owns all 48 layers: forty local layers have eight KV heads of width 256 and eight global layers have one KV head of width 512; local window is 1,024. The tied K/V **projection weights** in 12B's global attention do not remove V cache: K and V undergo different normalization/position operations.

For one sequence with `n_ubatch=512`, compact SWA, and FP16 K and V, the implementation pads local capacity to `PAD256(min(context, window + n_ubatch))`. Local allocations are therefore 40 MiB for E4B and 480 MiB for 12B. Both models' global layers require 16 KiB per context position. [Compact cache implementation](https://raw.githubusercontent.com/ggml-org/llama.cpp/ed2153e708de813c35559102aed43b3085179c27/src/llama-kv-cache-iswa.cpp), [tensor allocation and V padding](https://raw.githubusercontent.com/ggml-org/llama.cpp/ed2153e708de813c35559102aed43b3085179c27/src/llama-kv-cache.cpp).

| One-sequence FP16 K+V | 16,384 context positions | 24,576 context positions |
|---|---:|---:|
| E4B, untransposed V / flash route | 296 MiB | 424 MiB |
| E4B, transposed V padding | 316 MiB | 444 MiB |
| 12B, untransposed V / flash route | 736 MiB | 864 MiB |
| 12B, transposed V padding | 1,120 MiB | 1,440 MiB |

These are total context positions: text, visual/audio embeddings, markers, thinking and generated answer share the same context. Adding a 750-token recording to a context already full of 16K text does not retain a 16K total. Reserve output positions explicitly; do not silently truncate media or text. `--swa-full` is excluded. A larger image microbatch changes these allocations.

The following are lower live subtotals: **text tensor payload + complete matched multimodal projector payload + FP16 cache**, using the untransposed route above. They exclude resident tokenizer/metadata, process/OS/driver memory, all projection/attention scratch, media buffers, graph reservations, and loading peaks.

| Alternative artifact | Text-only at 16K, MiB | Multimodal at 16K, MiB | Multimodal at 24K, MiB |
|---|---:|---:|---:|
| E4B Unsloth Q4_K_M | 5,027.507 | 5,971.895 | 6,099.895 |
| E4B Unsloth QAT UD-Q4_K_XL | 4,301.311 | 5,245.698 | 5,373.698 |
| E4B Unsloth UD-IQ2_M | 3,661.761 | 4,606.148 | 4,734.148 |
| E4B Google QAT control | 5,197.045 | 6,142.558 | 6,270.558 |
| 12B Unsloth IQ4_XS | 6,801.283 | 6,968.284 | 7,096.284 |
| 12B Unsloth UD-IQ3_XXS | 5,145.687 | 5,312.688 | 5,440.688 |
| 12B Unsloth UD-IQ2_M | 4,739.076 | 4,906.077 | 5,034.077 |
| 12B Google QAT control | 7,373.626 | 7,540.627 | 7,668.627 |

For the nonflash/transposed case, add 20 MiB to either E4B multimodal column, or **384 MiB / 576 MiB** to 12B's 16K / 24K columns. The Google 12B control then reaches 7,924.627 MiB at 16K before overhead, and 8,244.627 MiB at 24K. This is not a viable default on the approximately 8,046 MiB ordinary-memory map discussed in the Linux report. Even IQ4_XS needs its loading and prefill peaks demonstrated; its 16K nonflash subtotal is 7,352.284 MiB. UD-IQ3_XXS leaves appreciably more room without compromising the context or cache precision requirement. That is a memory conclusion, not a measured quality ranking.

## The media and attention overhead that the weight table cannot hide

The lightweight projection saves perception-stack memory, but its output embeddings still flow through all 48 decoder layers. Concrete input-buffer arithmetic for 12B is useful:

| Input | Soft tokens excluding markers | One raw/preprocessed FP32 buffer | One FP32 projected embedding buffer |
|---|---:|---:|---:|
| 30 seconds mono 16 kHz audio | 750 | 1.831 MiB waveform; another 1.831 MiB if framed copy retained | 10.986 MiB |
| 60 seconds audio | 1,500 | 3.662 MiB per waveform/framed copy | 21.973 MiB |
| 280-patch image | Up to 280 | 7.383 MiB of 6,912-float patches | 4.102 MiB |
| 1,120-patch image | Up to 1,120 | 29.531 MiB of patches | 16.406 MiB |

These are individual buffers, not estimates of the entire simultaneous peak. Compressed upload bytes, full-resolution decoded images/video frames, layout copies, GPU inputs, normalization/matmul intermediates and HTTP base64 copies can coexist. MTMD retains FP32 output embeddings; using an F16 weight file does not make these vectors F16. CPU preprocessing can be placed at the Ethernet gateway, but sending prepared media still needs the exact model layout and token contract. Limit decoded dimensions/duration and process sampled frames incrementally rather than retaining a whole high-resolution video in PS4 RAM.

At 16K context an ordinary unfused global score tensor with 16 query heads, 512 query rows and 16,384 key positions is **512 MiB in FP32**; at 24K it is 768 MiB. This is illustrative operation-shape arithmetic, not a measured allocator report, and buffers can be reused across layers. It explains why fallback attention scratch matters even when cache and weights fit. E4B's eight query heads halve that illustrative tensor. Flash attention can avoid that full materialization, but the D=512 global path, correct masks and driver behavior must be qualified on GFX7.

Images introduce a correctness constraint beyond file loading: 12B uses bidirectional attention within a visual block in **local/SWA layers only**; global layers remain causal. E4B's decoder is causal for image tokens. The MTMD helper explicitly notes that a whole noncausal image must fit the microbatch. Use a 280-token image cap with a 512 microbatch initially. Raising the cap to 560/1,120 requires a larger microbatch and redoing the cache/scratch budget; blindly splitting a visual block into causal chunks changes the model's computation. Transformers disables its normal FlashAttention integration for this class because that integration drops the image mask; this does not imply that ggml's explicitly masked Vulkan flash kernel is categorically unusable. [Model masking implementation](https://raw.githubusercontent.com/huggingface/transformers/fc1adcd98cb4fb95c0939c3e2123a673982f9e0e/src/transformers/models/gemma4_unified/modeling_gemma4_unified.py), [MTMD decoding constraint](https://raw.githubusercontent.com/ggml-org/llama.cpp/ed2153e708de813c35559102aed43b3085179c27/tools/mtmd/mtmd-helper.cpp), [Gemma decoder SWA-only noncausal rule](https://raw.githubusercontent.com/ggml-org/llama.cpp/ed2153e708de813c35559102aed43b3085179c27/src/models/gemma4.cpp).

At one frame per second, a 60-second video with 70 visual tokens per frame needs about 4,200 visual positions before frame markers/timestamps; at 280 it needs 16,800, already beyond 16K before the question and answer. Supplying a separate 60-second soundtrack adds 1,500. Google's 313-frame demonstration at budget 70 plus its soundtrack would require approximately 29,735 modality positions before markers/text, beyond both 16K and 24K. It is evidence of the model's broader architecture, not a suitable default PS4 request shape.

The official current model card/audio guide says 30-second audio and 60-second video at 1 FPS; Google's launch developer guide demonstrates a longer audiovisual segment. The current Unified frontend itself accepts arbitrary frame counts rather than enforcing a 30-second architectural cap. These sources do not establish equivalent long-clip quality or memory behavior. Default to utterances of at most 30 seconds and bounded sampled video; investigate longer recordings explicitly, with chunking/summary semantics visible to the client. [Official audio preparation](https://gemma.ai/get-started/capabilities/audio/), [length guidance](https://gemma.ai/models/gemma-4/model-card/#7-audio-and-video-length), [longer developer demonstration](https://developers.googleblog.com/gemma-4-12b-the-developer-guide/).

Projector loading allocates destination backend tensors, then reads directly into host-visible backend tensors when the buffer type permits, or uses a temporary one-tensor read buffer before uploading. The largest 12B projector tensor is **106,168,320 bytes / 101.25 MiB**; E4B's is 62,914,560 bytes / 60 MiB. This identifies one concrete possible transient, not the entire peak. MTMD also reserves/warmups its subgraphs. The text-model loader has its own staging and allocation policy, and UMA heap presentation must avoid duplicate full text-weight allocations. File cache is reclaimable; backend allocations and media scratch may not be. Count them separately. [Actual projector loading](https://raw.githubusercontent.com/ggml-org/llama.cpp/ed2153e708de813c35559102aed43b3085179c27/tools/mtmd/mtmd-model.cpp).

## What must run on GFX7, and what can stay on the CPU

The common platform gate remains the patched PS4 amdgpu/RADV route described in `LINUX-GPU.md`: sufficient aggregate GPU-visible shared memory, correct TTM/heap limits, bounded buffers, and no extra full checkpoint copy. Gemma's standard GGUF path is separate from Bonsai's PTQ/Hadamard path.

| Stage | Required operations | Sensible initial placement |
|---|---|---|
| File/container preparation | JPEG/PNG decode, audio codec decode, mono mix, resampling; FFmpeg frame sampling for video | CPU or gateway; no neural model required |
| 12B audio projection | Permute/contiguous copy, FP32 RMSNorm, F16-weight matmul to FP32 embeddings | Vulkan scalar path or CPU; tiny learned projection |
| 12B vision projection | FP32 im2col, ordinary LayerNorm with affine weights, F32/F16 matmul, add, positional `get_rows`, RMSNorm, shape/view operations | Vulkan scalar path; CPU is a fallback qualification option |
| E4B perception | Mel FFT/filter bank plus Conformer convolutions/attention/normalization; ViT attention/GELU/pooling | More substantial CPU/GPU partition; additional working buffers and operator checks |
| Both text decoders | Chosen quantized matrix/embedding operations, RMSNorm/QK norms, proportional and local RoPE, residual/scalars, GELU gating, compact SWA/global attention, logits softcap | Vulkan for useful acceleration; Jaguar-compatible CPU reference/fallback |

Upstream Vulkan explicitly accepts F32/F16 matrices, IQ4_XS, IQ3_XXS and the other quant types used by the inspected presets. Shader generation emits non-cooperative-matrix FP32 paths. The required Unified projector normalization, row lookup and F32 im2col operations are implemented; its graph contains no new audio-specific neural kernel. These are stronger grounds for feasibility than a vague claim that the model “supports Vulkan.” They still do not qualify a particular PS4 driver or every dynamic quant combination. [Backend operator checks](https://raw.githubusercontent.com/ggml-org/llama.cpp/ed2153e708de813c35559102aed43b3085179c27/ggml/src/ggml-vulkan/ggml-vulkan.cpp), [scalar shader generation](https://raw.githubusercontent.com/ggml-org/llama.cpp/ed2153e708de813c35559102aed43b3085179c27/ggml/src/ggml-vulkan/vulkan-shaders/vulkan-shaders-gen.cpp).

GFX7 lacks native shader FP16 arithmetic and modern matrix acceleration, but FP16 **storage** with scalar FP32 arithmetic is a valid intended backend route. Preserve F16 K/V; do not replace the cache with Q8/Q4 to make a table fit. The scalar flash path also requires subgroup shuffle/vote support and must work with both 256- and 512-wide attention. Any CPU fallback must be compiled for Jaguar's actual ISA, without importing AVX2/FMA assumptions from a Strix build machine. Media decoding speed, shader register pressure, wave64 tuning, fallback transfers and memory bandwidth remain unmeasured. No tokens-per-second or real-time speech claim follows from this audit.

## Four services with distinct implementation work

**1. Text-only service: moderate integration after the common Linux GPU gate.** Pin upstream runtime and published quant, build a Jaguar-compatible NixOS package, configure one sequence, 16K or more total context, F16 K/V and compact SWA. First establish reference output, then Vulkan parity and loading/prefill peaks, then serve over Ethernet through the gateway. The key unknowns are allocator behavior and old-GCN attention/quant correctness. Omitting mmproj is useful as a diagnostic service but does not deliver Tom's reason for choosing Unified.

**2. Image and sampled-video understanding: a small projection graph, additional orchestration and mask work.** Load the matched mmproj and route `image_url`/`input_video` content. Begin with a single image capped at 280 visual tokens; ensure the whole block fits the microbatch and SWA-only bidirectionality is preserved. Add sampled video at 70 tokens/frame and bounded frame count, timestamps and media lifetime. If the question concerns sound, extract the soundtrack and explicitly attach `input_audio`; current automatic Gemma video handling does not do that. For tighter audiovisual alignment, write gateway orchestration that groups timestamped frames and audio chunks, then compare against the model reference. The strongest unknowns are visual-mask parity, peak prefill memory, and the quality of long/interleaved prompts.

**3. Native audio understanding: comparatively little new model engineering for 12B once text works.** Accept a completed utterance, prepare mono 16 kHz FP32 waveform, run the already-implemented 640-sample RMSNorm/projection, wrap the soft tokens in `<|audio>` / `<audio|>`, and prefill the shared decoder with the user's instruction. Start with a PCM WAV fixture to separate model behavior from codec/resampler differences. Google's preparation guide recommends Fourier resampling; miniaudio's generic resampling path is not automatically that reference, so compare native-16-kHz fixtures before judging lossy/resampled uploads. Test direct questions about speech and transcription/translation prompts; do not force every request through a transcript. This needs neither an ASR checkpoint nor a new learned audio tokenizer. A continuous microphone/partial-result service is further work because Unified is absent from MTMD's streaming allowlist. The strongest unknowns are quantized audio quality, prompt/template parity, runtime experimental behavior and end-to-end PS4 latency. [Google prompt modality order](https://gemma.ai/models/gemma-4/model-card/#4-modality-order), [waveform conversion guidance](https://gemma.ai/get-started/capabilities/audio/#audio-encoding).

**4. Audio output: a separate TTS service.** Native Gemma understanding returns text; no server flag turns it into a waveform generator. Route the returned text to a dedicated TTS model and stream/play the waveform at the client. This can run on the gateway or a different console, subject to its own capacity and operator qualification. A future custom speech-output finetune and codec head would be model-development work, outside deployment of the published Gemma checkpoint.

## Native Gemma understanding versus dedicated Qwen ASR/TTS

| Role | Input → output | What it contributes |
|---|---|---|
| Gemma 4 12B native audio | Waveform + instructions/other modalities → text response | One model can interpret the utterance, reason with the prompt/images, translate/transcribe when asked, and answer without a compulsory external transcript |
| Qwen3-ASR 0.6B / 1.7B | Audio → recognized text and language identity | A smaller dedicated recognition worker; useful when the desired product is a transcript or when a text-only downstream model is selected |
| Qwen3-TTS 0.6B / 1.7B family | Text (+ optional voice/style/reference inputs) → speech | Spoken output, which these Gemmas do not provide; includes its own speech-token/decoder components |

Qwen's ASR family documents 30 major languages plus 22 Chinese dialects and offline/streaming paths; its optional forced aligner is a separate component for timestamps. TTS's 12 Hz model family uses its own speech tokenizer/decoder. Those needs belong to those services, not to Gemma's waveform input. Native Gemma may remove a whole recognition service for an assistant-style interaction, while a specialized ASR service may be preferable for separately evaluable verbatim transcription, timestamps or running alongside a text model. A dedicated TTS complements either input route. [Qwen ASR implementation and scope](https://github.com/QwenLM/Qwen3-ASR), [Qwen TTS implementation and components](https://github.com/QwenLM/Qwen3-TTS).

There is no matched PS4 benchmark establishing which is faster, which has lower word error in Tom's languages/noise conditions, or which published quant retains richer audio behavior. General Gemma language coverage is not a guarantee of the same speech-language coverage. Evaluate ASR with transcripts/WER and assistant understanding with task success separately; TTS intelligibility, voice quality and first-audio latency are another evaluation. A “SOTA” label or results from different tasks/hardware cannot settle this deployment choice.

## Unknowns and proposed defaults

- **Primary model role:** keep **12B Unified as a native audio + vision assistant**, not merely another text GGUF. Start a complete-utterance service with a matched published mmproj; retain text-only mode for diagnostics.
- **Initial 12B artifact:** use Unsloth **UD-IQ3_XXS + its published F16 mmproj** for a practical multimodal qualification baseline. Its 16K weight/cache subtotal is 5,312.688 MiB. Try **IQ4_XS** as the higher-memory comparison once the real peak is known; do not claim IQ3 quality equivalence or assume IQ4 fits. IQ2 is a separate, explicitly lower-memory quality experiment. Google QAT Q4_0 is a control, not the default fit.
- **E4B comparison:** use Unsloth Q4_K_M with its full F16 perception package, or the matched QAT UD-Q4_K_XL comparison. Its larger perception-stack overhead must be included; E4B is not automatically the lighter multimodal package just because its effective label is smaller.
- **Context and cache:** one sequence, at least 16,384 total positions with explicit answer reserve, FP16 K and V, compact SWA, `n_ubatch=512`; qualify 24,576 after measuring. Budget transposed/nonflash cache until the 512-wide scalar flash path is proved. Do not lower cache precision or silently truncate to satisfy admission.
- **Media defaults:** completed audio clips up to 30 seconds, native 16 kHz mono fixtures first; image cap 280; sampled-video cap 70 tokens/frame with explicit total-token admission. Increase durations/resolution only with measured peaks and quality evidence. The longer Google demo is not a PS4 operating envelope.
- **Missing orchestration:** automatic Gemma video soundtrack ingestion and Unified streaming-audio support are not ready at this pin. Default to separate explicit audio attachment and completed-utterance requests; implement aligned/streaming workflows only as named follow-on work.
- **Output:** text by default; use a separately qualified TTS worker if speech is wanted. No ASR model is required in front of 12B's native path.
- **Hardware unknowns:** Slim and original units may differ in firmware/southbridge/boot and driver behavior. Neither fit, speed, real-time audio, numerical parity nor multimodal quality has been measured on any console in this research. Qualify the Slim first, then each permanent original.
- **Evidence retained:** existing text GGUF/API/header data remains in `/tmp/ps4-gemma-meta/`; this audit's pinned Transformers/MTMD/Vulkan files, model-tree snapshots, HEAD comparison and four parsed multimodal GGUF headers are in `/tmp/ps4-gemma-multimodal-src/`. These are scratch research artifacts. No Bonsai weights were changed or requantized.
