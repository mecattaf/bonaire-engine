> Historical research snapshot, 27 November 2026. Private operator/harness locators were removed or replaced with portable placeholders. Original technical claims and superseded proposals are retained as research history. Current repository status, package manifests and qualification records take precedence. See [snapshot policy](README.md).

# Gufo for PS4: speech performance and an eight-hour prototype scope

27 November 2026. Scoping only: no implementation, build, model run, console/remote access or runtime change. Target is Gufo's service/API on a fully headless NixOS Slim over Ethernet, using GFX7 execution. The Strix Halo 128 GB machine supplies builds and numerical references. No Agency component is needed. Exact artifact and capability accounting remains in `QWEN3-AUDIO.md`; the estimates below do not replace measured console results.

The main conclusion is that ASR has a credible faster-than-realtime path, while Qwen TTS is much closer to the console's useful throughput budget. TTS 0.6B is the easier realtime candidate, but 1.7B remains worth measuring at published Q8 with the F32 codec. Eight hours can reasonably target complete working utterances, an honest performance ledger and a Gufo integration seam. It cannot guarantee realtime, full voice-mode parity, a missing PS4 driver stack, or a new HIP backend. Qwen ASR/TTS remain roster members alongside Gemma, Maple, Parakeet and the other selected models; prioritizing one quality lane within the timebox does not remove those extension slots.

## Known measurements, and what they calibrate

| Primary evidence | Reported measurement | What it actually establishes |
| --- | --- | --- |
| Garlic base PS4 CUH-1115A, issue 11 | Chatterbox T3 **4.26 ms/speech token**, about **235 tokens/s**; Qwen3.5-9B 34.9 text tok/s and code 42.7 with MTP | A useful same-console small-transformer calibration. T3 is one speech pipeline stage, not complete TTS RTF. |
| Garlic Qwen3.5 maintainer, issue 4 | Approximately **21 text tok/s without MTP**, versus 31–39 with it | Use non-speculative performance for weight-traffic comparisons. Multiplying speculative output speed by one full weight pass gives a misleading bandwidth number. |
| Garlic/Fanom Maple, issue 17 | Approximately **104 text tok/s**, 80 at 14K; prompt ingestion approximately 200 tok/s | Sparse selected-expert traffic and an optimized native engine. It does not imply a dense Qwen audio decoder will do 104 tok/s or that a prompt cache accelerates a new waveform's audio prefix. |
| Gufo existing gfx1151 BF16 ASR benchmark, 21 September | 15.05125-second English clip, 49 output tokens, **985.67 ms total**, **RTF 0.0655 / 15.27× realtime**; audio encoder 33.25 ms, text prefill/generation 944.25 ms | A strong fleet reference, with most time in the text stage. Dividing 49 by the total conflates prefill and generation, so it is not a standalone decoder benchmark. |
| Gufo existing gfx1151 BF16 TTS benchmark, 20 September | 64 frames / 5.12 seconds; CustomVoice **2.018 s, RTF 0.394, first PCM 201 ms**; VoiceDesign 2.024 s / 0.395 / 201 ms; Base ICL 2.234 s / 0.436 / 345 ms | Complete existing Strix pipeline comparison. Streaming begins with four frames, representing 320 ms of audio. These are not matched PS4 forecasts. |
| qwentts.cpp issue 47 | RX 550 2 GB Vulkan reportedly works, requires FP16 clamp; long text can exhaust codec memory | Old AMD compatibility evidence. **No elapsed time/output-duration pair or RTF is supplied.** |
| qwentts.cpp PR 45 author, RTX 2080 / Q8 talker+Q8 codec | First frame **56–59 ms**, **3.8–4.8× realtime** | A complete-pipeline implementation result on a much newer CUDA GPU, a different codec precision and an unmerged branch. Not a PS4 benchmark. |

Sources: [Garlic base report](https://github.com/leonardo-alegria/garlic-llm/issues/11), [maintainer's non-MTP result](https://github.com/leonardo-alegria/garlic-llm/issues/4#issuecomment-6914295266), [Maple report](https://github.com/leonardo-alegria/garlic-llm/issues/17), Gufo ASR benchmark [private local source locator omitted], Gufo TTS benchmark [private local source locator omitted], [RX 550 report](https://github.com/ServeurpersoCom/qwentts.cpp/issues/47), [RTX 2080 report](https://github.com/ServeurpersoCom/qwentts.cpp/pull/45).

Garlic's Chatterbox speech token represents 40 ms, or 25 tokens per audio second. Consequently its reported base T3 timing implies **0.1065 seconds of T3 compute per audio second**, roughly 9.4× realtime **for T3 only**. S3Gen/HiFT, text prefill, scheduling and playback are still additional. The source logs those stages separately, but no complete elapsed/output-duration pair was found in the inspected published README/issues. Similarly, Garlic's Parakeet source and reports establish working recognition and a 32-second configured limit, not a published whole-utterance RTF. "Up to 32 s" is input capacity, not recognition time. Preserve those missing cells rather than inventing comparable speech scores. [Chatterbox frame duration and stage logging](https://github.com/leonardo-alegria/garlic-llm/blob/e8263d9cea086297d826092b668d5c86a89a793a/chat/voice_tts.inc).

The native T3 GPU weight prefix is approximately 287 MB; reading it in 4.26 ms corresponds to about 67 GB/s of weight traffic. Garlic's approximately 4.069 GB Qwen weight prefix at 21 non-MTP tok/s corresponds to approximately 85 GB/s. These are useful calibrations, not hardware bandwidth measurements. For an initial generic Vulkan port I use an explicit **30–70 GB/s effective matrix-weight budget**, and **100–300 GFLOP/s useful batched computation**. The lower range allows driver, quantization, dispatch and shape inefficiency; it is a planning assumption, not a measured PS4 Vulkan result. Working ranges below are conditional on correct GPU offload. CPU fallback, driver faults or a numerical bug can be much slower or fail outright.

## ASR: token speed is only one part

For 0.6B, inspected dense decoder matrices contain 440,401,920 weights and the output head another 155,582,464. For 1.7B these are 1,409,286,144 and 311,164,928. The input embedding is accessed by row; do not scan its entire table or the entire audio encoder for each generated transcript token. The Q8 estimate uses 34 bytes per 32 matrix weights; BF16 uses two bytes per weight. Norms, activations, KV traffic and dispatch add work.

| ASR variant | Approximate dense bytes per generated text token | 176 GB/s weight-only ceiling | Conditional planning decoder rate |
| --- | ---: | ---: | ---: |
| 0.6B Unsloth Q8 | 0.633 GB | 278 text tok/s | **35–90 text tok/s** |
| 0.6B original BF16 / published BF16 graph | 1.192 GB | 148 text tok/s | **20–55 text tok/s** |
| 1.7B Unsloth Q8 | 1.828 GB | 96 text tok/s | **13–32 text tok/s** |
| 1.7B original BF16 / published BF16 graph | 3.441 GB | 51 text tok/s | **7–18 text tok/s** |

The ceiling column assumes perfect traffic and no other work; it is not an achievable performance claim. Published BF16 GGUFs let the PS4 evaluate the original precision candidate without a DIY quantization step; original safetensors remain the Strix reference. Both Unsloth files, including the matching audio mmproj, must be selected explicitly. Files and engine pins remain those in `QWEN3-AUDIO.md`.

Audio preprocessing, encoder and prompt ingestion are paid before transcript decoding. The convolution stem is approximately **4.2 GFLOP per input-audio second**. Encoder matrix work is approximately 4.5/7.9 GFLOP per input second for 0.6B/1.7B, before attention and projections. Approximately 13 audio-prefix positions per second add roughly **11.5/36.6 GFLOP per input second** of dense decoder prefill. The model therefore processes about 20/49 GFLOP per input second before transcript generation, under these simple matrix counts. This explains why an audio model's decoder tok/s alone is inadequate, even though the Strix benchmark's optimized encoder is very fast.

For a representative English/French recording, use **three output text tokens per audio second** as a stated workload assumption, and report the actual count. Proper names, numbers, punctuation, language and tokenizer segmentation can change it substantially. The useful relation is:

`elapsed ≈ fixed overhead + frontend/encoder/prefill time + output_tokens / decoder_rate`.

| ASR variant | Conditional whole-pipeline planning RTF for a 20-second clip | Approximate 20-second clip elapsed after commit | Warm five-second utterance finalization estimate |
| --- | ---: | ---: | ---: |
| 0.6B Q8 | **0.15–0.6** | **3–12 s** | **1–4 s** |
| 0.6B BF16 | **0.2–0.9** | **4–18 s** | **1.5–6 s** |
| 1.7B Q8 | **0.35–1.3** | **7–26 s** | **2.5–8 s** |
| 1.7B BF16 | **0.6–2.3** | **12–46 s** | **4–14 s** |

These deliberately broad **working estimates** combine the traffic rates, batched-work assumptions and fixed/dispatch overhead; they are not confidence intervals or source-reported results. Pure roofline arithmetic would be more optimistic, whereas an early mixed CPU/GPU pipeline can fall outside them. Short-utterance RTF is worse because startup/prefill overhead is less amortized. With uploaded WAV or Gufo manual commit, this work starts after commit; a model that catches up faster than realtime is not necessarily a subsecond conversational recognizer. Rolling ASR additionally pays re-encoding/rollback costs and needs its own test.

## TTS: fifteen predictor outputs are not fifteen full models

At 24 kHz with a 1,920-sample codec hop, one frame is **80 ms**, so uninterrupted speech requires **12.5 complete frames/s**. The talker runs once per frame. Both checkpoint sizes use the same five-layer, 1024-wide predictor containing **78,643,200 dense matrix weights**, plus fifteen small 2048-entry heads. The predictor resets per frame, pre-fills two positions together and runs fourteen single-position steps, yielding fifteen acoustic codes. It must not recompute the whole prefix for every code, and it does not run fifteen passes of the talker or waveform codec. [Predictor algorithm](https://github.com/ServeurpersoCom/qwentts.cpp/blob/2edb35f87b709a070b2d5379f77e5c52a1daa585/docs/ARCHITECTURE.md#code-predictor-mtp-head).

At published Q8, a talker step reads approximately **0.471 GB for 0.6B or 1.504 GB for 1.7B**, excluding unused full-table input embeddings. The predictor is approximately **1.287 GB/frame** for fifteen weight passes plus all fifteen heads. A conservative no-reuse allowance for the two-position prefill makes it 1.370 GB/frame. The 1.7B model also has a 2048→1024 input projection, adding roughly 0.033–0.036 GB/frame. Thus the transformer portion is approximately **1.76–1.84 GB/frame** for 0.6B and **2.82–2.91 GB/frame** for 1.7B.

At 176 GB/s those are only **96–100 / 60–62 frames/s weight-only ceilings**. They exclude the waveform decoder and every dispatch/attention cost. Realtime needs approximately **23 / 36 GB/s** just for these Q8 talker/predictor weights. At the explicit 30–70 GB/s working budget, these stages alone consume approximately **25–61 ms / 40–97 ms per 80 ms audio frame**.

The waveform decoder is substantial. Counting its convolution/linear MACs at each actual upsampling rate gives approximately:

| Waveform work | GMAC per generated audio second |
| --- | ---: |
| Eight-layer codec transformer | 0.734 |
| Pre-convolution and ConvNeXt upsamplers | 0.728 |
| DAC entry, transposed-convolution upsampling and output | 4.754 |
| DAC residual convolutions across the four output rates | **25.127** |
| Total | **31.343 GMAC/s**, or **62.686 GFLOP/s** counting a MAC as two operations |

The four DAC residual stages operate at 400, 2,000, 8,000 and 24,000 positions per audio second. Applying all codec weights at the original 12.5 Hz would miss this work; multiplying the entire codec by sixteen codebooks would also be wrong. At 100–300 GFLOP/s useful convolution throughput, the approximate five GFLOP/frame codec work takes **17–50 ms/frame**, before graph overhead. Including the talker and sixteen predictor positions, realtime requires about **106 GFLOP/s for 0.6B or 130 GFLOP/s for 1.7B**, plus elementwise, attention and memory costs. [Codec dimensions and DAC operations](https://github.com/ServeurpersoCom/qwentts.cpp/blob/2edb35f87b709a070b2d5379f77e5c52a1daa585/src/dac-decoder-v2.h), [ConvNeXt operations](https://github.com/ServeurpersoCom/qwentts.cpp/blob/2edb35f87b709a070b2d5379f77e5c52a1daa585/src/convnext-block.h).

| Complete published-Q8 talker + F32 codec candidate | Conditional steady complete-frame rate | Steady compute RTF | Warm first playable audio estimate | Approximate complete 10-second output generation |
| --- | ---: | ---: | ---: | ---: |
| 0.6B, precomputed/named voice | **5–18 frames/s** | **0.7–2.5** | **0.25–2 s** | **7.3–27 s**, including initial work |
| 1.7B, precomputed/named voice | **3.6–12.5 frames/s** | **1.0–3.5** | **0.4–3 s** | **10.4–38 s**, including initial work |

These are conditional working envelopes, with the upper throughput end requiring good codec execution and low predictor dispatch overhead. They explicitly allow an initial port to be slower than realtime. Long reference encoding, large text prefill, voice changes, model loading and contention are additional. Original BF16 TTS remains the quality oracle; these estimates do not silently turn it into a Q4 or Q8-codec service. The public pair includes the F32 codec file even though this runtime converts ordinary convolution kernels to F16 for its GGML execution path, as already documented in `QWEN3-AUDIO.md`.

For low latency prefer qwentts.cpp's stateful codec stream: it can emit after a frame. The inspected llama.cpp TTS helper copies approximately 1.18 GiB of projected token embeddings to host F32 and flushes regular codec output at 72 frames. That is **5.76 seconds of generated audio**; at the working RTF range it could delay first audio for several seconds or until EOS. It is not a 72-frame compute requirement imposed by the model. Row-only embedding retrieval and smaller stateful codec flushes are good later changes, but this eight-hour speech path can avoid both by choosing the existing qwentts C ABI. [llama helper](https://github.com/ggml-org/llama.cpp/blob/f89a243d53c741cecc2b3630e491de61f459294c/tools/mtmd/mtmd-helper-gen.cpp).

## A concrete Gufo integration path

Gufo already has `AsrServiceOptions::Runner` and `TtsServiceOptions::Runner` callbacks taking its request, cancellation check and result. TTS requests carry `on_audio(span<float>)`; ASR requests carry PCM16k or WAV plus a cumulative-text callback. CMake compiles no-HIP stubs when `ENGINE_ENABLE_HIP` is off. This is a real adapter seam, not a proposal to recreate all of Gufo's server behavior. ASR seam [private local source locator omitted], TTS seam [private local source locator omitted], TTS audio callback [private local source locator omitted].

Two useful increments fit the scope:

1. **First working executable plus facade.** Prove the published models with persistent `llama-server` ASR and/or `tts-server` processes bound to loopback, then adapt Gufo's public routes to the local worker. This isolates backend faults and keeps an independently runnable baseline. Do not launch a CLI and reload weights for every request. Model IDs, PCM encoding, error mapping, queue ownership and disconnect cancellation still need deliberate mapping. A facade cannot add cooperative cancellation that a worker ignores; cancellation may initially require stopping the dedicated worker and reporting a reload cost.
2. **Direct in-process adapter once the baseline works.** Wrap qwentts.cpp's `qt_*` C ABI inside Gufo's TTS Runner; pass Gufo's cancellation check to `qt_cancel_cb`, and float audio chunks directly to `on_audio`. This preserves Gufo's HTTP/SSE, manual-turn and sentence/clause segmentation behavior and avoids the standalone server's socket-buffer cancellation weakness. Update backend reporting, model metadata and variant validation: the current service defaults say `native-hip`/1.7B. Do not simply disable validation and retain those false labels. ASR can remain a local llama worker first, since Unsloth split files match that runtime; qwenasr.cpp's own C ABI requires its different single-file GGUF.

Two separately built GGML forks in one binary can create symbol/configuration conflicts. Keep one worker boundary if resolving this would consume the timebox. The minimal Gufo result is therefore a real Gufo service with a documented numerical backend, not a claim that Strix HIP kernels have been retargeted. The frontend stays on PS4; Strix supplies references/builds and is not a concealed inference fallback in the performance test.

The extension boundary should carry an explicit capability identity and audio contract:

| Participating extension | Identity and artifact contract | Gufo-side stream contract |
| --- | --- | --- |
| Qwen3-ASR | Distinct 0.6B/1.7B model IDs; revision and BF16/Q8; llama split text+audio-mmproj paths and declared numerical backend | WAV or normalized mono F32 PCM at 16 kHz internally; cumulative UTF-8 text callbacks; explicit manual-commit versus rolling capability, cancellation and timings |
| Qwen3-TTS | Size and Base/CustomVoice/VoiceDesign identity; talker+codec revisions/precision; required named voice or compatible reference latents/transcript | Mono F32 PCM at 24 kHz internally, 1,920 samples per full codec frame; Gufo converts to the declared PCM16 wire format; explicit EOS/error/cancel, voice capabilities and text-segmentation behavior |
| Parakeet and other roster members | Keep their own engine/model IDs and capability declarations; do not alias them to the Qwen extension because both transcribe | Normalize through Gufo's audio request/result contracts while retaining model-specific limits and streaming semantics |

This metadata is a bounded addition to the existing Runner/service seam. It does not require a new general plugin framework, and it does not force Gemma, Maple and every speech model to stay resident together. Health/readiness and `/models` should identify what the extension actually loaded and which pipeline stages it can execute.

## What to do in seven to eight hours

This is a proposed timebox with stop/go gates, not a completion-time forecast. It assumes the Slim already boots the intended headless NixOS image and exposes a usable Vulkan GPU over Ethernet. If that assumption fails, the platform lane must establish it first and the speech timing promise does not survive unchanged.

| Elapsed budget | Speech work | Parallel Strix work / gate |
| --- | --- | --- |
| 0–1 h | Freeze public artifacts and pins; define one 5-second and one 20-second English/French ASR fixture and one roughly 5-second TTS text per required voice mode. Check full-waveform baseline format and decide worker versus C-ABI seam. | Build Jaguar-safe CPU/Vulkan numerical runtimes and Gufo no-HIP frontend; record closure/artifact hashes. Existing 1.7B Gufo provides original-precision reference transcripts/waves. |
| 1–3 h | Bring up one complete ASR utterance and one complete TTS waveform on Slim, first independently of Gufo. Record cold load, total time, per-stage time and peak memory. A short 0.6B smoke can identify generic backend faults, but do not substitute it for the requested 1.7B quality lane. | Generate same-runtime CPU references, fixed codebook→waveform fixtures, and qwentts-compatible voice latents. Prepare existing official 0.6B references only if needed; no DIY quantization. |
| 3–5 h | Connect Gufo Runner/facade, validate language/voice metadata, streamed PCM and complete tails. Load the 1.7B candidates and time the same fixtures. | Rebuild small adapter fixes quickly; retain independent CPU/Strix outputs for numerical localization. |
| 5–6.5 h | Time one slot, warm requests; split ASR encoder/prefill/decode and TTS talker/predictor/codec. Try one evidence-selected runtime/backend change, retaining the original result. | Profile only the dominant failing/slow stage; compile one targeted fix or backend setting. |
| 6.5–8 h | Cancellation then immediate next request; bounded queue/oversize/error cases; repeated complete-waveform run; record limits and choose the next role. Check co-residency only if both solo runs pass. | Package reproducible binaries/config, evidence and remaining defects. Do not use the last hour on a broad new kernel suite. |

The two highest-value optimization candidates are **predictor matrix/dispatch overhead** and **DAC residual convolution/im2col**. The former repeatedly visits a small five-layer model with many host sampling boundaries; the latter accounts for roughly 80% of the codec's MACs. Measure their actual shares before choosing. ASR's separate useful opportunity is batching audio-prefix prefill and keeping the convolution/encoder on GPU; a CPU fallback can overwhelm any improvement in transcript decode tok/s. One or two shape-specific Vulkan fixes, graph-reuse corrections or dispatch reductions are plausible scoped work. A full GFX7 HIP translation, a new quantizer, cache requantization, full rolling ASR or same-utterance incremental TTS text are outside the initial commitment.

## Required thresholds versus chosen product targets

The **mathematical realtime thresholds** are TTS complete-frame throughput ≥12.5 frames/s and complete-pipeline RTF ≤1; ASR average RTF ≤1 is required to avoid unbounded backlog under continuous input. A chosen robustness margin is p95 steady TTS RTF ≤0.8 and no inter-chunk playback underruns. Faster-than-realtime ASR is insufficient to prove rolling input support or a low manual-commit delay.

Proposed **product targets**, not estimates: warm first playable TTS ≤1 s, five-second ASR finalization ≤2 s after commit, cancellation acknowledgment/device reuse ≤250 ms or a documented next-frame bound, then a successful immediate request. They are intentionally stricter than portions of the initial working envelope; missing them is an honest result, not an invitation to relabel a buffer as streaming. At least one full English and French utterance must preserve expected words/numbers, language, voice and EOS before a speed number is accepted.

For the first eight-hour output, require complete finite nonconstant waveforms, correct 24 kHz/sample count, no missing final words, no monotone device-loss workaround, cancellation/error distinguished from successful EOS, fixed-code codec comparison against CPU, and recorded source/model/backend pins. Seed equality does not require different floating-point samplers to emit identical codes. Measure actual output seconds, whole generation time, first PCM time and chunk gaps; never substitute talker code rate for complete audio RTF. Do not present a 32-second capacity limit, a stage self-test, the RX 550 compatibility report, or a source roofline as a successful PS4 benchmark.

## Unknowns and proposed defaults

- Unknown: current Slim Vulkan feature support, GPU clocks and effective bandwidth/compute. Default: treat the numerical ranges as conditional low-confidence planning estimates until the first complete on-device fixture.
- Unknown: a published Garlic Parakeet whole-utterance timing and complete Chatterbox RTF. Default: report only the sourced T3 4.26 ms/token calibration and measure the same input/output durations when actual comparison becomes possible.
- Default artifacts: Unsloth ASR Q8/BF16 split pairs and Serveurperso TTS Q8 talker/F32 codec at the pins already recorded in `QWEN3-AUDIO.md`; original BF16 checkpoints on Strix remain quality references. No DIY quantization or cache requantization.
- Default API scope: Gufo on PS4, manual-commit or bounded-WAV ASR, complete-clause TTS streamed as PCM, one slot; local persistent numerical workers first, direct TTS C-ABI Runner when the standalone waveform path is correct. No Agency, no hidden Strix inference in console timing.
- Default voice: a named CustomVoice for the initial codec smoke, plus a precomputed compatible Base ICL reference if cloning is required. Local reference extraction is a separate memory/latency measurement.
- Unknown: exact quality/latency priorities and simultaneous ASR/TTS demand. Default: preserve 1.7B comparison rather than silently adopting 0.6B; prove solo correctness before combined residence and serialize GPU admission initially.
- Success after eight hours is a reproducible full speech path and measured gaps, preferably exposed through Gufo. Realtime both ways, complete public API parity and platform bring-up from a nonworking Linux image remain unguaranteed.
