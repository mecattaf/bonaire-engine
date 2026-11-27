> Historical research snapshot, 27 November 2026. Private operator/harness locators were removed or replaced with portable placeholders. Original technical claims and superseded proposals are retained as research history. Current repository status, package manifests and qualification records take precedence. See [snapshot policy](README.md).

# Gufo for PS4: retained audio roster and quality/speed trials

27 November 2026. Read-only source and lightweight manifest review; no builds, model runs, console access, remote commands or runtime changes. The target remains fully headless NixOS on the friend's 8 GB Slim, then the two original consoles, with PCM carried over Ethernet. Existing findings in `QWEN3-AUDIO.md` and `/tmp/ps4-speech-throughput-scope-2026-11-27.md` remain the detailed Qwen accounting.

Keep Parakeet/Chatterbox as the working Garlic baseline, Qwen3-ASR/TTS at both sizes as separate quality/throughput candidates, and add **LiquidAI/LFM3-Audio-2B** as the current multilingual unified-audio candidate. Keep LFM2.5-Audio-1.5B as an English historical control. Select a deployment by measured language coverage, transcription accuracy, complete-waveform quality and latency. Release date and parameter count are insufficient selection rules.

This is preparation for a later audio extension or parallel reference work. It does **not** divide either full eight-hour track: A remains the Linux Garlic Qwen9B host port; B remains the Strix emulator/lab Bonsai adaptation. Prepare recipes/fixtures beside B only where that does not take its integration time; executing the audio comparison needs a subsequent choice.

## Compact trial roster

Stored artifact sizes below include the identified encoder/projector and codec components, but exclude metadata, runtime allocations, KV/state, staging, activations and OS memory. GiB means bytes / 2^30. Baseline files are Garlic's existing converted artifacts; the other candidates use published exports, without DIY quantization.

| Candidate | Task/quality role and EN/FR/JP coverage | Complete stored weight candidate | First comparison |
| --- | --- | ---: | --- |
| Garlic Parakeet TDT 0.6B v3 | STT baseline; EN/FR; JP unsupported by this model | Existing custom Q4: 355,340,032 B / 0.331 GiB | Baseline transcript, actual utterance elapsed and silence behavior |
| Garlic Chatterbox | Existing hybrid Multilingual V3 T3 + Turbo meanflow S3Gen/HiFT TTS; retain qualified EN/FR behavior; JP needs separate qualification | T3 + S3Gen: 407,989,632 B / 0.380 GiB, plus required voice assets | Complete waveform, pronunciation, prosody and speaker reference |
| Qwen3-ASR 0.6B | Transcription; EN/FR/JP; smaller candidate | Published Unsloth Q8 text + Q8 projector: 1,019,141,728 B / 0.949 GiB; original BF16 weights 1.747 GiB | Same clips as Parakeet, including languages Parakeet lacks |
| Qwen3-ASR 1.7B | Transcription quality candidate; EN/FR/JP | Unsloth Q8 pair: 2,520,744,288 B / 2.348 GiB; original BF16 weights 4.376 GiB | Accuracy gain versus 0.6B at measured finalization cost |
| Qwen3-TTS 0.6B | EN/FR/JP; Base cloning or CustomVoice | Published Q8 Base talker + **F32 codec**: 1,639,878,592 B / 1.527 GiB; original Base + codec 2.339 GiB | Smaller cloning and fixed-voice control |
| Qwen3-TTS 1.7B | EN/FR/JP; Base cloning, CustomVoice, or separate VoiceDesign checkpoint | Q8 Base talker + F32 codec: 2,726,711,360 B / 2.539 GiB; original Base + codec 4.228 GiB | Cloning/expressiveness gain versus 0.6B; keep modes separate |
| LFM2.5-Audio-1.5B | English ASR/TTS and speech conversation control | Official Q8 **four-file** set: 1,822,397,120 B / 1.697 GiB; F16 four-file set 3.103 GiB | Historical English control, after essential candidates |
| **LFM3-Audio-2B** | Multilingual unified ASR/TTS; EN/FR/JP; fixed male/female voice interface | Official Q8 main + Q8 sidecar: 2,150,048,544 B / **2.002 GiB**; BF16 pair 3.760 GiB | Multilingual fixed-voice/streaming alternative, separately from cloning |

Baseline sources: [Garlic Parakeet converter](https://github.com/leonardo-alegria/garlic-llm/blob/e8263d9cea086297d826092b668d5c86a89a793a/pc/convert_parakeet.py), [Chatterbox converter](https://github.com/leonardo-alegria/garlic-llm/blob/e8263d9cea086297d826092b668d5c86a89a793a/pc/convert_chatterbox_t3.py), and prior local artifact audit. Qwen sources and all five TTS checkpoint distinctions remain in [QWEN3-AUDIO.md](QWEN3-AUDIO.md). The current Unsloth publisher is `unslothai`; that relationship was verified against official Unsloth material in that audit. No verified Unsloth LFM audio export is substituted for LiquidAI's own exports.

## Exact LFM models and recipes

The current audio model is **LFM3-Audio-2B**, distinct from text-only LFM3-1.7B. It accepts 16 kHz audio and emits 24 kHz speech; multilingual ASR/TTS/translation covers 18 languages. Voice conversation and live ASR are currently English only. It also handles general audio questions, beyond transcription. LiquidCodec uses 12 tokens per 80 ms frame and supports streaming. [Official LFM3 audio card](https://huggingface.co/LiquidAI/LFM3-Audio-2B/blob/2d6c1f99c129b3ef07a8d168bc0ff08e2bdb93f1/README.md), [LiquidAI release](https://www.liquid.ai/blog/lfm3).

The current llama.cpp path supports LFM3's main model plus a single sidecar containing audio encoder, depthformer and waveform decoder. It exposes language and male/female voice selection, **not reference-voice cloning**. Realtime arrival/prefill and streamed output do not make this a full-duplex conversation engine: its documented flow responds after the user's turn. [Pinned TTS documentation](https://github.com/ggml-org/llama.cpp/blob/ca123ba76311290ec6ab041dd2058fed8d9f03d2/docs/multimodal/tts.md), [realtime server contract](https://github.com/ggml-org/llama.cpp/blob/ca123ba76311290ec6ab041dd2058fed8d9f03d2/tools/server/server-realtime.h).

Pin LiquidAI's GGUF repository to `39670cb5c42e9c4bfe046519ba7ffbe47f9552ad`. The first public Q8 pair is:

| File | Exact bytes | Manifest SHA-256 |
| --- | ---: | --- |
| `LFM3-Audio-2B-Q8_0.gguf` | 1,846,236,704 | `d4e36902ba8f0ee7b333596030a59d650f88ac76660b4d9ba5ff77c3c2258fc0` |
| `mmproj-LFM3-Audio-2B-Q8_0.gguf` | 303,811,840 | `2b6648b1fd48af16aa0877b0592b144d15070783673e038a379fdbc51d40e365` |
| Optional `mmproj-LFM3-Audio-2B-BF16.gguf` | 570,846,400 | `683b3648484cb5b0bf06185eac8be37b1a9bff03591360641248bd482119afc1` |

Q8 main + BF16 sidecar totals **2,417,083,104 B / 2.251 GiB** and isolates sidecar precision without inventing a quantization. Original main plus nested audio tokenizer safetensors total **4,151,872,860 B / 3.867 GiB**. These are artifact totals, not measured RAM peaks. [Pinned published files](https://huggingface.co/LiquidAI/LFM3-Audio-2B-GGUF/tree/39670cb5c42e9c4bfe046519ba7ffbe47f9552ad), [original files](https://huggingface.co/LiquidAI/LFM3-Audio-2B/tree/2d6c1f99c129b3ef07a8d168bc0ff08e2bdb93f1).

LFM2.5's official Q8 recipe requires main **1,246,253,280 B**, mmproj **293,443,936 B**, tokenizer **76,957,632 B**, and vocoder **205,742,272 B**. Its special Liquid audio runner and four-file command are distinct from LFM3's current two-file integration. The recipe's `--tts-speaker-file` points to its tokenizer component; that argument is not evidence of cloning. Pin repository `7d525f883a077e20afb782f2ff618edcae0e39e4`. [Official four-file instructions](https://huggingface.co/LiquidAI/LFM2.5-Audio-1.5B-GGUF/blob/7d525f883a077e20afb782f2ff618edcae0e39e4/README.md), [original English model](https://huggingface.co/LiquidAI/LFM2.5-Audio-1.5B/blob/95d7e5a0ca706151aa7b7989275a902007a04cbe/README.md).

## What published quality evidence supports

LiquidAI's shared table reports English ASR WER **6.23 for LFM3 versus 6.13 for LFM2.5**, while English TTS UTMOSv2 improves **3.83 versus 3.22**. LFM3's nine-language FLEURS mean is 6.03 WER/CER. Its evaluation uses different audio sampling settings from its recommended generation defaults. Thus a newer model improves one reported axis while slightly regressing another; these are vendor results, not quantized PS4 results. [Evaluation definitions and settings](https://huggingface.co/LiquidAI/LFM3-Audio-2B/blob/2d6c1f99c129b3ef07a8d168bc0ff08e2bdb93f1/README.md#benchmarks).

A common English evaluator does compare Qwen3-ASR-1.7B and Parakeet v3 across AMI, Earnings22, GigaSpeech, LibriSpeech clean/other, SPGISpeech, TED-LIUM and VoxPopuli. Its own table gives average WER **5.82 versus 6.36**, but VoxPopuli favors Parakeet **6.10 versus 6.33**. Its normalizer differs from Open ASR Leaderboard; its introductory imported scores are a different table. This supports a quality candidate, not a universal ordering or a Q8/PS4 speed claim. [ASR Consilium authors' results, pin d63cccee](https://github.com/ZFTurbo/asr_consilium/blob/d63ccceead599455ea464cd3e5de22a76bbd3715/README.md#results-for-different-datasets).

A primary multi-domain Qwen3-TTS/Chatterbox study reports that conditioning and domain change the outcome: ICL better preserves timbre with correct reference transcripts, while transcript errors degrade it; objective and listener rankings can disagree. Its abstract does not establish the exact checkpoint/precision used here. Use it to justify domain fixtures, correct clone transcripts and listening tests, not an unverified numerical ranking. [Beyond the Benchmark: Conditioning, Domains and Failure Modes of Qwen3-TTS](https://arxiv.org/abs/2610.23678).

No inspected primary comparison measures all these exact artifacts, modes and complete pipelines on the same PS4. In particular, Garlic's published **4.26 ms Chatterbox T3 token** is one stage; 40 ms/token implies T3-only RTF 0.1065, before S3Gen/HiFT. No complete Garlic Parakeet or Chatterbox RTF pair was found. [Native stage report](https://github.com/leonardo-alegria/garlic-llm/issues/11). LiquidAI's roughly 87× realtime claim is **codec-only on one Apple M4 Max CPU thread**, and its 50 ms claim is first token, not PS4 first playable speech. [Publisher performance scope](https://huggingface.co/LiquidAI/LFM3-Audio-2B/blob/2d6c1f99c129b3ef07a8d168bc0ff08e2bdb93f1/README.md#streaming-performance).

Prior Qwen planning envelopes remain conditional arithmetic: ASR Q8 0.6B RTF 0.15–0.6 and 1.7B 0.35–1.3 for a 20-second clip; complete TTS Q8/F32 0.6B RTF 0.7–2.5 and 1.7B 1–3.5. These are unmeasured working ranges, not acceptance results, and establish no LFM forecast. Preserve Gufo's existing Strix BF16 numbers as references rather than extrapolating its GPU ratios.

## Gufo extension seam and a bounded comparison

Keep model identities in the roster and attach truthful capabilities: `parakeet-stt`, `chatterbox-tts`, `qwen3-asr`, `qwen3-tts`, `lfm3-audio`, with LFM2.5 as an optional control. Gufo's request runners can share queueing, cancellation, PCM transport, resampling and result/error framing. Each extension must still supply its own tokenizer, frontend/encoder, predictor/codec, model-state lifetime and exact artifact recipe. Do not transplant Strix HIP kernels merely to reuse Gufo's API.

For the Qwen recipe retain Unsloth's split ASR artifacts and Serveurperso's TTS Q8 talker/F32 codec, at the pins in the detailed report. Existing qwentts stateful codec streaming avoids the previously audited llama Qwen helper's approximately 1.18 GiB host F32 text-table copy and 72-frame/5.76-second regular flush. LFM3 is a different graph and recipe; do not assume those Qwen-specific implementation costs apply to it. Garlic's Wyoming fork is a PCM/server and lifecycle donor, with buffered utterance STT and text accumulated until stop, not proof of all incremental modes. [Audio transport donor](https://github.com/paultm214-wq/garlic-llm/tree/68ded3788d5bd36623cfd8160f625bba46ee1091).

Prepare a small fixed trial pack, with hashes, transcripts, seed/settings and original-precision Strix references. Run models one at a time first; keep model load, warm inference, codec time and end-to-end elapsed separate. Two 1.7B originals already total 8.604 GiB before runtime; public Q8 ASR + Base TTS artifacts total 4.887 GiB before KV/state/scratch. Do not promise co-residency from file sizes.

| Trial | Inputs and scoring | Record |
| --- | --- | --- |
| STT | Identical 5/20/60-second EN/FR/JP recordings; clean/noisy, names, dates, numbers, code-switching and silence | WER for EN/FR, CER for JP; exact names/numbers; hallucinations; complete elapsed/audio seconds; post-commit finalization; partial revision behavior |
| Fixed-voice TTS | Same short/long EN/FR/JP texts, questions, punctuation, numerals and final-word checks | Time to first **playable PCM**, complete RTF, inter-chunk gaps, intelligibility and blind listener prosody/naturalness |
| Cloning | Same consented reference, verified transcript; Qwen Base and baseline clone mode; separate precomputed/local encoding cases | Timbre similarity, speaker consistency, transcript sensitivity and complete waveform quality; do not rank LFM's fixed voices as failed clones |
| Lifecycle/streaming | EOS, silence, empty input, cancellation during load/generation, next request, short/long output, several chunks | Finite nonconstant PCM, correct rate/sample count, no missing tail/words, no stale output, no growing residency, cancellation distinct from success |

Score unsupported languages as coverage gaps, outside that model's WER mean. Define resampling and loudness consistently, retaining the original waveform for inspection. For TTS, choose a blinded paired preference rather than ranking by an ASR transcript alone. Report p50/p95 over repeated fixed fixtures and peak shared GDDR5 accounting, including load peaks. Realtime requires complete TTS RTF ≤1 and, for Qwen, ≥12.5 **complete waveform frames/s**; a p95 RTF ≤0.8 margin and warm TTFA ≤0.5 s are proposed product targets, not measured capabilities. Manual-upload ASR finalization and live recognition need separate metrics.

## Unknowns and proposed defaults

- No matched PS4 quality/speed results exist for this complete roster. Default: retain all entries; first compare the working Garlic baseline and Qwen 0.6B/1.7B, with LFM3's exact two-file recipe ready for a subsequent module.
- LFM3's PS4 activation/load peaks and Vulkan operator coverage are unqualified. Default: official Q8 pair first, Q8 main/BF16 sidecar as the public higher-precision control; original precision on Strix. No custom requantization.
- Language and voice quality depend on domain, reference and decoding settings. Default: EN/FR/JP task-specific comparisons, correct ICL transcripts, fixed voices and cloning scored separately; preserve both sizes if the best latency and best quality choices differ.
- No extra afternoon allocation is assumed. Default: keep both main A/B lanes at eight hours and prepare only source recipes/reference fixtures in parallel or defer execution to the next audio module.
