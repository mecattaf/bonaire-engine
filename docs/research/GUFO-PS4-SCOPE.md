> Historical research snapshot, 27 November 2026. Private operator/harness locators were removed or replaced with portable placeholders. Original technical claims and superseded proposals are retained as research history. Current repository status, package manifests and qualification records take precedence. See [snapshot policy](README.md).

# Gufo for PS4: performance estimates and an eight-hour implementation scope

Latest concrete architecture: [unified runtime](UNIFIED-RUNTIME.md), with [support-session and psX lineage reconciliation](SUPPORT-RECONCILIATION.md). The printed raw-compute/Orbis-to-Linux explainer is available as [PDF](BONAIRE-PRINT.md) and [source](BONAIRE-PRINT.md).

Latest afternoon focus: [two full parallel eight-hour workflows](AFTERNOON.md). The product is a hardware-specialized Linux runtime/model-package system, with FastFlowLM as the closer packaging analogy and Gufo as the serving/extension reference. Reuse selected Garlic compute work while bypassing its application and Orbis host. The two final deep audits are [Orbis dependencies](ORBIS-DEPENDENCIES.md) and [Bonsai/repository responsibilities](BONSAI-REPO-CONTRACT.md). The latest afternoon plan supersedes the older broad timebox below.

27 November 2026. This is scoping, arithmetic and source inspection only. No build, model run, kernel change, console command or deployment was performed. **REPORTED** marks existing benchmark/author claims; **INFERRED** marks engineering estimates and proposed work. Pinned numerical details are in the linked specialist reports.

## Performance estimates, with the arithmetic exposed

**INFERRED:** These are working estimates for a correctly specialized implementation, not results from this research or promises for the first eight hours. Decimal GB is used in traffic arithmetic. Generated text tokens include any reasoning. Bonsai uses no MTP in the estimate. All required GPU operators must execute correctly, and the declared model/state must fit.

| Text model / published format | Tuned decode near 1K depth | Tuned decode near 16K depth | Approximate cold 16K prefill |
| --- | ---: | ---: | ---: |
| Bonsai 2.5 27B PTQ1_0 | **12–16 tok/s** | **9–13 tok/s**, planning point 11 | **14–27 min** |
| Maple 20B-A1B, native-equivalent conversion | **90–110** | **70–90** | **1.4–2.2 min**, derived from reported rates |
| Gemma E4B Unsloth Q4_K_M | **24–32** | **20–28** | **2–4 min** |
| Gemma E4B Unsloth QAT UD-Q4_K_XL | **27–36** | **23–31** | **1.8–3.4 min** |
| Gemma 12B Unsloth IQ4_XS | **10–14** | **9–13** | **8–15 min** |
| Gemma 12B Unsloth UD-IQ3_XXS | **10–16** | **9–14** | **8–15 min** |

**SOURCE-DERIVED / INFERRED:** A Bonsai 16K ordinary decode step reads about **5.705 GB active weights + 0.314 GB recurrent/convolution state read/write + 1.074 GB FP16 attention cache = 7.092 GB**, plus other traffic and overhead. At effective 80 GB/s this is **11.3 tok/s**. Sony's nominal 176 GB/s gives a traffic-only ceiling of **24.8 tok/s**, conditional on this read model. Losing reuse among six query heads per KV head can raise traffic toward **12.46 GB/step**. Packed unpacking, F32 arithmetic, signed transforms, dispatch and mapping efficiency determine the real result.

**REPORTED calibration:** Garlic's maintainer gives approximately **21 tok/s without MTP**, **31–39 with MTP**, up to **43 on code**; the 21 figure has no matched 16K fixture. Its ordinary active weights are about 4.069 GB, so `21 × 4.069 ≈ 85.4 GB/s` of useful weight traffic is a useful calibration, not a universal measured bandwidth. Maple reports **104 short / roughly 80 at 14K**, with only about **0.381 GB** of selected weight traffic per step. Speculative outputs and sparse active weights require their own accounting. [Maintainer explanation](https://github.com/leonardo-alegria/garlic-llm/issues/4#issuecomment-6914295266), [Maple performance](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/docs/SERVER.md#performance-notes-base-ps4-maple).

E4B's large PLE table consumes storage but is fetched by row; it is not swept every output token. Its active Q4 weight traffic is about **2.989 GB**, or **2.614 GB** for the selected QAT artifact. Its last eighteen shared-cache layers can also skip non-output prefill rows. Gemma 12B's mixed IQ3 decode costs can erase some of its byte saving versus IQ4. These are concrete architectural sweet spots rather than parameter-label extrapolations. [Complete arithmetic, conservative/working/ambitious bands and exact artifacts](TEXT-THROUGHPUT.md).

**INFERRED bringup budget:** A first untuned Linux reference path could be much slower: Bonsai approximately **2–6 tok/s at 16K**, E4B Q4 **6–16**, 12B IQ4 **2–7**. These are diagnostic scenarios, not the intended specialized product or guaranteed successful operation. The optimization session should close measured gaps to the specialized working ranges above.

**INFERRED concurrency:** Two equal Bonsai branches sharing a 16K prefix might reach **12–18 aggregate tok/s**, roughly **6–9 per branch**, if batched weights are reused. Prefix sharing avoids duplicate prefill/cache but each branch still computes its own state update and attention. Two permanent independent consoles instead give about **22 aggregate tok/s at the 11-per-node working point**, without sharing one GPU's compute capacity.

### Speech performance uses audio units too

**INFERRED:** Warm models, completed utterances and compatible published artifacts; these are conditional engineering ranges, with codec/encoder work included in the audio estimates. RTF is elapsed compute time divided by audio duration: **1 is realtime**, below 1 is faster.

| Speech model | Decoder rate where meaningful | Whole-request planning estimate |
| --- | ---: | --- |
| Qwen3-ASR 0.6B Unsloth Q8 | **35–90 text tok/s** | **3–12 s** after committing a 20 s clip; RTF **0.15–0.6** |
| Qwen3-ASR 1.7B Unsloth Q8 | **13–32 text tok/s** | **7–26 s** per 20 s clip; RTF **0.35–1.3** |
| Qwen3-TTS 0.6B Q8 talker/F32 codec | **5–18 complete frames/s** | RTF **0.7–2.5**; warm first playable audio about **0.25–2 s** |
| Qwen3-TTS 1.7B Q8 talker/F32 codec | **3.6–12.5 complete frames/s** | RTF **1.0–3.5**; warm first audio about **0.4–3 s** |

Each TTS frame produces **80 ms of audio**, so sustained playback needs **12.5 complete frames/s**. Each frame runs the talker once and the smaller predictor fifteen times, not fifteen full talker passes. The predicted Q8 weight traffic is about **1.76–1.84 GB/frame for 0.6B** and **2.82–2.91 GB/frame for 1.7B** before the waveform decoder. The F32 codec adds approximately **62.7 GFLOP per generated audio second**. That is why TTS's codec/state work needs its own focused optimization.

**REPORTED existing fleet comparison:** Gufo's Strix BF16 ASR benchmark transcribes **15.05 s in 0.986 s, RTF 0.0655**. Its 1.7B TTS generates **5.12 s in 2.018–2.234 s**, RTF **0.394–0.436**, with **201–345 ms** first PCM. These are useful functional/performance references on different hardware and precision, not matched PS4 measurements. Garlic's reported **235 Chatterbox T3 speech-code tokens/s** covers the T3 stage only. No reliable Parakeet elapsed-time/audio-duration benchmark was identified; do not invent its RTF. [Speech derivations and primary references](SPEECH-THROUGHPUT.md).

## Fact-check the existing Linux comparisons

**REPORTED, primary receipts:** Garlic's native double-digit Qwen9B result is supported. A matched same-console/same-model 9B CPU comparison was not found. The earlier Gemini Linux 8.5 tok/s claim also remains unverified. Neither should become an invented speedup denominator.

| Source | Hardware/model | Actual comparison and limitation |
| --- | --- | --- |
| Felipe's public evaluation | Original PS4, Qwen3-1.7B Q4_K_M, same file/client/options | Approximately **12.5 GPU vs 9.6 CPU tok/s** in synthetic decode; **169.7 vs 25.8** prefill. Application decode **11.93 vs 8.93**, answer latency **11.18 vs 17.47 s**. Long-evaluation GPU ring timeouts are disclosed |
| JUPI full-offload receipts | PS4 Pro, one identified Qwen3-0.6B blob, side-installed patched Mesa | Median **75.88 GPU vs 19.34 CPU tok/s**. Batched GEMM failed **8/8** operation tests while GEMV passed **481/481**; forcing microbatch one avoided that path. **19/20** outputs matched the old GPU service, only **3/20** matched CPU byte-for-byte. This is a useful operation-level diagnostic, not a full numerical proof or Slim/Bonsai speed prediction |

Thus PS4 Linux Vulkan inference exists, and small CPU models are not universally limited to low single digits. Implementation-specific shader choices, mapping and reliability matter. JUPI's suspected LDS128 issue usefully connects to Garlic's explicit compiler restrictions, while its single-token microbatch is a diagnostic workaround rather than the desired fast prefill. The source review found no ready, qualified Linux direct-DRM Garlic engine. [Felipe's pinned source](https://github.com/FelipeSales18/llm-ps4/tree/264577222fc45d50ba71f16ea337d9573da89d72), [JUPI receipts](https://github.com/kamdog6414/jupi/tree/e76750add3f25514e75c0a045f67545fa6af9c35/benchmarks/2026-11-19-full-offload), [focused community survey](PS4-COMMUNITY.md).

## Audio shortlist update

The working Garlic baseline is Parakeet STT plus Chatterbox TTS. Keep both Qwen ASR/TTS sizes and add exact **LiquidAI/LFM3-Audio-2B**, not text LFM3-1.7B. Its official Q8 main+sidecar totals **2.002 GiB** and supports multilingual ASR/TTS, with fixed male/female voices in the current llama.cpp route. Voice chat/live ASR are English-only; reference cloning remains a different Qwen/Chatterbox capability. LFM2.5-Audio-1.5B remains the English four-file historical control.

Quality/speed trials compare complete pipelines on identical clips/texts, with coverage, names/numbers, noise/silence, WER/CER, listener quality, first playable PCM, RTF and peak memory recorded separately. A common English evaluator gives Qwen3-ASR-1.7B versus Parakeet v3 mean WER 5.82 versus 6.36, with individual datasets favoring different models; this is not a quantized PS4 measurement. Keep all candidates until that evidence identifies the useful roles. [Exact source-pinned audio roster and trial plan](AUDIO-ROSTER.md).

## Product and roster

The requested endstate is **Gufo for PS4**, serving specialized models through Ethernet on fully headless NixOS. Agency is outside scope. The friend's incoming Slim is the prototype; two original 500 GB PS4s are the permanent fleet. Retain Orbis on disk if useful for boot/recovery, inactive during inference.

The roster remains Bonsai 2.5 Qwen3.8-derived 27B PTQ, Maple 20B-A1B, Gemma E4B and 12B Unified, Qwen3-ASR and Qwen3-TTS 0.6B/1.7B where offered, with Garlic Qwen3.5-9B/Parakeet as baselines. First-model qualification does not narrow the product. Model-specific extensions should own artifact identity, graph/precision, tokenizer or audio frontend, capabilities, lifecycle and reference fixtures; share the Linux GPU host and Gufo transport where appropriate. Keep contribution surfaces small and documented. Preserve the published Bonsai weights, FP16 K/V, FP32 recurrent/convolution state and at least 16,384 total text tokens.

**Latest focus:** Extend Garlic's specialized execution and reduce unnecessary runtime overhead. Prism and MLX provide numerical controls and selective code donors; their entire allocator, graph policy and workspace footprint are not mandatory. The Linux submission API is a host implementation choice within this work, not a reason to abandon Garlic or restart as an unrelated general engine.

**INFERRED:** Distinguish three states in the roster: a preserved model integration target, a runtime that loads correctly, and a fully qualified PS4 endpoint. Only advertise an endpoint as ready after that model's numerical, memory and whole-request checks pass. A first Bonsai implementation must leave ASR/TTS, Gemma and sparse models structurally possible without another host rewrite.

## What running outside Orbis means

**SOURCE-DERIVED:** Garlic is an Orbis application using Orbis memory allocation and native GPU command submission. Its executable cannot simply become a Linux process. Its useful kernel algorithms and layouts can be adapted to a Linux backend. “Garlic-style” in earlier estimates meant that adapted, PS4-specialized execution path; it did not mean the current Orbis binary running under NixOS.

There are two Linux routes:

| Route | Existing precedent | Work still required |
| --- | --- | --- |
| Patched amdgpu + RADV Vulkan, with Prism/custom GGML and adapted Garlic kernels | Strawberry reports Vulkan/compute support; a real PS4 NixOS configuration patches Mesa's Liverpool/Gladius GFX7 recognition. Prism has scalar PTQ, signed Hadamard and grouped recurrence | Qualify actual Slim driver/features/memory; preserve exact numerical graph; specialize measured kernels and attach Gufo serving |
| Direct Linux DRM/amdgpu host for adapted native kernels | Linux buffer, GPUVM, submission and fence APIs exist; Garlic supplies the native compute implementation | Replace Orbis allocation/command/shader ABI and synchronization, qualify GFX7 dispatch and cache visibility, and implement model/runtime integration |

**REPORTED:** The inspected Strawberry README explicitly lists Vulkan RADV and GPU compute among working features, with tests across several PS4 revisions. This is a concrete current lead, not a guarantee that every stock distribution or compute workload works. The first session must prove a storage-buffer computation, then the actual PTQ/attention/recurrent operators. Vulkan is not required to create physical memory, and its presence does not prove full-model execution. [Kernel README](https://gitlab.com/rmuxnet/linux/-/blob/88f8f4308079fa3b542988816b18f2510ad8ce37/README.md), [NixOS Mesa patch](https://github.com/ritiek/dotfiles/blob/c957b2329655b27e27c47270bc0b694148a4d672/machines/nixstation/mesa-ps4.patch), [Prism Vulkan backend](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/ggml/src/ggml-vulkan/ggml-vulkan.cpp).

**INFERRED updated first proof:** Newly inspected Garlic bundles make an unchanged compiled-kernel test concrete. Give a small direct libdrm host a bounded proof first, preserving the kernel ISA/argument layout while replacing allocation, addressing, submission and fences. Specialized Vulkan remains a Linux comparison/control and a useful host alternative if that proof exposes a specific issue. Both rely on the existing amdgpu driver; source inspection does not establish a need to write a new kernel driver. The production host follows measured compatibility, mapping and overhead evidence, while the numerical/model layer remains independent. [Direct host audit](DIRECT-DRM.md), [Vulkan analysis and alternative first-proof recommendation](VULKAN-AND-DRM.md).

Treat **Garlic Qwen3.5-9B as a required source/operator control**: preserve its kernels, conversion recipe, selected intermediate outputs and ordinary-decode benchmark. Cross-stack timing comparisons must state weight bytes/precision, KV format, MTP, context, prompt, output and device revision. An unrelated public Q4 GGUF is not automatically numerically the same as Garlic's mixed recipe. Use an unchanged kernel to prove the Linux host where useful; a complete Qwen9B application port is not a prerequisite for Bonsai integration.

## Why more of the 8 GB becomes usable

**SOURCE-DERIVED:** Native Garlic's approximately 4.5 GiB application arena belongs to its Orbis runtime. Linux replaces that active runtime through the boot handoff. The inspected loader map exposes **8,046 MiB of ordinary memory with a 128 MiB carveout**, before the Linux kernel and services. CPU RAM, static VRAM and GPU GTT all occupy the same physical GDDR5 pool.

Linux can see almost eight GiB while the GPU still encounters a lower software ceiling. TTM's default backing-page limit is about half ordinary RAM; amdgpu initializes GTT from it. RADV also has an APU shared-heap presentation policy. Qualify the actual loader command line, backing-page limit, heap reporting and legal buffer/descriptor sizes. These are allocation controls, not additional memory. The existing [Linux GPU report](LINUX-GPU.md) gives source references and candidate controls.

**SOURCE-DERIVED uncertainty:** The inspected Linux GTT page entries retain `AMDGPU_PTE_SYSTEM`; cached mappings can add snooping, while write-combined mappings change the cache/coherence case. No inspected PS4 benchmark establishes that this mapping reaches native Garlic-memory bandwidth. Measure GPU streaming reads and packed GEMV on actual cached/WC GTT versus reserved VRAM. Direct DRM with identical buffer placement would retain the same potential bottleneck. Shared physical GDDR5 establishes capacity, not equal bandwidth through every mapping.

At unchanged Bonsai precision, the current 16K model/KV/state/generated-transform subtotal is **6,883 MiB**, leaving roughly **1,163 MiB** against that source-derived map for all system/runtime/workspace allocations. Shared 16K with two 512-token continuations is **7,097 MiB**, leaving **949 MiB**. This is the reason to pursue the Linux backend and one packed weight copy. Final fit requires measured loading, prefill and decode peaks. [Full Bonsai ledger](BONSAI-ADAPTATION.md).

## Gufo integration, without a new serving framework

**SOURCE-DERIVED, local Gufo `12effe369662ac572cb100cd20157f56a74e2da0`:** `TextGenerationBackend` is a model-independent boundary used by HTTP transport. It owns model identity, tokenization/template handling, generation, cancellation and state/metrics. The current serve CLI still constructs `InferenceBackend` directly, so PS4 selection needs factory/plumbing and a real execution adapter. ASR/TTS have injectable `Runner` callbacks; TTS exposes streaming PCM through `on_audio`. Current backend labels and model validation still assume HIP in places.

The narrower implementation is a PS4 numerical adapter behind these boundaries. A persistent local backend worker is a possible first integration bridge; it must propagate cancellation, errors and readiness and must not reload weights for each request. Linking several custom GGML libraries into one executable may introduce symbol/version collisions, so an in-process all-model binary is a separate qualification target. Existing Gufo extension lineage is a contribution precedent to preserve; validate its version rather than assuming a manifest flag enables every current checkout.

Useful inspected files: text interface [private local source locator omitted], text backend construction [private local source locator omitted], ASR callback [private local source locator omitted], TTS callback [private local source locator omitted]. Gufo's existing Strix HIP/WMMA numerical backend is an additional donor; GFX7 requires different GPU execution.

## Two full parallel eight-hour workflows

**Latest user direction:** [the afternoon plan](AFTERNOON.md) supersedes the earlier serial allocation. A has the entire window for the Slim Linux runtime with unchanged Garlic Qwen9B computation; B has the entire window for Bonsai adaptation in a Garlic-compatible Strix emulator/lab. Agree on the buffer/kernel/resource/state contract at the start so neither waits for the other.

A replaces Orbis host services, proves mapping/coherence/speed and exposes the existing model over Ethernet. B develops PTQ/FWHT/gates/attention/recurrence and validates model semantics, while compiling deployable Bonaire kernels. A real PS4 Bonsai run is the eventual integration result; the earlier deliverables are independent.

Speech baselines and Qwen/LFM candidates remain in the roster and fixture recipes. Their evaluation does not turn A and B into a serial model/runtime schedule.

## What Strix contributes

**INFERRED:** Use its 128 GB for exact published-weight CPU/Vulkan reference runs, intermediate/logit dumps, codec/PCM fixtures, parallel C++/kernel builds and candidate compilation. Build deployment code for Jaguar, with no accidental Strix AVX2/FMA or gfx1151 assumptions. The PS4's scalar FP32/packed arithmetic contract remains the comparison target even where Strix has faster instructions.

CPU emulation or feature masking can help catch instruction-set assumptions; generic NixOS VMs can validate packaging/service behavior. Neither emulates PS4 firmware, southbridge, GPUVM coherence, GDDR5 bandwidth, GCN occupancy or GPU timings. Strix performance is not a PS4 performance proxy. Quantization is not a required dependency; keep the published artifacts unchanged.

Only the target GPU can settle kernel speed. A microbenchmark must reproduce model allocation and cold/warm data traffic; cache-resident loops can give misleading results. Check that every operation stays on the intended backend and preserve failures rather than hiding them with restarts. Follow Gufo's existing optimization workflow [private local source locator omitted].

**INFERRED high-impact extension:** Strix could prefill the identical Bonsai artifact, then hand its prepared prefix state to the PS4. Pinned Prism has host/file sequence-state serialization covering hybrid attention and recurrence. A 16K state is about **1,173.625 MiB / 1.231 GB**, approximately **11–13 s of network transfer** at 95–110 MB/s, plus Strix prefill and serialization/storage/load time. Use streaming file state I/O, whose staging can stay around one layer block, rather than allocating a second approximately 1.2 GB host blob on the PS4.

Match model/tokenizer/template/graph/signs/precision/layout identity and validate cross-device floating parity. The format checks several dimensions/types/layout choices but is not a complete artifact-identity wrapper. Save all but the last prompt token and run that token locally to obtain current logits, or explicitly transport the sampler/logit frontier. This is a source-supported extension for repeated-prefix appliances, with integration and correctness still unproved. It must not be presented as the PS4's cold-prefill benchmark. [State API inspection](TEXT-THROUGHPUT.md).

## Testing and supervision across compaction

Use one compact progress record containing current source/model hashes, target kernel/Mesa and memory settings, last passing numerical case, measured peak/throughput, active experiment, rollback binary and next command. Keep it alongside raw result files; the project brief points to that record. After compaction, read the record and current evidence before continuing. This is a handoff convention, not another orchestration service.

Test the exact packed model, not only an original checkpoint. Include full-vocabulary logits, signs/transform order, ratio-six head mapping, recurrent history, long-prefix continuation, divergent branches and cancellation. Speech must reach complete intelligible waveform/transcript output; a loaded talker or codec token stream is insufficient. Gemma native audio/vision requires its matched projector and correct visual masks.

Preserve runtime isolation: use `runtime-test` on the actual test host for runtime-sensitive experiments, never against the live user tree. Its current GPU option also requires `/dev/kfd`; PS4 Vulkan may expose only a render node, so qualify or narrowly adapt that wrapper before relying on it. Before every Nix build check the Strix build host's `/nix` has at least 25 GB free. Compile/heavy reference work goes to Strix, never the NAS; worktrees live under `/tmp`, and push work at stopping points.

## Unknowns and proposed defaults

- **Hardware handoff:** firmware, CUH/southbridge, actual boot chain and current IP/SSH access come from the installation session. Headless inference does not establish unattended cold boot after power loss.
- **Driver:** use the real patched kernel/Mesa stack and qualify actual GPU operations. Keep direct DRM as a separately justified route, with no promise of a complete native host port in eight hours.
- **Performance:** all predictions require actual bandwidth, packed-kernel, prefill and decode measurements. Preserve the baseline even when a candidate loses.
- **Roster:** retain all model integration targets and the extension contribution path. Qualify and advertise each endpoint independently; no silent fallback or model replacement.
- **Time:** A spends its full window on the Linux Qwen9B execution host; B spends its full window on Bonsai in the Strix lab. Final real-PS4 Bonsai integration depends on both, while model adaptation and platform work progress independently.
- **Scope:** this document authorizes no implementation or deployment; it scopes the separate session Tom described. Agency remains outside the product.
