> Historical research snapshot, 27 November 2026. Private operator/harness locators were removed or replaced with portable placeholders. Original technical claims and superseded proposals are retained as research history. Current repository status, package manifests and qualification records take precedence. See [snapshot policy](README.md).

# Gufo for PS4: text throughput estimates and an eight-hour scope

27 November 2026. **Scoping and arithmetic only: no builds, model runs, remote commands or implementation.** These are engineering estimates for an original/base or Slim PS4, headless NixOS over Ethernet, using Garlic GCN methods and Prism/MLX semantic donors in a Gufo PS4 execution backend. They are not measured Linux throughput. Bonsai retains its published PTQ weights, full vocabulary, FP16 K/V and FP32 recurrent/convolution state; no MTP in its baseline. “1K/16K” below means current sequence depth, not permission to truncate a larger prompt. Prompt plus reply must fit the configured total capacity.

**Planning points after a focused, successful kernel adaptation:** Bonsai about **14 tok/s at 1K, 11 at 16K**; E4B Q4_K_M **28/24**; E4B QAT UD-Q4_K_XL **32/27**; 12B IQ4_XS **12/11**; 12B UD-IQ3_XXS **14/12**, with substantial format uncertainty. Maple's already reported approximately **104 short / 80 at 14K** belongs to a much smaller active-weight sweep. First Linux bringup should be budgeted substantially below these mature targets.

## Calibration: what the PS4 reports actually establish

The original maintainer reports **about 21 tok/s without MTP**, versus **31–39 with MTP**, and up to **43 on code**. His README identifies base/Slim hardware and 16K context support; it does not provide a matched prompt-length protocol for the 21 figure. Use 21 as an approximate ordinary-decode calibration, not a verified 16K rate. The native cache also differs from Bonsai's fixed FP16 cache. [Maintainer's direct explanation](https://github.com/leonardo-alegria/garlic-llm/issues/4#issuecomment-6914295266), [README](https://github.com/leonardo-alegria/garlic-llm/blob/e8263d9cea086297d826092b668d5c86a89a793a/README.md#what-it-does).

Fanom reports Maple **104 short**, **80 at 8K**, **78–85 at 14K**, and cold prefill **200 tok/s initially / 125 at 14K**, using 128-token prompt batches. The short result includes approximately 8.7 ms GPU time versus 9.6 ms wall time per token. These are author reports from the native engine, not NixOS. [Pinned performance notes](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/docs/SERVER.md#performance-notes-base-ps4-maple).

Garlic Qwen's ordinary active-weight sweep is 4.069 GB: `21 × 4.069 ≈ 85.4 GB/s` of **useful weight traffic**, before state/cache. Maple's selected weights are only 0.381 GB: `104 × 0.381 ≈ 39.6 GB/s`. The difference reflects unpacking, routing, shapes and dispatch. Neither number measures a universal memory bandwidth. In particular, **31–43 MTP outputs/s cannot be multiplied by a complete model sweep**: one verification pass produces several accepted outputs.

## Bytes and work per ordinary decode step

Use decimal GB here, MiB where explicitly marked. `D = active weight reads + state read/write + attention KV reads + new KV writes`; scratch, activation traffic, signs, sampling and dispatch add costs. `t ≥ max(D / achieved bandwidth, work / achieved compute)`, plus nonoverlapped overhead. Sony's **176 GB/s and 1.84 TFLOPS** are nominal ceilings. [Hardware specification](https://sonyinteractive.com/en/press-releases/2013/sony-computer-entertainment-inc-introduces-playstation4-ps4/).

| Exact published/native artifact | Active weights/step, GB | FP32 recurrence read+write, GB | FP16 KV read at 1K / 16K, GB | Lower traffic D at 1K / 16K, GB | Ideal 176 GB/s ceiling, tok/s |
|---|---:|---:|---:|---:|---:|
| Bonsai 2.5 27B PTQ1_0 | 5.7046 | 0.3138 | 0.0671 / 1.0737 | **6.086 / 7.092** | **28.9 / 24.8** |
| Maple 20B-A1B, Fanom conversion | 0.3811 | n/a | 0.0315 / 0.2202 | **0.413 / 0.601** | **426.6 / 292.7** |
| Unsloth E4B Q4_K_M | 2.9889 | n/a | 0.0661 / 0.5065 | **3.055 / 3.495** | **57.6 / 50.4** |
| Unsloth E4B QAT UD-Q4_K_XL | 2.6144 | n/a | 0.0661 / 0.5065 | **2.680 / 3.121** | **65.7 / 56.4** |
| Unsloth 12B IQ4_XS | 6.3599 | n/a | 0.3523 / 0.6040 | **6.712 / 6.964** | **26.2 / 25.3** |
| Unsloth 12B UD-IQ3_XXS | 4.6239 | n/a | 0.3523 / 0.6040 | **4.976 / 5.228** | **35.4 / 33.7** |

Source arithmetic uses the already parsed pinned tensor headers, independently resummed for this report:

- **Bonsai:** exclude the 278,118,400-byte input table from the sweep; retain the entire untied output head. FP32 state read+write is `2 × 149.625 MiB`, including convolution history. FP16 KV is `16 × 4 heads × 256 × 2(K,V) × 2 bytes × C = 65536 C`. Add 64 KiB writes/step. [Artifact](https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-GGUF/tree/28a7093cc25bc151cc2b284c5570f12ce343fdcf).
- **Maple:** 127.402 MB selected experts + 175.030 MB full head + 78.676 MB other tensors. The existing conversion casts routers F32→F16; that is part of this reported native baseline, not a proposal for Bonsai. KV reads are `12 KiB × C + 18 MiB` for six global layers and eighteen 512-token windows; new writes are 48 KiB. [Converter](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/pc/maple/convert_maple.py), [kernels](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/shaders/maple.cl).
- **E4B:** do not sweep its giant PLE table. Fetch one 7392-byte row for Q4_K_M or 6048-byte row for QAT. Exclude unused K/V tensors in the last eighteen sharing layers from active computation. Keep the tied token-embedding/output table in the full-head sweep. QAT's **UD-Q4_K_XL artifact actually contains Q4_0 matrices**. At 16K, KV reads are **483 MiB**: seven global attention layers read four physically owned caches, and 35 local layers read 512-token windows. Allocated-cache ownership and repeated attention reads are different quantities. New writes are 56 KiB. [Q4 artifact](https://huggingface.co/unsloth/gemma-4-E4B-it-GGUF/tree/bfc15c382204943c3a8fff0c750b94ae2364d7a3), [QAT artifact](https://huggingface.co/unsloth/gemma-4-E4B-it-qat-GGUF/tree/8c5a9e4fd5482e2be20fe0bf013b4c262a8f4265).
- **12B:** the tied table is the output head every decode step. Forty local layers read 1024-token windows; eight global layers read C tokens: **576 MiB at 16K**, versus larger padded allocations. Shared K/V projection weights do not eliminate V cache. New writes are 336 KiB. IQ3 mixes IQ1/IQ2/IQ3/IQ4/Q3 tensor types, so fewer stored bytes need not mean a faster GFX7 decoder. [Artifacts](https://huggingface.co/unsloth/gemma-4-12b-it-GGUF/tree/fc034cfff751157913579611efad8462ac1be606).

These traffic floors assume each K/V element is read once for the query heads sharing it. Losing GQA reuse can increase the **16K total** to **12.46 GB for Bonsai**, **5.01 GB for E4B Q4**, or **11.33 GB for 12B IQ4**. Bonsai needs six queries/KV head; 12B's global layers need sixteen. Garlic's four-query-head attention schedule therefore requires a real adaptation.

Conventional dense-equivalent decode work at 16K is approximately **58.0 GF/token Bonsai**, **3.24 Maple**, **11.31 E4B**, and **28.78 12B**. The corresponding nominal FP32 divisions are **31.8 / 568 / 163 / 63.9 tok/s** before unpacking and overhead. Bonsai includes 51.25 GF matrices, 6.44 GF attention and about 0.264 GF recurrence. Ternary LUT/sign algorithms can change executed instruction count; these FLOP figures are workload descriptors, not strict algorithm-independent limits.

## Explicit engineering estimate ranges

Each entry is **1K / 16K depth, tok/s**, without MTP. Conservative assumes a correct but inefficient specialization; working calibrates dense useful traffic near the native Qwen result with extra PTQ/IQ costs; ambitious requires high occupancy, effective GQA reuse and much better dispatch/unpack efficiency. The working point estimates imply roughly 63–86 GB/s useful total traffic for dense models, versus 41–48 for Maple. Ambitious upper ends approach 105–130 GB/s. These are transparent target scenarios, not confidence intervals or promises from an eight-hour session.

| Model | Conservative mature | Working mature | Ambitious mature | Working point |
|---|---|---|---|---|
| Bonsai PTQ, no MTP | 6–10 / 5–8 | **12–16 / 9–13** | 17–21 / 14–18 | **14 / 11** |
| Maple converted native-equivalent | 60–85 / 45–65 | **90–110 / 70–90** | 115–140 / 90–110 | **100 / 80** |
| E4B Q4_K_M | 16–23 / 13–20 | **24–32 / 20–28** | 34–42 / 28–36 | **28 / 24** |
| E4B QAT UD-Q4_K_XL | 18–26 / 15–22 | **27–36 / 23–31** | 38–48 / 32–41 | **32 / 27** |
| 12B IQ4_XS | 6–9 / 5–8 | **10–14 / 9–13** | 15–19 / 13–17 | **12 / 11** |
| 12B UD-IQ3_XXS | 6–10 / 5–9 | **10–16 / 9–14** | 17–22 / 15–20 | **14 / 12** |

**First correct Linux GPU bringup**, before PS4-specific tuning, is a different budget: Bonsai **3–8 / 2–6**, Maple **20–60 / 15–45**, E4B Q4 **8–20 / 6–16**, E4B QAT **10–24 / 8–20**, 12B IQ4 **3–8 / 2–7**, IQ3 **3–9 / 2–8**. Those assume all necessary GPU operators execute correctly and memory fits. Unsupported shaders, unwanted CPU fallback or failed allocation can instead yield no usable result. A successful Strix run does not narrow these PS4 ranges.

## Cold prefill versus warm prefixes

Prefill amortizes weights/state across a prompt microbatch but becomes compute-limited. With ordinary last-token text output, Bonsai's matrices cost **48.705 GF/input token**, plus recurrence and average causal attention: about **52.2 GF/token over a fresh 16K prompt**. Its conventional FP32 ceiling is approximately **35 tok/s**. This is why a smaller file does not imply fast 16K prompt ingestion.

E4B has a crucial existing optimization: non-output prompt rows stop after the first 24 layers; its eighteen KV-sharing layers run only needed output rows. That leaves approximately **4.627 GF matrices + 0.621 GF attention = 5.25 GF/input** over 16K. For 12B, the corresponding figure is **24.62 GF/input**. Preserve this row pruning in the PS4 backend. [Actual pruning graph](https://github.com/ggml-org/llama.cpp/blob/ed2153e708de813c35559102aed43b3085179c27/src/models/gemma4.cpp#L223).

| Model | Conservative / working / ambitious full-16K prefill, tok/s | Working cold 16K time |
|---|---|---|
| Bonsai | 6–10 / **10–20** / 24–32 | **14–27 min**, point ~17 min |
| E4B Q4 | 40–70 / **70–140** / 160–240 | **2–4 min** |
| E4B QAT | 45–80 / **80–150** / 170–250 | **1.8–3.4 min** |
| 12B IQ4 or mixed IQ3 | 10–18 / **18–34** / 38–55 | **8–15 min** |
| Maple native reference | Reported ~200 initially, ~125 at 14K | Roughly **1.4–2.2 min** for 16K by those rates |

At 1K, a working Bonsai prefill range of roughly 12–22 tok/s means **47–85 seconds**; a 128-token append at 16K is roughly **6–13 seconds** at the working long-context rate. Small appends remain subject to launches and final-layer/head work. A valid already-live 16K prefix avoids its full cold ingestion; it does not avoid attending over that prefix while decoding. Parakeet should be compared in audio seconds/wall second or utterance latency, not these LLM token units; the speech lane supplies that comparison.

Two branches on one console can load common weights once per paired step, while each still updates its own recurrence and computes attention. At 16K, an optimistic pair costs **8.480 GB per two outputs**, versus 14.184 GB for two separate passes; arithmetic still roughly doubles. Working aggregate decode is **14–20 tok/s short / 12–18 at 16K**, about **7–10 / 6–9 per branch** when scheduled equally. Prefix sharing primarily saves duplicated prefill and cache bytes; batching may improve aggregate decode while individual latency worsens. Two permanent replicas can instead target roughly **22 aggregate at 16K, 11 each**, at the working Bonsai point, with separate memory/compute on each node.

## A scoped seven-to-eight-hour session

Target one concrete result: **a Gufo PS4 backend baseline, one measured bottleneck improvement, and an honest 16K qualification record**. Bonsai is the first qualification lane; the product roster retains Gemma E4B/12B, Qwen ASR/TTS, Maple and Parakeet controls. A common NixOS/GCN host owns buffers, scheduling, synchronization and Ethernet transport. Each model module declares numerical/format contracts, pre/postprocessing, fixtures, context/state geometry and supported backend paths. Publish capability/qualification status per module, and bind reusable caches to artifact/tokenizer/template/graph/precision/layout identity. This supports community additions without claiming an untested module works. “Garlic-style” means adapted kernels and methodology, not running the unchanged Orbis binary. Patched Linux RADV support exists in source; its successful execution on this Slim and both originals remains a qualification gate.

The scope assumes a bootable headless console is available; platform recovery can consume the session instead. Strix's 128 GB helps rapid builds, exact-artifact reference fixtures and packing/operator checks. Host emulation can validate logic and build outputs; it cannot establish Liverpool scheduling, coherence or throughput.

1. **0–0.75 h:** pin Gufo/Prism/MLX/GCN sources and artifact, define the backend boundary and parity fixtures; identify the actual PS4 memory/features. Prepare work under `/tmp`.
2. **0.75–2 h:** build Jaguar-compatible host/Vulkan components on Strix; generate bounded PTQ/FWHT/GDN/head fixtures there. Qualify one-copy allocation and targeted GPU operators before loading the long graph.
3. **2–3.5 h:** cold-load and short-prompt baseline, then memory and a genuine 16K case if parity/placement permit. Reserve up to 45 minutes for the long ingestion; record a partial run honestly if it exceeds the session budget. Capture timestamps, active buffers, shader choice and CPU waits.
4. **3.5–5.5 h:** adapt **one dominant kernel family**. First candidate: packed PTQ GEMV/head and wave64 row tiling at 5120/17408/full-head shapes. Reuse Prism's correct accessor and Garlic/Maple coalescing; avoid matrix expansion or activation-precision changes.
5. **5.5–6.5 h:** if profiles point there, share signed-FWHT inputs and reduce adjacent dispatch/state movement; otherwise spend this hour on the first family's parity and tuning. GDN registers retained across a prompt chunk and ratio-six GQA reuse are the next major candidates, selected by actual timing.
6. **6.5–7.5 h:** rerun matched short/long cases, inspect peaks and verify one shared-prefix two-suffix continuation/cancellation if the baseline is sound. Report individual and aggregate rates separately.
7. **7.5–8 h:** preserve source, fixture identities, raw failures, benchmark conditions and remaining limits; push the branch at the stopping point and remove disposable worktrees after preservation.

The realistic precedent is Garlic/Maple's packed-layout and wave64 specialization, not a promised MTP multiplier. The three dominant levers remain **full GPU-visible memory/one packed copy**, **packed projection/prefill efficiency**, and **shared transforms/prefixes with correct state ownership**. New standalone DRM submission, all model families and speculative rollback would be separate work packages. Future runtime-sensitive tests must use `runtime-test` on the target; builds/reference compute follow the existing Strix offload and `/nix` free-space rules.

### Strong extension: prefill on Strix, continue on PS4

The pinned Prism host/file sequence-state APIs already serialize both halves of hybrid memory through backend tensor get/set operations. A 16K prefix contains approximately **1173.625 MiB = 1.231 GB** of FP16 KV plus FP32 recurrent/convolution state, with a small positions/token header. Raw Gigabit serialization is **9.85 seconds**; at an assumed 95–110 MB/s payload rate it is **11–13 seconds**, before disk/restore and Strix prefill time. Repeated prepared prompts could therefore avoid minutes of local cold prefill while the PS4 retains all required precision and performs subsequent decode. [File API](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/src/llama-context.cpp#L4078), [hybrid serialization](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/src/llama-memory-hybrid.cpp#L190).

Use streamed file save/load initially: its host temporary is roughly one K/V block, **32 MiB at 16K**, rather than another complete 1.2 GB blob on the PS4. The reader checks types, row sizes, layer count, rotation and transposition; FA/non-FA V-layout disagreement is rejected. Same artifact, source revision, normalization, FP16 KV, FP32 recurrence, head layout and no speculative/replay state are the initial contract. Cross-HIP/Vulkan reductions still need numerical continuation tests. The sequence file lacks an artifact hash, sampler state and output logits: validate an external cache envelope and preferably export a **16,383-token prefix**, then execute the last prompt token locally for valid next-token logits. This is an existing-API adaptation worth a bounded extension once basic parity works, not an established device-independent Gufo cache ABI or a PS4 prefill benchmark. [Compatibility checks](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/src/llama-kv-cache.cpp#L2795), [bounded file staging](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/src/llama-context.cpp#L3555).

## Unknowns and proposed defaults

- **Throughput:** all new rates are inferred. Default: plan around working points only after a correct PS4 baseline; retain the lower first-bringup budget and actual failure outcomes.
- **Bonsai:** unchanged PTQ, FP16 K/V, FP32 recurrence/convolution, no MTP; microbatch 64, at least 16K total. Start one sequence, then the explicit shared-prefix pair.
- **GQA and scratch:** ideal traffic requires reuse across six Bonsai or sixteen global Gemma queries. Default: log kernel grouping and actual reads; qualify FA without assuming it works from advertised capabilities.
- **Prefill:** cold 16K can dominate the session. Default: budget one genuine long run, use exact warm prefixes for repeated variants, and never call an incomplete/truncated prompt a 16K pass.
- **Strix handoff:** source-supported serialization, untested cross-device continuation. Default: streamed same-revision state with explicit identity/layout checks; network timing excludes Strix prefill and disk/restore.
- **Gemma IQ3:** its capacity saving is established; speed superiority is not. Default: compare the exact public IQ3 and IQ4 artifacts after Bonsai's primary lane is measured.
- **Eight-hour outcome:** conditional platform and kernel evidence, not a guaranteed mature Gufo appliance. Default: finish one reviewable baseline/optimization and preserve it on GitHub.
