> Historical research snapshot, 27 November 2026. Private operator/harness locators were removed or replaced with portable placeholders. Original technical claims and superseded proposals are retained as research history. Current repository status, package manifests and qualification records take precedence. See [snapshot policy](README.md).

# Model roles and operating ranges for the NixOS PS4 fleet

27 November 2026. **REPORTED requirements:** Headless NixOS, Ethernet through the BE550, inference APIs behind the existing NixOS gateway, and access to nearly all of each console's 8 GB physical GDDR5. Tom's two first-generation 500 GB consoles are the permanent fleet. The friend's Slim is a prototype, not a third permanent worker. Dual boot is acceptable: Orbis can remain on disk while NixOS owns the running machine. Bonsai 2.5 retains its published PTQ representation, FP16 KV and FP32 recurrent state; further model or cache quantization is excluded.

**SOURCE-DERIVED** means inspected code, artifact metadata or arithmetic from the research reports. **REPORTED** means an author's results. **INFERRED** means a deployment hypothesis requiring hardware and task qualification. No console, model, build or runtime test ran in this lane.

The added Gemma 4 E4B and 12B candidates are detailed in [GEMMA.md](GEMMA.md), using Unsloth releases by default. The current integrated shortlist and three optimization priorities are in [THEORETICAL-LIMITS.md](THEORETICAL-LIMITS.md).

## The useful operating profiles

**INFERRED:** The strongest default fleet profile is one dedicated text node and one speech node. Keep Bonsai resident on the first; qualify speech recognition and synthesis separately on the second before loading them together. Short typed decisions and embeddings are optional bounded jobs, placed where measured spare capacity exists. They should not consume the narrow headroom reserved for the principal text model by default.

**INFERRED:** A second operating profile is two replicas of the same text model for prompt variants or independent jobs. Each console then owns one request and its continuation. Switching the second node between speech and text is a measured model lifecycle operation, with cold-load latency and queue draining. Two consoles do not supply three permanently available, independent full-memory appliances.

| Role | Useful initial operating range | Qualification determines |
| --- | --- | --- |
| Principal text appliance | Published Bonsai 2.5 PTQ, one live sequence, 16K FP16 KV baseline | Task quality, cold/warm prefill, sustained decode, usable context after complete memory accounting |
| Larger text context branch | Same weights and precision, 32K after allocation/scratch/embedding-placement optimization | Whether complete memory and useful latency fit, without truncation or hidden precision changes |
| Speech appliance | One qualified STT and one qualified TTS pipeline; short utterances, bounded output | Checkpoint size, published audio precision, languages, real-time factor and combined peak memory |
| Typed decision service | Text-only d3-edge/lite or d1-2B; short bounded requests | Label quality, calibration, whole-prompt activation peaks and latency |
| Embedding sidecar | Text-only EmbeddingGemma 2 with bounded batches and input length | Retrieval quality, memory interference and whether the gateway already supplies the capability |
| Prompt-variant fleet | Two independent one-sequence replicas | Aggregate useful answers per minute, per-answer latency, diversity and prefix reuse |

Every row is **INFERRED**. It identifies a useful test envelope, not an achieved PS4 speed or service configuration.

## What Garlic demonstrates and what transfers

**SOURCE-DERIVED:** The supplied prelude's demonstrated 20B-A1B model is **DeepGrove Maple-Preview**. Its pinned model card and fork converter identify it explicitly. This report uses that name for the demonstrated opening to larger sparse models; it does not invent a separate model named “Ouverture.” [Maple configuration](https://huggingface.co/deepgrove/maple-preview/blob/ac1ddd79d2b5cb4406f5d2bebdf95406ce505a07/config.json), [Garlic Maple converter](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/pc/maple/convert_maple.py).

**SOURCE-DERIVED:** Garlic's Qwen3.5-9B baseline uses mixed Q3 gate/up matrices and custom Q4 layouts, a streamed input embedding, a separate MTP head, carefully budgeted state, and prompt/decode kernels chosen for the PS4. Its resident weight prefix is 3,880.148 MiB, with another 545.625 MiB of input embeddings on disk. Those are different quantities from a generic 9B Q4 file. [Checked-in index and loader](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine.c#L303), [converter](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/pc/convert_9b_q4s.py).

**INFERRED:** Transfer that methodology: inspect the exact graph and representation, retain packed weights, distinguish prefill from decode, stream input embeddings only when useful, budget transient memory, and verify every optimization against a reference. Transfer neither Orbis's application limit nor unrelated numerical compromises into the mandatory Linux target. The published Bonsai representation is already the chosen numerical contract.

**REPORTED:** The native maintainer's Qwen MTP improvement and the fork's approximately 104-token/s Maple result demonstrate effective hardware-specific work. They do not predict a Linux backend's performance, a different quantization's quality, or cold long-prompt latency. Maple's author also describes limited agentic post-training. Use it as a reasoning/throughput comparison, not evidence that parameter count or decode speed alone selects the best coding appliance. [Maintainer Qwen discussion](https://github.com/leonardo-alegria/garlic-llm/issues/4), [Maple fork report](https://github.com/leonardo-alegria/garlic-llm/issues/17), [Maple model card](https://huggingface.co/deepgrove/maple-preview/blob/ac1ddd79d2b5cb4406f5d2bebdf95406ce505a07/README.md).

## Bonsai 2.5 as the principal text appliance

**SOURCE-DERIVED:** The exact PTQ1_0 artifact is 5,993,834,848 bytes; its tensor payload is 5,705.561 MiB. Its graph has 64 layers, including 16 full-attention layers and 48 DeltaNet layers. FP16 KV grows by 64 KiB per token. One FP32 recurrent matrix state adds 144 MiB and convolution history approximately 5.625 MiB. [Published artifacts](https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-GGUF), [consistent Prism graph and backend revision](https://github.com/PrismML-Eng/llama.cpp/tree/43f31f400c66dd44ce52a044119db77c271fed06).

| One-sequence capacity input | Weights, state and KV subtotal | Meaning |
| --- | ---: | --- |
| 16,384 positions, all weights resident | 6,879.19 MiB | Leaves a meaningful but finite budget for Linux and all working memory |
| 32,768 positions, all weights resident | 7,903.19 MiB | Leaves almost no complete-system headroom in the current memory-map envelope |
| 32,768 positions, input embedding read by row | 7,637.95 MiB | Saves 265.23 MiB without changing values; still a tight engineering branch |

These are **SOURCE-DERIVED tensor subtotals**, not complete process peaks. They exclude kernel/runtime, GPU command and staging allocations, prefill activations and snapshots. The loader's 128 MiB server carveout advertises roughly 8,046 MiB ordinary RAM before those costs. More physical-memory access does not make every byte available to model tensors. The separate memory and Linux-GPU reports detail the driver controls and complete envelope.

**INFERRED:** One live sequence with 16K is the credible first operating point. Keep the original file and FP16/F32 state. Raise context through smaller verified boot reservations, bounded prefill scratch, avoiding duplicate buffers and snapshots, and optional input-embedding placement. The untied output head remains required every generated token; it is not equivalent to reading one input row.

**INFERRED:** Concurrency on this node should initially mean a bounded queue, not multiple active sequences. A second divergent sequence needs additional state and cache even when weights are shared. Prefix snapshots also consume capacity. Two independent full-memory replicas give a cleaner first experiment in parallel prompt variants than attempting to squeeze several live Bonsai sessions into one console.

**SOURCE-DERIVED:** Prism Vulkan already implements PTQ and the required Hadamard transforms with scalar paths; the PS4 Linux audit identified RADV/TTM heap controls and a GFX7 route without modern matrix cores. Therefore the initial implementation can test an existing complete numerical graph, while a later DRM/Garlic backend can target measured bottlenecks. Successful source inspection is not a complete PS4 operator or allocation test. [Prism PTQ pipelines](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/ggml/src/ggml-vulkan/ggml-vulkan.cpp#L2195).

## Maple and Qwen baselines as role comparisons

**SOURCE-DERIVED:** Maple's published TQ1_0/Q4-head GGUF has approximately 4.636 GiB of tensor payload, including a 593.5 MiB F16 input embedding. Its six global-attention layers grow FP16 KV by 12 KiB per token; the inspected fork's sliding rings add 20.25 MiB. This gives 212.25 MiB KV at 16K and 788.25 MiB at 64K, before snapshots and other working buffers. The native engine currently hardcodes a 16K limit even though the model advertises 128K. Linux has an upstream Maple graph; larger context remains a backend and quality test. [GGUF identity](https://huggingface.co/deepgrove/maple-preview-GGUF/tree/f5466f918e0c50cdb9d4d47a6f35813509a42a30), [upstream graph](https://github.com/ggml-org/llama.cpp/blob/ed2153e708de813c35559102aed43b3085179c27/src/models/maple.cpp).

**SOURCE-DERIVED:** Raw GGUF tensors minus that input embedding total 4,153.953 MiB. The native converter also casts routers from F32 to F16, saving another 24 MiB, for approximately 4,129.953 MiB before alignment. Keep those two representation budgets separate. This existing Maple conversion choice is not a proposed precision change for Bonsai.

**INFERRED:** Maple is the more spacious comparison for sparse reasoning and throughput: resident experts avoid SSD expert faults, while only routed experts participate in each token's work. Its limited agentic training and exact task behavior still matter. A model with 1B active parameters is not a 1B memory object; all retained experts, dense layers and head consume storage. Avoid treating this baseline as an instruction to replace the selected Bonsai target.

**INFERRED:** The mixed Q3/Q4 Qwen3.5 appliance is the mature implementation reference for an ordinary text service, including MTP acceptance, warm-prefix behavior and numerical parity. Its smaller graph and cache can make it useful as a controlled comparator. Evaluate output usefulness, prompt ingestion and serving behavior on the same jobs as Bonsai and Maple. Neither nominal 9B/20B/27B size nor a short decode headline selects the winner by itself.

## Speech choices on the second permanent console

**SOURCE-DERIVED / REPORTED:** Parakeet TDT v3 already has a PS4 implementation in Garlic and a network-speech donor using Wyoming. It provides a valuable baseline for the languages and tasks it covers. Qwen3-ASR offers a different language roster and a speech-LLM architecture with additional prompt/generation costs. “Newer” does not establish better transcription or lower latency for Tom's recordings. Compare against both the existing PS4 Parakeet implementation and his current Strix Qwen service. [Native Parakeet converter](https://github.com/leonardo-alegria/garlic-llm/blob/e8263d9cea086297d826092b668d5c86a89a793a/pc/convert_parakeet.py), [Wyoming donor](https://github.com/paultm214-wq/garlic-llm/tree/68ded3788d5bd36623cfd8160f625bba46ee1091), [Qwen ASR](https://github.com/QwenLM/Qwen3-ASR).

**SOURCE-DERIVED:** Actual complete audio file/tensor envelopes are:

| Candidate pair | Combined stored payload or files | Constraint |
| --- | ---: | --- |
| Original ASR 0.6B plus original TTS 0.6B Base and F32 codec | 4.086 GiB tensor payload | Plausible capacity baseline, with KV and working memory still additional |
| Original ASR 1.7B plus original TTS 1.7B Base and F32 codec | 8.604 GiB tensor payload | Naive full co-residency exceeds physical memory before runtime |
| Published Q8 ASR 0.6B plus published Q8 TTS 0.6B and codec | 2.133 GiB of files | Candidate only after the selected precision and task quality are qualified |
| Published Q8 ASR 1.7B plus published Q8 TTS 1.7B and codec | 4.542 GiB of files | Leaves a meaningful runtime budget, but loading peaks and interference need measurement |

The Q8 ASR files here are [CrispASR's 0.6B](https://huggingface.co/cstr/qwen3-asr-0.6b-GGUF/tree/58bd3202f835f46b24b17142cb503b0860c737a5) and [1.7B](https://huggingface.co/cstr/qwen3-asr-1.7b-GGUF/tree/674df5d44b50a63e7102a18895ed20e3f91de301); the TTS files are [Serveurperso's release](https://huggingface.co/Serveurperso/Qwen3-TTS-GGUF/tree/b7ee2e8c7459c3bea99da23e3d178125a7d1713c). They have model-specific runtime contracts. The Q8 rows identify existing choices, not permission to silently quantize or substitute audio models. The original-payload rows include stored tensors that an optimized runtime might avoid loading or might alias only after verifying numerical identity.

**SOURCE-DERIVED:** The paired qwentts.cpp implementation reserves another 448 MiB of FP16 talker KV per slot with flash attention, or 896 MiB at F32 without it. Its predictor has its own small cache and the codec has persistent convolution/attention state and graph buffers. qwenasr.cpp uses 112 KiB of FP16 KV per prompt/output position, with roughly 13 audio-prefix tokens per second. Neither “0.6B” nor “1.7B” is a complete memory budget. [TTS allocations](https://github.com/ServeurpersoCom/qwentts.cpp/blob/2edb35f87b709a070b2d5379f77e5c52a1daa585/src/pipeline-tts.cpp#L252), [ASR allocations](https://github.com/ServeurpersoCom/qwenasr.cpp/blob/1680f455c20712d2fe3c4284ee412ed457ca42c8/src/pipeline-asr.cpp#L387).

**INFERRED:** A sensible speech sweet spot is bounded conversational utterances and one active GPU job initially. Keep STT and TTS resident only after their combined peak fits. Precompute reference voice latents on Strix when appropriate to avoid loading reference encoders on the PS4. For both original 1.7B pipelines, sequential residency or a separately engineered zero-duplication/embedding-streaming route is more honest than declaring both fit from their names. If the chosen original precision is mandatory, do not silently choose Q8 to make the table fit.

**INFERRED:** Qualify the current GGML CPU/Vulkan audio ports as the shortest Linux route. A native-style GCN port is an optimization option, using Garlic's dispatch and matrix/convolution machinery. Qwen TTS still needs its talker, per-frame code predictor and complete codec; successful text-token generation is insufficient. Record speech task accuracy, first audio, full real-time factor, cold load and long-utterance memory separately. The audio report contains the component ledger and precise experiment sequence.

## Small decision and retrieval jobs

**SOURCE-DERIVED:** d3-edge Q8 is 806,232,480 bytes, d3-lite Q8 1,082,017,408 bytes, and d1-2B Q8 1,846,240,576 bytes before optional projectors. Current llama.cpp provides typed `/v1/systemone` requests. These answer choices, scores or yes/no questions rather than generating chat text. Noncausal prompts must fit the required complete microbatch, so long inputs can demand substantial temporary memory despite small weights. [Decision interface](https://github.com/ggml-org/llama.cpp/blob/ed2153e708de813c35559102aed43b3085179c27/tools/server/server-decision.h), [decision API limits](https://github.com/ggml-org/llama.cpp/blob/ed2153e708de813c35559102aed43b3085179c27/tools/server/README.md#post-v1systemone-typesafe-compatible-system-one-api).

**INFERRED:** Their operating sweet spot is short explicit questions about a bounded state: routing, triage or comparing a few candidate results against criteria. Test labelled examples and calibration at the deployed precision. Treat d1's packed question sets as their own trained behavior; adding or changing the questions can change answers. Do not add an always-on local model gate to work scheduling merely because this capability exists.

**SOURCE-DERIVED / INFERRED:** Text-only EmbeddingGemma 2 Q8 is about 0.289 GiB, with an intended 8K input limit and a bidirectional embedding graph. It is an optional retrieval sidecar if that work belongs on the console. A small file does not justify placing it beside nearly full-memory Bonsai; use bounded CPU work or a quieter speech node only if measured interference is acceptable. LFM3's small text graph is another specialized-task option, but its publisher discourages agentic coding and difficult multistep reasoning. Neither is a substitute for the requested principal model. [Embedding artifact](https://huggingface.co/ggml-org/embeddinggemma-2-GGUF/tree/6ea3e3a309d12a4779cfda98b8c19800d2d5da71), [LFM3 task guidance](https://docs.liquid.ai/lfm/models/lfm3-1.7b).

## Concurrency and the 500 GB disks

**INFERRED:** Start with one active request per console and bounded gateway queues. For variants, send one to each replica and preserve host affinity for continuations. Keep shared system/tool text identical and vary the intended instruction or sampling setting deliberately. Two identical greedy requests do not create useful diversity. Measure total useful completions per minute alongside per-result latency; parallel work is useful only if quality remains sufficient.

**SOURCE-DERIVED:** Current llama-server has multiple slots, parent-prompt fanout and some prefix-sharing mechanisms. Those do not establish zero additional recurrent or cache memory. A second process normally duplicates backend model allocations, while divergent slots need separate writable state. Hybrid checkpoints also have stricter edit/rewind behavior than pure attention. [Current parent fanout](https://github.com/ggml-org/llama.cpp/blob/ed2153e708de813c35559102aed43b3085179c27/tools/server/server-context.cpp#L4739).

**INFERRED:** The 500 GB disks are ample for retaining the selected release artifacts, known-good revisions and bounded data. Their capacity is not active model memory. Hold the principal text model resident to avoid repeated cold loads; measure the installed disks before assuming SSD-class latency. Disk checkpoints can retain inactive conversations and model files, but do not enlarge the active FP16 KV window. Keep weights outside repeated NixOS image generations and use checksums and stable service paths.

**INFERRED:** Qualify the software process on the friend's Slim, then repeat driver, memory, Ethernet, thermal and task checks on both originals. Sales region does not select a model roster or guarantee a southbridge profile. A prototype receipt establishes the method; permanent-node receipts establish the fleet's usable operating points.

## Unknowns and proposed defaults

- The demonstrated 20B-A1B reference is Maple-Preview. Default: retain that exact artifact identity when discussing the opening to larger sparse models.
- The largest usable context depends on complete peak allocations and latency. Default: published Bonsai 2.5 PTQ, FP16 KV, FP32 recurrent state, one 16K sequence, then a quality-preserving 32K allocation branch.
- Audio precision and target latency remain choices to qualify. Default: compare the original and existing published Q8 artifacts explicitly, starting one pipeline at a time; never silently substitute them.
- The best permanent role for the second node depends on demand. Default: speech specialization, with two-text-replica operation as an explicit alternative profile for parallel variants.
- Small sidecars may interfere with speech or consume text headroom. Default: add only a needed capability with measured peak memory and bounded admission.
- No source establishes PS4 speeds for the new Linux roster. Default: report hardware results only with exact artifacts, kernels, cache state, prompt/audio lengths, numerical settings and end-to-end quality checks.
