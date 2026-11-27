> Historical research snapshot, 27 November 2026. Private operator/harness locators were removed or replaced with portable placeholders. Original technical claims and superseded proposals are retained as research history. Current repository status, package manifests and qualification records take precedence. See [snapshot policy](README.md).

# Qwen speech appliances on the PS4

Latest source update: [Qwen3 audio specialist report](QWEN3-AUDIO.md) verifies that current llama.cpp implements both ASR and TTS, identifies compatible Unsloth split ASR packages, and audits the TTS helper's extra embedding copy, ICL sidecar and streaming behavior. Use its capability and artifact tables for current runtime selection; this earlier report primarily documents the dedicated qwenasr.cpp/qwentts.cpp route. The custom runtimes' GGUFs remain distinct from the llama.cpp split format.

Research date: 27 November 2026. Scope: two first-generation 500 GB consoles serving inference over Ethernet through the BE550 to a NixOS gateway. The full 8 GB physical GDDR5 target is evaluated through Linux; the current native Garlic allocation is a separate implementation limit.

Evidence labels: **MEASURED** means source, artifact metadata or arithmetic inspected here, not a console benchmark. **REPORTED** means an upstream author states a result. **INFERRED** means a proposed engineering route. No model, build, exploit, runtime experiment or remote-host command ran. Small model metadata and safetensors headers were fetched; full audio weights were not downloaded.

## Main findings

**INFERRED:** Qwen3-ASR and Qwen3-TTS are credible PS4 appliance targets, with much stronger Linux starting points than Gemini identified. Qualify existing CPU and Vulkan GGML implementations before commissioning a complete native Garlic audio port. Their memory footprints can be small enough for a dedicated speech console; their latency and correctness on Liverpool remain unproved.

**MEASURED:** The current paired projects are [qwenasr.cpp at 1680f455](https://github.com/ServeurpersoCom/qwenasr.cpp/tree/1680f455c20712d2fe3c4284ee412ed457ca42c8) and [qwentts.cpp at 2edb35f8](https://github.com/ServeurpersoCom/qwentts.cpp/tree/2edb35f87b709a070b2d5379f77e5c52a1daa585). Both supply a model-specific C++ implementation and server. Both pin [ServeurpersoCom/ggml at ef4555b7](https://github.com/ServeurpersoCom/ggml/tree/ef4555b7aede4467a5de803b103615e0a5f30dd8). This is not a claim that a standard llama-server can load their files and supply the audio pipeline.

**REPORTED:** A qwentts.cpp user reports Vulkan working on an RX 550 without native FP16, with an FP16-clamp option and memory pressure on long utterances. The same issue reports a Vulkan device loss on a GTX 1060. This is useful older-GPU evidence, and also a reason to test the whole codec rather than stop at successful model loading. [Issue 47](https://github.com/ServeurpersoCom/qwentts.cpp/issues/47).

## The model names hide substantial additional weights

**MEASURED:** Official file manifests and safetensors headers give these totals. They are stored tensor payloads, not total runtime memory. The ASR files contain both input embeddings and output-head tensors; the numbers do not assume those can be aliased. TTS totals include the separate speech tokenizer, which is an acoustic codec rather than a text tokenizer.

| Official checkpoint | Stored tensor payload | Important components |
| --- | ---: | --- |
| Qwen3-ASR 0.6B | 1,876,017,152 bytes, 1.747 GiB | BF16 audio tower/projector 355.5 MiB; BF16 decoder, input embedding and output head make up the rest |
| Qwen3-ASR 1.7B | 4,698,434,816 bytes, 4.376 GiB | BF16 audio tower/projector 605.5 MiB; larger decoder, input embedding and output head |
| Qwen3-TTS 12Hz 0.6B Base plus codec | 2,511,515,780 bytes, 2.339 GiB | Main model BF16; codec F32; includes predictor and speaker encoder |
| Qwen3-TTS 12Hz 1.7B Base plus codec | 4,539,584,644 bytes, 4.228 GiB | Main model BF16; same F32 codec; larger talker and predictor |

Primary pinned artifacts: [ASR 0.6B](https://huggingface.co/Qwen/Qwen3-ASR-0.6B/tree/5eb144179a02acc5e5ba31e748d22b0cf3e303b0), [ASR 1.7B](https://huggingface.co/Qwen/Qwen3-ASR-1.7B/tree/7278e1e70fe206f11671096ffdd38061171dd6e5), [TTS 0.6B Base](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-0.6B-Base/tree/5d83992436eae1d760afd27aff78a71d676296fc), [TTS 1.7B Base](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-Base/tree/fd4b254389122332181a7c3db7f27e918eec64e3), [shared codec](https://huggingface.co/Qwen/Qwen3-TTS-Tokenizer-12Hz/tree/7dd38ad4e9bad454aae9cd937d0cd577604fe229).

**MEASURED:** In the official TTS Base payload, the following components are distinct:

| Component | 0.6B Base | 1.7B Base |
| --- | ---: | ---: |
| Text embedding | 593.5 MiB | 593.5 MiB |
| Code predictor including its embeddings/heads | 270.0 MiB | 334.0 MiB |
| Base speaker encoder | 16.9 MiB | 22.9 MiB |
| Other talker weights and text projection | 864.1 MiB | 2,728.2 MiB |
| Codec decoder | 436.1 MiB | 436.1 MiB |
| Codec encoder | 214.5 MiB | 214.5 MiB |

These sums come from header data offsets. Other runtimes can omit an unused encoder or store different quantization; the table is not a mandatory allocation recipe. Header snapshots and manifests are in `/tmp/ps4-audio-meta` for reproducibility during this research.

## Quantized artifacts already exist

**MEASURED:** The publisher's TTS GGUF repository contains both the talker and the shared codec. Listed totals below include both files, not merely the headline language model.

| TTS Base variant | Talker plus codec bytes | GiB |
| --- | ---: | ---: |
| 0.6B Q4_K_M | 883,879,808 | 0.823 |
| 0.6B Q8_0 | 1,283,766,112 | 1.196 |
| 0.6B BF16 | 2,200,696,672 | 2.050 |
| 1.7B Q4_K_M | 1,474,220,000 | 1.373 |
| 1.7B Q8_0 | 2,370,598,880 | 2.208 |
| 1.7B BF16 | 4,235,180,000 | 3.944 |

[Pinned TTS GGUF files](https://huggingface.co/Serveurperso/Qwen3-TTS-GGUF/tree/b7ee2e8c7459c3bea99da23e3d178125a7d1713c).

**MEASURED:** These are mixed formats. RVQ codebooks, sensitive projections, one-dimensional tensors and speaker tensors remain F32 where specified. Non-aligned convolution rows use F16. “Q4” does not mean every tensor uses four bits. The runtime loads the requested quantized files directly; it does not require keeping the original BF16 checkpoint beside a second quantized copy. [Quantization implementation](https://github.com/ServeurpersoCom/qwentts.cpp/blob/2edb35f87b709a070b2d5379f77e5c52a1daa585/tools/quantize.cpp), [format policy](https://github.com/ServeurpersoCom/qwentts.cpp/blob/2edb35f87b709a070b2d5379f77e5c52a1daa585/docs/ARCHITECTURE.md#model-conversion).

**MEASURED / REPORTED:** Another complete implementation, [CrispASR](https://github.com/CrispStrobe/CrispASR/tree/ad22a042c64e54598f5457854ba8ba20f7d96a6b), publishes ASR 0.6B Q4_K at 631,026,336 bytes, 0.588 GiB, and ASR 1.7B Q4_K at 1,490,915,200 bytes, 1.389 GiB. The 0.6B publisher changed its low-bit exports to retain the audio tower at Q8 after observing repetition and empty-output failures from a lower-precision tower on long recordings. Whole-pipeline quality must govern quantization. These are CrispASR artifacts; compatibility with a different converter/runtime must be checked, not assumed from the `.gguf` suffix. [0.6B files and correction](https://huggingface.co/cstr/qwen3-asr-0.6b-GGUF/tree/58bd3202f835f46b24b17142cb503b0860c737a5), [1.7B files](https://huggingface.co/cstr/qwen3-asr-1.7b-GGUF/tree/674df5d44b50a63e7102a18895ed20e3f91de301), [encoder regression issue 218](https://github.com/CrispStrobe/CrispASR/issues/218).

## Runtime memory is larger than those files

**MEASURED:** qwentts.cpp reserves a 4,096-position talker KV cache per batch slot. Both model sizes use 28 layers, eight KV heads and head dimension 128. Cache size is therefore `2 × 28 × 8 × 128 × 4096 × element_bytes`: **448 MiB with F16 flash-attention storage or 896 MiB with F32 storage**. The five-layer predictor's 16-position cache adds 0.313 or 0.625 MiB. The nominal 32K model context is not what this implementation reserves. [Allocation code](https://github.com/ServeurpersoCom/qwentts.cpp/blob/2edb35f87b709a070b2d5379f77e5c52a1daa585/src/pipeline-tts.cpp#L252), [cache implementation](https://github.com/ServeurpersoCom/qwentts.cpp/blob/2edb35f87b709a070b2d5379f77e5c52a1daa585/src/kv-cache.h#L69).

**MEASURED:** The codec adds streaming convolution state, an attention ring, graph buffers and optional reference snapshots. Its encoder stays unloaded until encoding is requested; the Base speaker encoder is also lazy. Precomputed voice latents from Strix can avoid loading those reference encoders on the appliance. This reduces residency but does not erase the speech decoder. [Codec lazy loading](https://github.com/ServeurpersoCom/qwentts.cpp/blob/2edb35f87b709a070b2d5379f77e5c52a1daa585/src/pipeline-codec.cpp#L92), [speaker lazy loading](https://github.com/ServeurpersoCom/qwentts.cpp/blob/2edb35f87b709a070b2d5379f77e5c52a1daa585/src/pipeline-tts.cpp#L201).

**MEASURED:** qwenasr.cpp allocates F16 KV for the input prompt plus the output reserve, at **112 KiB per position** for its 28-layer decoder. Roughly 13 audio-prefix positions per second mean a 20-second input plus a 512-token reserve costs about 86 MiB before frontend, encoder and graph buffers. This arithmetic is conditional on that input shape, not a measured memory peak. The encoder constructs a full sequence mask and runtime buffers grow with recording length even though the model uses windowed attention. Bound utterance length during qualification. [ASR KV type](https://github.com/ServeurpersoCom/qwenasr.cpp/blob/1680f455c20712d2fe3c4284ee412ed457ca42c8/src/kv-cache.h#L67), [allocation per request](https://github.com/ServeurpersoCom/qwenasr.cpp/blob/1680f455c20712d2fe3c4284ee412ed457ca42c8/src/pipeline-asr.cpp#L387).

**MEASURED:** Both GGML projects map source GGUFs and copy requested tensors to backend allocations. Clean file pages can be reclaimed under Linux pressure, while backend buffers and conversion staging still affect load peaks. qwentts.cpp retains mappings for lazy encoders and some embedding lookups. Measure PSS, clean file pages, GPU allocations and peak loading separately; simply adding virtual mappings to VRAM double-counts memory, while ignoring resident copies can hide a genuine peak. [Mapped loader](https://github.com/ServeurpersoCom/qwentts.cpp/blob/2edb35f87b709a070b2d5379f77e5c52a1daa585/src/gguf-weights.h#L79), [backend copying](https://github.com/ServeurpersoCom/qwentts.cpp/blob/2edb35f87b709a070b2d5379f77e5c52a1daa585/src/weight-ctx.h#L62).

**INFERRED:** A dedicated Linux speech console has a plausible memory route even with both 1.7B models quantized. Establish single-model peaks first, then combined residency and queueing. GPU VRAM and GTT consume the same physical GDDR5 budget; they are not extra memory above Linux RAM. No precise total or real-time performance is promised before console tests.

## Why the Strix implementations cannot simply move over

**MEASURED:** Gufo's snapshot [9faf2a84](https://github.com/gufo-org/gufo/tree/9faf2a84717aeb80930f9305f675f3c0c8dd3f40) explicitly validates the ASR 1.7B BF16 configuration and TTS 12 Hz 1.7B variants. Its ASR convolution directly uses wave32 BF16 WMMA intrinsics; its audio engines use HIP allocation and BLAS facilities. These are useful numerical references and host orchestration donors. They are not a GCN 1.1 backend. [ASR loader](https://github.com/gufo-org/gufo/blob/9faf2a84717aeb80930f9305f675f3c0c8dd3f40/src/models/qwen3_asr/loader.cpp#L179), [ASR WMMA convolution](https://github.com/gufo-org/gufo/blob/9faf2a84717aeb80930f9305f675f3c0c8dd3f40/src/models/qwen3_asr/hip/convolution.hip#L36), [TTS loader](https://github.com/gufo-org/gufo/blob/9faf2a84717aeb80930f9305f675f3c0c8dd3f40/src/models/qwen3_tts/loader.cpp#L179).

**MEASURED / REPORTED:** [antirez/qwen-asr at 92469425](https://github.com/antirez/qwen-asr/tree/924694251d9e0f18e5d86bbd06aa3ab5f870002d) offers a useful pure-C CPU reference. It has generic fallback kernels when AVX2 plus FMA are unavailable. Its default build uses `-march=native`, so compiling on Strix without a target override would be wrong for Jaguar. Its CPU implementation expands encoder weights to F32 and creates fused decoder copies: reported static totals are 2.770 GiB for 0.6B and 6.871 GiB for 1.7B, before recording-dependent buffers. The larger form is a poor co-resident audio default on 8 GB. Its HIP backend rejects wave64 and retains FP16 plus Q8 weight copies, so it is unsuitable unchanged for the target. [Architecture dispatch](https://github.com/antirez/qwen-asr/blob/924694251d9e0f18e5d86bbd06aa3ab5f870002d/qwen_asr_kernels_impl.h#L38), [memory documentation](https://github.com/antirez/qwen-asr/blob/924694251d9e0f18e5d86bbd06aa3ab5f870002d/README.md#cpu-memory-requirements).

**INFERRED:** Use an explicit Jaguar-compatible CPU build for a correctness baseline, and the paired Vulkan implementation as an acceleration candidate. Test four and eight CPU threads: qwentts.cpp currently uses half the logical CPU count, a heuristic intended for SMT machines; Jaguar has eight cores without SMT. [Thread heuristic](https://github.com/ServeurpersoCom/qwentts.cpp/blob/2edb35f87b709a070b2d5379f77e5c52a1daa585/src/backend.h#L27), [open thread-control PR 49](https://github.com/ServeurpersoCom/qwentts.cpp/pull/49).

## What Garlic already contributes to a native audio port

**MEASURED:** Garlic's current speech models are Parakeet TDT v3 and Chatterbox, not Qwen ASR/TTS. The source contains Q4 interleaved matrix kernels, row norms, attention, convolutions, nonlinearities, acoustic generation, audio output and memory sharing. Parakeet weights can be mapped GPU-readable in flexible memory. That is concrete reusable machinery. It does not implement Qwen's audio graphs merely because its text model is Qwen3.5. [Parakeet converter](https://github.com/leonardo-alegria/garlic-llm/blob/e8263d9cea086297d826092b668d5c86a89a793a/pc/convert_parakeet.py), [Chatterbox converter](https://github.com/leonardo-alegria/garlic-llm/blob/e8263d9cea086297d826092b668d5c86a89a793a/pc/convert_chatterbox_t3.py), [ASR flexible allocation](https://github.com/leonardo-alegria/garlic-llm/blob/e8263d9cea086297d826092b668d5c86a89a793a/chat/engine.c#L1431).

**INFERRED:** A native Qwen-ASR port needs the log-mel frontend, three-convolution stem, windowed encoder and projection, then the all-attention Qwen3 decoder with the exact prompt splice, norms, head dimension and RoPE. A Qwen-TTS port needs its dual text/codec prompt, 28-layer talker, five-layer per-frame code predictor, 16 codebooks, optional speaker encoder, and the SEANet/transformer/ConvNeXt/DAC codec including Snake and transposed convolution behavior. Existing Garlic kernels supply operations and dispatch examples; converters, graph execution, state and quality checks remain model work. [ASR architecture source](https://github.com/ServeurpersoCom/qwenasr.cpp/blob/1680f455c20712d2fe3c4284ee412ed457ca42c8/docs/ARCHITECTURE.md#component-architecture), [TTS architecture source](https://github.com/ServeurpersoCom/qwentts.cpp/blob/2edb35f87b709a070b2d5379f77e5c52a1daa585/docs/ARCHITECTURE.md#component-architecture).

**MEASURED:** An especially relevant Garlic community donor is [paultm214-wq at 68ded378](https://github.com/paultm214-wq/garlic-llm/tree/68ded3788d5bd36623cfd8160f625bba46ee1091). It adds Wyoming speech on port 10300 with Parakeet, Chatterbox and CPU wake words. It queues GPU work on the app's main thread, accepts PCM chunks for recognition and returns synthesized audio chunks. The ASR implementation accumulates an utterance and drops samples beyond its configured maximum; this is not unlimited streaming recognition. TTS's text stream is accumulated until stop before synthesis. The README reports reduced text context and speculative decoding when sharing memory with speech. Use it as an audio-server and memory-lifecycle donor, rather than evidence that newer Qwen models already run. [Wyoming server](https://github.com/paultm214-wq/garlic-llm/blob/68ded3788d5bd36623cfd8160f625bba46ee1091/chat/wyoming.c#L228), [GPU job execution](https://github.com/paultm214-wq/garlic-llm/blob/68ded3788d5bd36623cfd8160f625bba46ee1091/chat/wyoming_run.inc).

## API readiness and community work to track

**MEASURED:** qwenasr.cpp supplies `/v1/audio/transcriptions` and model listing, but its present server takes a complete WAV upload and holds an inference mutex. Output token callbacks do not make the endpoint live PCM input. [Server handler](https://github.com/ServeurpersoCom/qwenasr.cpp/blob/1680f455c20712d2fe3c4284ee412ed457ca42c8/tools/asr-server.cpp#L155), [open live-audio request](https://github.com/ServeurpersoCom/qwenasr.cpp/issues/1).

**MEASURED:** qwentts.cpp supplies `/v1/audio/speech`, PCM streaming, a voice registry and a C ABI. Incremental text input, framed streaming with stronger disconnect cancellation, runtime LoRA, and server authentication are separate open PRs rather than features to assume in this snapshot. [Incremental text PR 42](https://github.com/ServeurpersoCom/qwentts.cpp/pull/42), [framing and cancellation PR 45](https://github.com/ServeurpersoCom/qwentts.cpp/pull/45), [LoRA PR 43](https://github.com/ServeurpersoCom/qwentts.cpp/pull/43), [authentication PR 48](https://github.com/ServeurpersoCom/qwentts.cpp/pull/48).

**INFERRED:** Keep the NixOS gateway's client contract independent of whichever backend qualifies. It can send bounded WAV utterances for STT and complete clauses for TTS initially. A gateway cannot manufacture cancellation, stateful audio streaming or tool quality that the underlying backend lacks. Measure the behavior behind the API, including the codec and queue.

## Qualification sequence

All steps here are **INFERRED proposed experiments**, not tests already run.

1. Freeze engine and model revisions, including the custom GGML revision. On PS4 Linux record the kernel, Mesa/RADV version, Vulkan device feature output, wave/subgroup capabilities, physical memory, VRAM and GTT budgets. Build on compute for Jaguar, not with Strix-native CPU flags.
2. Start with one audio model and a short fixture. Compare CPU output and intermediate stages against the official or existing Gufo reference. Use the ASR stage-dump harness for PCM, mel, stem, encoder, hidden state and logits. For TTS compare seeded codebook sequences, codec output and waveform continuity; differences in sampling do not excuse broken preprocessing.
3. For STT test English, French and Japanese before expanding: clean speech, background noise, proper names and technical terms, silence, clipped speech, 5/20/60/145-second recordings and language forcing. Record WER/CER, language errors, repetition, blank outputs, finalization latency and real-time factor. Then separately test continuous input and streaming commit stability if supported by the chosen engine.
4. For TTS test 0.6B and 1.7B, Q8 before Q4, a named voice and the required Base clone mode. Record cold load, first playable audio, complete RTF, inter-chunk gaps, artifacts, language accuracy and termination. Test references precomputed on Strix and encoded locally as separate cases. Bound output duration independently from text length.
5. For Vulkan compare every pipeline stage against CPU. Successfully loading a model or producing codec tokens is insufficient: decode a whole waveform and transcribe/listen to it. Exercise the no-flash and clamp alternatives where justified; keep the chosen setting with its evidence.
6. Record peak loading memory and steady residency for each process. Include GPU buffers, host heap, clean mmap pages, staging, KV and codec state. Then load both services and test serial routing, overlapping requests, cancellation, queue pressure, model reload and repeated long utterances.
7. Run the full Ethernet gateway path and a sustained soak. Record wall power and temperature alongside service latency. Assign both speech roles to the second console only after the combined run meets Tom's actual latency and quality needs.

## Unknowns and proposed defaults

- The consoles' exact firmware and the qualified Linux driver stack remain unknown. Default: qualify audio on a working headless Linux image, using CPU correctness before Vulkan performance.
- Existing Qwen audio language, voice and latency requirements are not specified here. Default: use the current Strix services and Tom's representative recordings as the reference workload, without substituting vendor benchmark numbers.
- A single PS4's full-physical-memory GPU allocation path is being evaluated separately. Default: budget its physical GDDR5 once and avoid engines that retain unnecessary full-precision plus quantized copies.
- Audio quantization quality on Tom's tasks remains unmeasured. Default: compare BF16/reference, Q8 and Q4 rather than infer quality from file size or a short demo transcript.
- Co-resident STT and TTS throughput remains unknown. Default: test each capability separately, then jointly; use the NixOS gateway to keep the desired service contract stable while backend placement changes.
