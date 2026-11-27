> Historical research snapshot, 27 November 2026. Private operator/harness locators were removed or replaced with portable placeholders. Original technical claims and superseded proposals are retained as research history. Current repository status, package manifests and qualification records take precedence. See [snapshot policy](README.md).

# Garlic LLM engine, community forks, and PS4 appliance research

Research snapshot: 2026-11-27. Scope updated to Tom's two 500 GB first-generation PS4s, one Japanese and one European, operated as NixOS inference appliances over Ethernet to the BE550 and NixOS gateway. The available Slim belongs to a friend and is the initial test/setup machine. Native Orbis code below is source lineage and a reference, rather than the selected deployment environment. No console was contacted and no build, GPU test, runtime experiment, install, or deployment was performed.

Evidence convention: **MEASURED (source)** means a file, revision, byte count, or code path inspected in this research. **REPORTED** means an author's or tester's result. **INFERRED** means arithmetic or engineering judgment from that evidence. No inference benchmark in this report was measured on Tom's hardware.

## Conclusions that change the prelude

1. Native Garlic does not currently load an ordinary 5.9 GB model into a 7 GB arena. The app selects a base-console cap of 4608 MiB before a 32 or 64 MiB margin, probes actual allocations downward, and allocates its weights, state, work buffers and cache together. This is a software policy plus successful-allocation constraint, not proof of the immutable maximum obtainable after OS modifications. [Allocator](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine.c#L147-L183).
2. The Maple result is real as an author report and backed by an implemented engine. It is about 104 generated tokens/s at short context, about 80 at 14K, and about 200 prompt tokens/s initially. These are different measurements. The near-one-second 8K agent startup requires an already cached system prefix. An uncached 8K briefing at 200 prompt tokens/s takes about 40 seconds, before other overhead. [Author report](https://github.com/leonardo-alegria/garlic-llm/issues/17), [performance description](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/docs/SERVER.md#L127-L141).
3. Maple's input embeddings are not fully resident: the converter separates a roughly 0.6 GB embedding file, the CPU fetches one row per input/generated token, and a small row cache holds recent rows. The roughly 4.3 GB GPU file contains the compute weights. This is inexpensive embedding-row I/O, not arbitrary MoE expert paging. [Converter](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/pc/maple/convert_maple.py#L137-L203).
4. Qwen and Maple have different attention-cache implementations. Qwen3.5 uses four-bit TurboQuant; Maple currently allocates FP16 K and V. Both deployed paths stop at 16,384 total tokens. Extending context is implementation work, not merely raising a CLI flag. [Qwen cache](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine.c#L411-L478), [Maple allocation](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine_maple.inc#L454-L480).
5. Fanom's “headless” server still initializes video, fonts, a controller and a model picker. It waits for Cross at ordinary startup. An actual screenless appliance needs a startup change; removing its display buffers frees tens of MiB, not the several GiB Orbis retains. [Startup](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/main.c#L2231-L2336).
6. Garlic's community is already addressing appliance behavior. There are three distinct donors: Fanom's small token server and host companion, NickLabs' independent-console management hub, and a fresh unmerged DJTOMATO PR combining native agent features with Maple. DarkGarlic's layer-sharing code is explicitly untested on PS4 hardware; planner speeds are not cluster benchmark results.

## Source snapshots

| Project | Inspected revision | What it contributes |
|---|---|---|
| leonardo-alegria/garlic-llm main | `e8263d9cea086297d826092b668d5c86a89a793a` | Original Qwen3.5 engine, UI/audio, source 1.20 API |
| Fanom2813/garlic-llm main | `0dbdb782c57c2e686d8e2320cbd1dc78231a48ee` | Maple engine, raw token protocol, prefix snapshots, Python/Mac companions |
| DJTOMATO feature branch | `3da1c3998a29fb5d85f096fd8fef918061444709` | PR 24: native agent API, Maple, switching, task queue, audio |
| NickLabs-AI-at-Garlic-LLM main | `d7aeaea8b38bcddeb032e2bc4c4266328bee22bd` | Independent-console hub, multiple API dialects, model conversion/management |
| bemor187 darkgarlic | `b180d080f9f46ff8c0cd86a756d5bbc247149dd0` | Same-shape Qwen fine-tune and roadmap |
| bemor187 darkgarlic-cluster-2x | `bf23600b2e764c0a5f00a3dc551b4cfaec53eb16` | Experimental layer pipeline, sharding, planner, mask fix |

Scratch clones: `/tmp/ps4-garlic-research.OE0Q4A/`. No local modifications were made. These snapshots are research inputs, not branches containing original work.

## What the maintainer built for Qwen3.5

**MEASURED (source).** Garlic is a native Orbis application, built by OpenOrbis for FreeBSD-style x86-64 with `-march=btver2`. OpenCL C kernels are compiled ahead of time to GCN machine code; the console does not need an installed OpenCL runtime. The host writes PM4 command buffers, handles cache coherence explicitly, dispatches kernels through GNM and synchronizes submissions. Replacing this with Linux requires a backend for memory allocation, command submission and synchronization, not simply recompiling the Orbis executable. [Build target](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/build.py#L18-L38), [submission machinery](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine.c#L672-L760).

The engine separates three things that Gemini conflates:

- The architecture graph: full attention interleaved with gated DeltaNet, convolution state, norms, gates and model-specific RoPE/head layout.
- The numerical representation: Q4/Q3/SWAR layouts, embeddings read from disk, reordered/trimmed output rows and a low-bit KV cache.
- Serving policy: UI and audio memory borrowing, speculative draft verification, prompt batching, network endpoints and cache snapshots.

**MEASURED (source).** The shipped Qwen index is `PMQ5`, with 32 layers, hidden width 4096, intermediate width 12288, 16 query heads, four KV heads, head dimension 256, and the full-attention mask `0x88888888`. It describes 308 tensors. Its GPU-resident weight prefix is 4,068,630,528 bytes, or 3880.148 MiB. The on-disk embedding section is another 572,129,280 bytes, or 545.625 MiB; a token-id mapping follows it. The complete weight file and GPU-resident bytes are therefore different budgets. These values came from static parsing of [the checked-in index](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/assets_9b/model.idx), using [the loader's documented fields](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine.c#L303-L359).

**MEASURED (source).** The converter preserves three-bit gate/up tensors, rearranges other matrices into wave-friendly Q4 layouts, supports a frequency-ordered output vocabulary, and leaves input embedding rows for disk reads. The MTP draft head is separate. This is why using “9B times four bits” misses the design. See [converter layout](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/pc/convert_9b_q4s.py#L1-L19), [row fetch](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine.c#L606-L646).

**REPORTED.** The maintainer says an identically shaped Qwen3.5-9B fine-tune should need conversion only; he cites Ornith-1.5-9B without claiming a console test. He reports approximately 21 tokens/s without MTP versus 31-39 with it. Removing audio is supported, but MTP quality/acceptance should be rechecked after a fine-tune because the draft head was trained for its original checkpoint. [Maintainer explanation](https://github.com/leonardo-alegria/garlic-llm/issues/4).

## Native memory ledger and what headlessness actually buys

The following is a **static allocation estimate**, not measured process memory. It follows normal base-PS4 Qwen9B initialization with the checked-in kernels, TurboQuant 16K and prompt batch 32. No quantization-disable files or failed allocations are assumed. Arithmetic scratch data is in `evidence/garlic-native-ledger.json`.

| Native Qwen9B component | MiB | Evidence |
|---|---:|---|
| GPU weight prefix | 3880.148 | Static model.idx header |
| DeltaNet matrices and convolution state | 50.250 | 24 recurrent layers; engine.c 430-471 |
| Attention cache arena | 162.500 | 66 MiB lower block plus 96.5 MiB lendable upper block |
| Other engine allocations | 26.550 | Commands, kernel text, RoPE, logits, sampling, batching, work buffers and alignment |
| Core total | **4119.449** | Arithmetic sum following allocation order |
| Fanom server MTP block | 256.000 | Attempts 256 down to 224 MiB if necessary |
| Two server state snapshots with MTP carry | 100.531 | About 50.266 MiB per snapshot |
| Typical server total with 256 MiB MTP block | **4475.980** | Core plus above; about 68 MiB spare if actual arena is 4544 MiB |

The cache overallocates the upper region because it also serves as space for S3Gen in voice mode. A purpose-built text appliance could allocate exactly its needed quantized cache instead. The source-derived room is an optimization opportunity, not proof a larger model will now fit. [Core allocation order](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine.c#L398-L569), [MTP and snapshots](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/main.c#L2333-L2355).

| Outside/alongside that engine arena | Source-derived quantity | Implication |
|---|---:|---|
| Two 1080p RGBA video framebuffers | 16 MiB, rounded to 2 MiB | Remove in a genuinely display-free executable |
| Four cached UI screen copies | 32 MiB direct allocation | Also removable; allocator margin must be adjusted consistently |
| Six loaded font blobs | About 25.98 MiB plus lookup structures | Flexible-memory saving, not automatically Garlic-arena saving |
| Qwen CPU tokenizer | About 15.90 MiB plus allocator overhead | Can be removed from a strictly raw-token server; current server still loads it |
| Qwen embedding cache | 9 MiB plus tags | Optional speed/capacity tradeoff; disk embedding itself is not resident |
| Parakeet weights in regular chat mode | 338.879 MiB flexible memory | Already absent in Fanom server; cannot count this saving twice |
| Chatterbox T3 GPU weight prefix | 273.859 MiB plus cache/work | In chat mode MTP borrows its space; server gives MTP its own block |
| S3Gen weights | 94.552 MiB on disk | Borrow the upper KV region in voice mode; not an independent extra permanent allocation |

These quantities come from the checked-in indexes, file lengths and allocation code: [video](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/main.c#L103-L120), [screen pool](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/ui.c#L368-L389), [font loading](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/ui.c#L544-L572), [tokenizer allocation](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/tokenizer.c#L18-L49), [audio sharing](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/voice_tts.inc#L1-L9).

**INFERRED.** Switching from stock chat to Fanom server removes audio loading but spends much of the released GPU capacity on MTP and two prefix snapshots. Switching from Fanom server to truly screenless, raw-token serving removes roughly 48 MiB of explicit display allocations, fonts and optional CPU text handling. It does not magically add 1-3 GiB. Its effect on the final arena depends on actual allocation availability and the chosen cap/margin policy. This interaction is unresolved: current main sets `eng_margin_mb = 64 - ui_screen_pool_mb()`, so removing the 32 MiB screen pool also raises the margin back from 32 to 64 MiB unless changed. The 4608 MiB cap may remain the limiting step even after freeing the framebuffers. Do not add the 48 MiB display saving mechanically to the old arena size.

**MEASURED (source).** Flexible memory is also GPU-readable: Parakeet's fallback maps it with `sceKernelMapFlexibleMemory(..., 0x33, ...)`; an included diagnostic checks GPU reads/writes and bandwidth. A future multi-arena weight allocator could use this precedent. The current general LLM loader does not do that. The code's ordinary-chat comment says only about 20 MiB flexible remains after its roughly 339 MiB ASR allocation, so no evidence establishes another free GiB. [Flexible allocation](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine.c#L1485-L1502), [diagnostic](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine.c#L1755-L1808).

To settle a native capacity claim later, collect firmware/model, direct-memory size, free flexible memory and successful arena allocations before/after display removal. Then validate bandwidth and numerical correctness of any flexible-memory weight placement. Raising the numeric cap alone does not establish success, and this research performed none of those experiments.

## Maple's engine and context

**MEASURED (source).** `PMAP` selects a separate engine. Maple uses 24 layers, 256 experts, top eight routing, hidden width 2048, 16 query/four KV heads of dimension 128, clamped SwiGLU, and alternating sliding/global attention. The converter consumes `maple-preview-TQ1_0-head-Q4_K.gguf`, preserves TQ1_0 expert values, casts routers from FP32 to FP16, and rearranges rows into 64-row interleaved tiles. TQ1_0 uses 54 bytes per 256 weights, or 1.6875 stored bits/weight with scales, rather than the theoretical log2(3) alone. [Converter format](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/pc/maple/convert_maple.py#L1-L18), [ternary shader](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/shaders/maple.cl#L1-L25).

Eighteen sliding layers use 576 ring entries for a 512-token logical window; six global layers grow with context. From the official Maple geometry and actual engine allocation, FP16 KV is **212.25 MiB at 16K**, **404.25 MiB at 32K**, and **788.25 MiB at 64K**. These are mathematical allocations, not support claims. Two prefix snapshots additionally copy the sliding rings, about 20.25 MiB each. Global KV is retained in place; snapshots are not full independent sessions. [Cache/state implementation](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine_maple.inc#L917-L938).

**MEASURED (cross-lane file metadata).** The exact official GGUF revision `f5466f918e0c50cdb9d4d47a6f35813509a42a30` has 4,978,065,408 bytes of tensor payload. Its FP16 input embedding is 622,329,856 bytes; excluding it leaves **4,355,735,552 bytes = 4153.953 MiB** of GPU tensors, including a 166.922 MiB Q4_K output head. Converter alignment can add a little. This 4153.953 MiB figure is the raw GGUF-minus-input-embedding subtotal. The converter casts each router from FP32 to FP16, saving 24 MiB across 24 layers. Converted GPU tensors therefore total approximately **4129.953 MiB** plus alignment, and adding 16K FP16 KV plus two sliding-ring snapshots gives about **4382.703 MiB**, before command buffers, kernels and batched working storage. This explains why Maple fits but is tight. [Pinned GGUF artifact](https://huggingface.co/deepgrove/maple-preview-GGUF/tree/f5466f918e0c50cdb9d4d47a6f35813509a42a30).

Maple batching is tuned for this particular shape: optimized paths require width 2048, expert width 512, 256 experts and top-k at most eight. The shader compiles global attention with `MAX_SEQ 16384`; the converter also writes 16384. An extension needs updated shader layouts, allocations, protocol capacity, cache snapshots and correctness tests. It cannot be inferred from the model card's theoretical context.

## Bonsai and the next Qwen appliance

**Cross-lane verified inputs from the models researcher.** Bonsai 2.5 27B PTQ1_0 has a 5,993,834,848-byte artifact and 5705.561 MiB tensor payload. Its input embedding and untied output head are each already ternary, about 265.234 MiB each. Keeping input embeddings on disk still leaves 5440.326 MiB compute weights, around 896 MiB beyond an illustrative 4544 MiB arena, before recurrent state, context and scratch. It is not rescued by removing 48 MiB of display allocations, and the prelude's proposed extra head quantization saving is unsupported because those tensors are already low-bit.

A port must address all of the following, not only a converter:

| Requirement | Existing engine limitation | Work needed |
|---|---|---|
| PTQ1 numerical semantics | Maple is ordinary TQ1_0 ternary | Correct Prism format decoding plus its runtime Hadamard basis transform; preserve grouped GDN-value convention |
| 64-layer graph | Qwen PMQ5 stores a 32-bit full-layer mask and shifts by layer index | Extend representation or a verified regular-pattern helper across loaders, loops, caches and MTP |
| GQA ratio six | Existing attention accepts at most four queries per KV head | Adapt kernels and LDS/occupancy planning, then compare attention outputs |
| Larger DeltaNet geometry | Shipped 9B kernels/converter tuned for width4096 and32value heads | Audit width5120,48value heads, temporary buffers and matrix layouts |
| Long context | Qwen TQ implementation hardcodes two8192-token blocks | Generalize cache addressing, compile-time dimensions, partial reduction buffers and protocol bounds |
| Resident weight budget | One arena, all compute weights loaded together | Smaller artifact/model, deeper compression, multi-pool allocation, Linux backend, or explicit weight streaming |

Specific code anchors: [32-bit mask](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine.h#L139-L155), [shape rejection](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine.c#L426-L428), [GQA kernel arrays](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/shaders/attn.h#L39-L40).

DarkGarlic already contains a useful bounded-mask helper that extrapolates a verified regular pattern beyond32layers, avoiding undefined shifts; it is a donor, not a substitute for architecture validation. [Helper](https://github.com/bemor187/garlic-llm/blob/bf23600b2e764c0a5f00a3dc551b4cfaec53eb16/chat/layer_mask.h).

**INFERRED.** The native kernels remain valuable for future Qwen appliances: cache-coherent PM4 submission, Q4/Q3 matvec, prompt batching, DeltaNet state handling and speculative verification can be reused after configuration/shape checks. A Qwen generation name does not establish compatible graph, tensor layout, tokenizer or MTP behavior. Inspect exact config and checkpoint metadata first. The model appendix also identifies older Bonsai artifacts for comparison; they are not proposed substitutes for the chosen Bonsai 2.5 precision.

## APIs and the Ethernet gateway arrangement

The clean deployment for Tom is to keep orchestration, dsh/OpenWebUI and any gateway on his NixOS server. Each PS4 supplies inference over Ethernet. An API facade does not require putting Node, Python, Docker or an agent harness inside Orbis.

| Implementation | Console endpoint | Gateway endpoint and capability |
|---|---|---|
| Upstream source1.20 | PS4 HTTP8080: `/v1/models`, `/v1/chat/completions` withSSE, `/health`, `/openapi.json` | OpenAI text chat directly; single engine; tools ignored and reasoning disabled in this snapshot |
| Fanom Garlic Server | PS4 HTTP8080 adds `/v1/raw`, binary token input and line-oriented token output; UDP8099 discovery | Python or Mac companion defaults127.0.0.1:8000, exposes OpenAIchat/models plus Anthropicmessages/count_tokens, templates/tokenizes/parses tools on host |
| NickLabs | Console app HTTP11434; FTP2121; klog3232 | Host hub8080 supplies Ollama/OpenAI/Claude-facing APIs and independent-console routing |
| DJTOMATO PR24 | Native agent API, model select, tasks and speech | Candidate for fewer external adapters, but unmerged and requires hardware validation |

[Upstream API documentation](https://github.com/leonardo-alegria/garlic-llm/blob/e8263d9cea086297d826092b668d5c86a89a793a/README.md#api), [Python route dispatch](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/proxy/proxy.py#L527-L569), [NickLabs architecture](https://github.com/nickrobertsz/NickLabs-AI-at-Garlic-LLM/blob/d7aeaea8b38bcddeb032e2bc4c4266328bee22bd/nickai/docs/ARCHITECTURE.md).

Fanom's Python gateway can bind a specified address via `--host`; its default loopback is appropriate when dsh/OpenWebUI run on that same NixOS server. `--ps4` pins a console address; otherwise UDP discovery and LAN scanning are used. It has one engine lock, no continuous batching and no multi-console weight pool. Two PS4s can have two gateway instances on distinct ports and be routed explicitly by workload. Prefix cache benefits favor session affinity. [Gateway arguments](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/proxy/proxy.py#L797-L822).

Source caveats matter here:

- Console API defaults to no auth and includes wildcardCORS. An inherited optional Bearer-key file exists, but the raw gateway does not forward that key without a change. The companion's own default loopback Host validation and no-CORS behavior should not be attributed to the console.
- Native request parsing has a1MiB body cap and1024JSON-node cap in these source snapshots; large tool schemas can hit limits. The newer PR addresses this area.
- Prompt cache lives in RAM. Raw calls reuse an exact token prefix; direct `/v1/chat/completions` calls invalidate raw cache. New unrelated sessions can displace it. This is not a durable multi-user KV cache.
- Context checks reserve `prompt + max_new + 2 <= ctx_limit`. The advertised16K is total prompt-plus-reply, not16Kinput plus a free reply window.
- Tool-call parsing makes the protocol usable; it does not establish robust autonomous tool selection by a1B-active model.

Sources: [native API constraints/auth](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/api.c#L19-L27), [raw prefix logic](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/api_run.inc#L279-L341).

## GitHub community findings and evidence quality

**REPORTED.** Issue17 is the central Maple community thread. Fanom reports tests on a basePS4, firmware14.00 withGoldHEN; the original maintainer asks for a narrow Maple-engine PR. Fanom says there are no prebuilt releases yet. A later community tester reports a working Linux build and PS4Pro deployment, but that is not a test on Tom's original units. The thread is useful for performance, build pitfalls and model quality evidence. [Issue17](https://github.com/leonardo-alegria/garlic-llm/issues/17).

**MEASURED (GitHub metadata/source).** On Nov27, PR24 is open and unmerged. It combines Maple with native tool calling/reasoning, two prefix snapshots, live model switching, durable tasks andTTS. Its author reports557host checks; that does not establish console stability. Its pasted live-check output reports the system-prefix test as cold5.02s and new-session5.02s, and model switching is skipped. Therefore the pasted run does not prove every advertised feature. The code is a valuable appliance donor, with a smaller trusted base still preferable for initial deployment. [PR24](https://github.com/leonardo-alegria/garlic-llm/pull/24).

**MEASURED (source).** NickLabs is a substantial separate hub rather than a hidden upstream capability. It supports many independent consoles, model conversion and load/unload, and fair multiplexing of agents. Its large-model note explicitly says layer splitting is not implemented. Its weights-budget prose mixes decimalGB/GiB and should not replace a byte ledger. [Hub](https://github.com/nickrobertsz/NickLabs-AI-at-Garlic-LLM/blob/d7aeaea8b38bcddeb032e2bc4c4266328bee22bd/nickai/README.md), [large-model limits](https://github.com/nickrobertsz/NickLabs-AI-at-Garlic-LLM/blob/d7aeaea8b38bcddeb032e2bc4c4266328bee22bd/nickai/docs/LARGE-MODELS.md).

**MEASURED (source), REPORTED status.** DarkGarlic's2x branch has real sharding/protocol/engine code and host tests. Its docs explicitly say it has never run on PS4hardware. The stated14B/27Bspeeds are planner estimates. Its first milestone is to compare a split9B against oneconsole. The branch provides useful engineering donors, not evidence Tom can pool twoGarlic consoles today. [Cluster status](https://github.com/bemor187/garlic-llm/blob/bf23600b2e764c0a5f00a3dc551b4cfaec53eb16/docs/CLUSTER.md), [2xplan](https://github.com/bemor187/garlic-llm/blob/bf23600b2e764c0a5f00a3dc551b4cfaec53eb16/docs/PLAN-2X.md).

The maintainer's source1.20 and the HuggingFace1.19package are distinct. The stable packaged download is not evidence the source1.20API is present in it. PR24 also reports1.21withdrawal due to startup failures, and issue20 records experimental startup trouble. Do not select a new version only because its number is higher. [Stable package card](https://huggingface.co/garlic-llm/garlic-llm-ps4), [experimental failure](https://github.com/leonardo-alegria/garlic-llm/issues/20).

## Wider fork-network survey

**MEASURED (GitHub API snapshot).** Enumerated all 35 public forks returned by the upstream forks endpoint and compared each default branch against upstream `e8263d9`. Seven had commits ahead of that reference. Most of the other default branches were unchanged upstream snapshots or historical upstream positions. DJTOMATO and DarkGarlic feature branches were inspected separately because a default-branch-only survey would miss them. This does not prove there are no relevant private, unlisted or non-default branches. Raw comparison receipts are `evidence/garlic-fork-survey.json`.

| Additional ahead fork | Revision | Appliance relevance and limits |
|---|---|---|
| paultm214-wq/garlic-llm | `68ded3788d5bd36623cfd8160f625bba46ee1091` | Implements Wyoming speech transport, OpenWakeWord and tool calling; useful network-audio donor, still Parakeet/Chatterbox rather than Qwen ASR/TTS |
| germanf/garlic-llm-oc | `341a19a8ba1f688ce330e4b5b4d6334c5756c425` | Durable task-queue primitives and host-side Brave/DDG search bridges; supports keeping orchestration off the console |
| sacksso/Sackso_garlic-llm_Testing | `2c794b96aacdcc964ded623e99c8d52b3f2d7079` | Broad console tools, file/project handling and disk context snapshots; its context notes repeatedly distinguish host tests/builds from untested console behavior |
| tails1154/garlic-llm | `80fce14f03f17eb81ca78094c0aa2dc46b38aeee` | Earlier OpenAI API contribution; relevant lineage, not an additional inference architecture |

**REPORTED/source design.** The Home Assistant fork publishes speech on Wyoming port 10300 alongside HTTP 8080 and serializes GPU work. Its first TTS use sets up memory, disables MTP and reduces text context to 8K with TurboQuant. This is an existing example of an audio appliance sharing policy, not proof of real-time Qwen audio on Tom's units. [Pinned Home Assistant integration](https://github.com/paultm214-wq/garlic-llm/blob/68ded3788d5bd36623cfd8160f625bba46ee1091/README.md#home-assistant).

The German fork's web bridge runs on the host and sends bounded excerpts to the ordinary PS4 API. It does not add GPU memory or a new model architecture. [Bridge](https://github.com/germanf/garlic-llm-oc/blob/341a19a8ba1f688ce330e4b5b4d6334c5756c425/docs/web-search-bridge.md).

Sackso's context file describes saving a roughly 116 MiB KV-plus-DeltaNet prefix snapshot to disk and reattaching MTP afterward. It also explicitly marks that addition as untested on the console. The format/correctness checks deserve inspection before treating it as durable cache support. [Context notes](https://github.com/sacksso/Sackso_garlic-llm_Testing/blob/2c794b96aacdcc964ded623e99c8d52b3f2d7079/CONTEXTO.md).

## Native source lessons for the NixOS appliances

1. Keep the native source and author benchmarks as an implementation reference. The deployment prototype is the friend's Slim running NixOS, then the original permanent nodes. Record the actual driver heaps and physical-memory budget.
2. Use one small host gateway per console on the NixOS server. Qualify ordinary chat and a bounded tool round trip before treating it as an agent backend.
3. For any native reference build, the real display-free changes would be: skip video, fonts, controller and IME; auto-load a configured model; enable the API without controller input; provide network health/status; make errors visible in logs. Keep the GPU self-check.
4. Measure the resulting capacity ledger. Remove MTP only when its speed/capacity tradeoff is deliberate. Remove unused audio cache borrowing and CPU tokenization when using raw tokens only.
5. Preserve the published Bonsai 2.5 checkpoint and validate its supported Linux graph/backend. The existing Qwen/Maple implementations supply conversion and kernel references, without imposing their app allocation ceiling on the new runtime.
6. For Bonsai or later Qwen, validate converter output against a CPU reference, then each numerical kernel and one-layer output, then whole-model logits, then long context and snapshot restore, before performance tuning. PTQ Hadamard correctness precedes speed.
7. For the two desired audio services, use the separate model/runtime research lane. Garlic's Chatterbox/Parakeet implementation does not mean Qwen ASR/TTS weights can be dropped into it. Preserve correct encoder, decoder and vocoder behavior.
8. Compare Linux GPU inference with native after checking the currently supported PS4 kernel/Mesa path. Current Linux driver developments need to be included; “PS4 Linux is CPU-only” is not a justified blanket premise.

## Unknowns and proposed defaults

- Exact firmware, CUH revision, current storage/drive health and jailbreak state of both consoles are unknown. Default: inventory them before selecting packages; no firmware-update recommendation follows from this report.
- No measured memory capacity on Tom's hardware exists. Default: keep native arena cap, successfully mapped direct memory, free flexible memory and physical 8 GB as separate numbers.
- Removing all UI may change Orbis launch behavior and its memory distribution; source inspection does not prove a working screenless boot. Default: treat true headlessness as a small implementation-and-measurement milestone.
- Bonsai 2.5 native 27B currently exceeds the inspected arena even after embedding streaming. Default: preserve Bonsai 2.5 published precision and change the execution environment or memory access to exploit the physical 8 GB; stronger quantization and smaller substitutions are excluded from the proposed path.
- Fanom's latest code lacks a prebuilt release, ordinary startup blocks on a model picker, and 32K context needs work. Default: fork a pinned source only after recording these limits.
- Native inference is one engine per console. Default: use independent appliances and explicit workload routing over Ethernet; no cluster protocol is needed for Tom's stated API arrangement.
- This report did not qualify model quality, audio real-time factor, power draw, thermals, unattended restart or any console benchmark. Default: record them as acceptance criteria for subsequent testing, not as established benefits.
