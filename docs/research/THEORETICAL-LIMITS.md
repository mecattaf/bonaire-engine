> Historical research snapshot, 27 November 2026. Private operator/harness locators were removed or replaced with portable placeholders. Original technical claims and superseded proposals are retained as research history. Current repository status, package manifests and qualification records take precedence. See [snapshot policy](README.md).

# PS4 inference limits and appliance sweet spots

Current planning deliverable: [Gufo for PS4 performance and implementation scope](GUFO-PS4-SCOPE.md), including explicit throughput estimates, native Garlic/Linux backend distinctions, full-roster preservation and the seven-to-eight-hour session plan. This supersedes any earlier implication that alternatives or a generic reference-runtime launch are the product.

Latest specialist synthesis: [Bonsai, Gemma and Qwen speech](SPECIALISTS.md). It adds the concrete MLX plus llama.cpp to Garlic adaptation map, counts Prism's generated transform tensors, and updates complete multimodal/audio packages and current runtime capabilities. Its source-pinned ledgers refine the earlier subtotals below.

27 November 2026.

**INFERRED conclusion:** An 8 GB GDDR5 PS4 is a meaningful inference appliance. Garlic already demonstrates useful text, speech and sparse-model execution on its GPU. The next step is to apply that engineering method under NixOS, using the physical memory rather than its original Orbis application budget. Published Bonsai 2.5 at unchanged precision is a concrete target, and existing runtime code also offers useful speech, decision and shared-prompt concurrency paths.

**REPORTED requirements:** The permanent fleet consists of two original 500 GB PS4s at home, one Japanese and one European. A friend's Slim is the available prototype. All inference runs fully headless under NixOS, connected by Ethernet through the BE550 to the NixOS gateway. Orbis may remain on disk for boot/recovery and dual boot, inactive during inference. The text-context floor is **16,384 total tokens, prompt plus reply**. Preserve Bonsai's published model, FP16 attention KV and FP32 recurrent state. Further model or cache quantization is excluded. Concentrate effort on two or three major optimizations.

Evidence convention: **MEASURED** below means source inspection, metadata parsing or arithmetic; **REPORTED** means an implementer or publisher reports a result; **INFERRED** means a design or conditional bound. No PS4 tests, model runs, builds, boot changes or deployments were performed. Hardware throughput remains to be measured.

## Why Garlic used about four gigabytes

**MEASURED:** Garlic is an Orbis application. Its allocator caps its base-console probe at 4608 MiB, probes available contiguous allocations downward and subtracts a margin. The running app still shares the machine with Orbis. Its selected arena is an application policy and allocation result, not the physical capacity of the PS4. Wiping its disk is unnecessary to change that runtime: the established exploit/kexec handoff starts Linux, which takes over the physical memory map. [Native allocator](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine.c#L156), [Linux handoff](https://github.com/fail0verflow/ps4-kexec/tree/e79feb87311f79084ee63a354e5646135efc4ac5).

The inspected Qwen server's **source-derived allocation ledger** is:

| Inside the native engine arena | MiB |
| --- | ---: |
| Qwen 9B resident weights | 3880.15 |
| Recurrent/convolution state | 50.25 |
| Allocated attention-cache regions | 162.50 |
| Other inference buffers and kernels | 26.55 |
| MTP speculative-decoding reservation | 256.00 |
| Two saved prompt-state copies | 100.53 |
| Total | **4475.98** |

Outside that arena are display buffers, fonts, CPU tokenizer/embedding caches and the running OS environment. Another 545.63 MiB of input embeddings stays on disk and is fetched by row. The source ledger does not account for every other physical byte on a live console. The configured margin also changes when the UI screen pool succeeds, so deleting 48 MiB of display allocations does not automatically add 48 MiB to the engine arena. [Independent accounting](MEMORY.md), [full source audit](GARLIC.md).

**INFERRED:** The useful transfer from Garlic is its engineering process: exact tensor accounting, packed GPU execution, efficient layouts, bounded working memory, selective row I/O, prompt-state reuse and measured kernels. Its Orbis allocation limit does not transfer to the NixOS design.

## What the established baselines actually prove

| Baseline | Existing evidence | Lesson to transfer |
| --- | --- | --- |
| Parakeet STT | A complete PS4 audio pipeline, with approximately 339 MiB of converted weights | Optimize the complete frontend, encoder and decoder; file size alone does not establish speech latency |
| Qwen 3.5 9B | Mixed Q3/Q4 packed weights, 16K context, recurrent state, prompt batching and MTP; author reports roughly 31-39 generated tokens/s | Separate representation, graph, prefill, decode and speculation; specialize actual repeated shapes |
| Maple 20B-A1B MoE | Dedicated ternary engine; author reports approximately 104 tokens/s initially, around 80 at 14K, and 200 prompt tokens/s | Total stored parameters and active work are different; optimize expert routing, full head and state together |

These are **REPORTED results and inspected implementations**, not measurements of the new NixOS runtime. Maple is the identified 20B-A1B model in the supplied material. [Maintainer discussion](https://github.com/leonardo-alegria/garlic-llm/issues/4), [Maple community thread](https://github.com/leonardo-alegria/garlic-llm/issues/17), [Parakeet implementation](https://github.com/leonardo-alegria/garlic-llm/blob/e8263d9cea086297d826092b668d5c86a89a793a/pc/parakeet_ref.py).

**MEASURED:** Garlic's mixed recipe is not a literal whole-model 3.5-bit rate. Q3 blocks consume 3.5 stored bits per element including scales, Q4 consumes 4.5, and the represented complete weight file is about 4.14 bits per element. The executable converter defaults preserve the mixed Q3 gate/up matrices, then rearrange their layout. Its output head retains all valid tokenizer IDs; a smaller MTP proposal head is verified against the full target vocabulary. [Conversion and vocabulary audit](METHODOLOGY.md).

**MEASURED:** Maple's converted compute weights occupy approximately 4129.95 MiB plus alignment. The converter preserves ternary expert values but casts routers from FP32 to FP16, saving 24 MiB. That is a numerical change in the existing baseline, distinct from repacking, and it is not an instruction to change Bonsai. [Converter](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/pc/maple/convert_maple.py#L150).

### The model-specific workarounds in the forks

| Source | Actual adaptation | What the PS4 appliances learn |
| --- | --- | --- |
| Fanom Maple | Separate model header and engine; new ternary kernels, expert routing and tiled packing; sliding/global cache; disk embedding rows | Add the required graph and codec explicitly, then optimize its real active tensors and state |
| Fanom server | Host owns template/tokenization and tool parsing; console takes token IDs; exact-prefix snapshots | Keep the appliance's execution boundary small and account for checkpoint lifetimes |
| DJTOMATO / NickLabs | Model selection, load/unload, native agent endpoints or independent-console routing | Reuse lifecycle and serving mechanisms without assuming model sharding or pooled RAM |
| DarkGarlic experimental branch | Wider-layer-mask helper and explicit sharding/protocol work | Useful implementation donors, with hardware qualification still required |
| Wyoming speech fork | Network speech transport, serialized GPU jobs and explicit speech/text memory sharing | Port the complete modality graph and deliberately schedule its buffers |

The first two have concrete model/runtime code and author console reports. The others contain capabilities with differing test status; a merged feature, host test and hardware result are distinct evidence. The survey covered 35 public fork default branches and relevant feature branches. [Fork inventory and source pins](GARLIC.md).

**INFERRED:** For Bonsai, transfer that process into its required runtime. Current Prism already supplies its PTQ, signed Hadamard and hybrid graph, so the main work is qualifying GPU memory placement, executing those operators efficiently and managing shared state under NixOS. There is no need to force the checkpoint through Garlic's Qwen-specific file layout. [Exact conversion and adaptation process](METHODOLOGY.md).

## Bonsai capacity without further quantization

**MEASURED:** The published PTQ1_0 file is 5,993,834,848 bytes. Its tensor payload is 5705.56 MiB, including input embeddings and the complete untied output head. One live FP32 recurrent/convolution state is 149.625 MiB. Its 16 full-attention layers need 64 KiB of FP16 KV per context position. [Published artifact](https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-GGUF), [exact geometry and tensor inventory](MODELS.md).

| One live sequence | Packed weights plus FP16 KV and FP32 state | Space below the inspected 8046 MiB ordinary-memory map |
| --- | ---: | ---: |
| 16K total tokens | 6879 MiB | 1167 MiB |
| 24K | 7391 MiB | 655 MiB |
| 32K | 7903 MiB | 143 MiB |
| 32K, unchanged input embedding read by row | 7638 MiB | 408 MiB |

These are **source-derived subtotals before OS, driver, scratch and loading overhead**. The comparison uses the loader's 128 MiB static carveout; a stable smaller carveout could recover another 64-96 MiB. Static VRAM and GTT share the console's physical GDDR5, so reported heaps must be counted once. [Loader map](https://github.com/ArabPixel/ps4-linux-loader/blob/de22b91e58ecbb7151cb622047e2786f9a9b9965/linux/ps4-kexec-common/linux_boot.c#L91).

**INFERRED sweet spot:** Qualify the 16K floor, then 24K as the initial useful operating range. Pursue 32K with measured allocation and lifetime work. The input-embedding option saves capacity without changing any values: a token needs one roughly 1120-byte row, not the complete table. Its disk latency and row-cache behavior still need measurement. The full output head is required each decode step and has a different I/O cost.

**INFERRED limit:** At 64K, the same complete resident tensor/state subtotal is approximately 9951 MiB. It cannot be made resident in one eight-gigabyte console by changing an allocation flag. Exact-precision streaming or explicit two-node layer partitioning can extend capacity; those are separate execution designs with transfer costs, rather than a cache-quantization proposal.

## Performance bounds and the kernels worth improving

**REPORTED:** The base PS4's nominal memory interface is 176 GB/s and its GPU is rated at 1.84 TFLOPS. These are hardware specifications. They do not establish achieved GTT bandwidth, shader occupancy or application token rates. [Sony specification](https://sonyinteractive.com/en/press-releases/2013/sony-computer-entertainment-inc-introduces-playstation4-ps4/).

For an ordinary one-token decode pass, an **inferred weight-only model** is:

`steps per second = effective weight bandwidth / active weight bytes read per step`

| Model's active weight sweep | At hypothetical 40 GB/s | At hypothetical 80 GB/s | At nominal 176 GB/s |
| --- | ---: | ---: | ---: |
| Mixed Qwen 9B | 9.8 | 19.7 | 43.3 |
| Published Bonsai 2.5 | 7.0 | 14.0 | 30.9 |
| Converted Maple selected path | 105.0 | 209.9 | 461.8 |

**These are arithmetic scenarios, not speed predictions.** KV reads, recurrent-state updates, unpacking, Hadamard transforms, arithmetic, dispatches and synchronization add work. Including optimistic one-read KV/state traffic reduces Bonsai's nominal 16K scenario to about 24.9 steps/s, still without an actual shader or bandwidth measurement. Batching and MTP alter work per emitted token, so these one-pass figures are not universal speculative-throughput limits. [Full formulas and sensitivity analysis](LIMITS-EVIDENCE.md).

**MEASURED / INFERRED:** Maple illustrates why profiling matters. Its full output head contributes about 46% of the converted active-weight traffic; selected experts alone do not explain its cost. Bonsai's very low stored bitrate also makes unpacking, basis transforms and arithmetic more important. Dense-equivalent FLOPs are useful workload descriptors, but ternary sign/add algorithms need not execute a conventional multiply for every weight.

**REPORTED donor evidence:** Mature community implementations demonstrate substantial gains from execution changes alone. A matched Strix experiment improved prefill from 1120 to 1839 tokens/s through a tiled transpose, with identical perplexity and zero measured KL divergence; a separate Gufo allocation experiment restored 42.53 to 73.77 tokens/s while retaining the same arithmetic and accounted resident bytes. These are Strix results, not PS4 forecasts. The transferable lessons are memory-access layout, ownership and measured state reuse. Strixflerp is one bounded example of that process. [Primary measurements and conditions](COMMUNITY-DONORS.md), [brief Strixflerp note](STRIXFLERP-NOTE.md).

**INFERRED:** Optimize the dominant measured cost, such as packed PTQ decode/GEMV, signed-Hadamard reuse, full-head projection, GDN state movement or prompt matrix tiling. Preserve weight values, transforms, output vocabulary, cache precision and the mathematical graph. Readable output is insufficient evidence: compare operator results, layer states and model logits against the same published packed model.

## Shared prompts change the concurrency envelope

**MEASURED:** Current Prism already has unified KV, shared prefix cells, recurrent state branching and multiple completions from one processed parent prompt. Its server need not allocate two complete independent 16K prefixes for two variants. [Pinned source and exact configuration](FLEET.md).

An **inferred source-supported qualification case** is:

| Shared-prompt component | MiB |
| --- | ---: |
| One copy of Bonsai tensors | 5705.56 |
| One 16K FP16 attention prefix | 1024 |
| Two writable recurrent/convolution states | 299.25 |
| Two independent 512-token FP16 suffixes | 64 |
| Total before OS, driver and scratch | **7092.81** |

That is approximately 6.93 GiB. It preserves precision and exceeds the 16K floor for each branch. It is a useful target for variants of one prompt, conditional on correct backend state sharing, allocation and cancellation. It is not a PS4 test result. A diagnostic single sequence remains useful for correctness, without becoming a product concurrency ceiling.

**INFERRED:** Two permanent nodes can also run independent replicas, each with its own long history, or specialize into text and speech/decisions. Keep the gateway's queue and session affinity simple. Compare useful completed results per minute and per-result latency; increasing an API slot count alone is not throughput optimization.

**INFERRED:** Layer partitioning is an explicit longer-context option. A 5120-element FP32 hidden vector is 20 KiB, so one boundary per decode token is small relative to Gigabit Ethernet. Per-layer collectives are a different, much heavier pattern. A balanced split of the 64K live payload is roughly 5 GiB per console before overhead, demonstrating a capacity route without lowering precision. It requires a correct distributed runtime and consumes both nodes; it does not automatically make a single prompt faster. [Network calculations](LIMITS-EVIDENCE.md).

## Useful fleet roles

| Operating profile | Why it is useful | What decides the final choice |
| --- | --- | --- |
| Bonsai text node plus speech node | Keeps the main model resident and provides a complete assistant pipeline | Text task quality and cold/warm latency; complete STT/TTS latency and memory |
| Two text replicas | Parallel prompt variants or independent jobs | Useful answers per minute, prefix reuse and diversity |
| Small typed decision service | Routing, triage and bounded evaluation without chat generation | Label accuracy, calibration and whole-prompt working memory |
| Optional embedding service | Compact retrieval work near stored data | Retrieval quality and interference with the principal service |

These are **inferred profiles**, not three or four permanently available nodes. The second console's role can change through a measured unload/load policy.

**MEASURED:** Existing Linux CPU/Vulkan paths cover newer Qwen speech pipelines and typed d1/small-d3 models. Their exact checkpoint and runtime matter. Original ASR 1.7B plus original TTS 1.7B pipeline payloads already exceed eight GiB together; sequential residency is one precision-preserving option. Existing published audio formats are separate choices to evaluate, never silent substitutions. Speech benchmarks must include frontend, decoder and codec. A newer model is assessed on the required languages and recordings rather than assumed universally superior. [Role and artifact comparison](ROSTER.md), [audio implementation audit](AUDIO.md), [decision runtime audit](FLEET.md).

**REPORTED / SOURCE-DERIVED shortlist:** Use Unsloth public quants by default, with Bonsai retaining its own published format. The requested Gemma candidates have existing runtime graphs and useful full-precision-cache envelopes. A conservative single-sequence comparison below uses the larger nonflash V-cache allocation where relevant, rather than assuming the favorable flash path works on GFX7:

| Candidate | Tensor payload plus FP16 cache at 16K | At 24K | Role suggested by capacity |
| --- | ---: | ---: | --- |
| Gemma 4 E4B, Unsloth Q4_K_M | 5048 MiB | 5176 MiB | Specialist generation with substantial working and concurrency headroom |
| Gemma 4 E4B QAT, Unsloth UD-Q4_K_XL | 4321 MiB | 4449 MiB | Alternative published QAT artifact; compare quality with the original-model quant |
| Gemma 4 12B Unified, Unsloth IQ4_XS | 7185 MiB | 7505 MiB | Near-full-memory candidate with tight scratch requirements |
| Gemma 4 12B Unified, Unsloth UD-IQ3_XXS | 5530 MiB | 5850 MiB | Existing smaller artifact with materially more working room; task quality must be measured |

These are **source-derived lower subtotals**, excluding OS, driver, graph/prefill buffers, metadata and loading peaks. E4B's effective name conceals nearly eight billion stored parameters, including a large per-layer embedding table. Its 18 layers that reuse KV and its sliding attention are important capacity features. The 12B model is a real Gemma 4 Unified release, not Gemma 3 relabelled. Optional multimodal projectors and MTP are excluded here. The compact flash path would reduce the cache further without changing its FP16 precision, subject to backend qualification. [Exact artifacts, configurations and cache arithmetic](GEMMA.md).

**INFERRED:** The immediate decision shortlist remains the smaller d1/d3 choices, rather than d3-flash. Halogen's small-model roster also illustrates useful appliance roles: a 0.8B decider, d3-lite/nano, embeddings, reranking and guards, alongside Qwen speech. Their NPU packaging is a reference for selecting capabilities; PS4 execution uses a qualified CPU/Vulkan graph or a focused GCN adaptation. Typed noncausal decisions have their own input and batching requirements and cannot assume generative prefix reuse. [Halogen roster](https://peonist.ai/halogen/index.html), [small decision implementation evidence](FLEET.md). The d3-flash probe is retained as [deprioritized research](D3-FLASH.md).

**INFERRED:** The 500 GB drives support a substantial artifact roster, NixOS and recovery installations, fixtures, voices, jobs and exact checkpoints. Keep the chosen serving weights resident for predictable latency. Small input-row reads and full dense-weight paging have very different access patterns; disk capacity should be used deliberately rather than dismissed or treated as bandwidth-free working memory.

## The three major optimizations

1. **Expose the memory and eliminate duplication.** Boot NixOS, qualify the current kernel/Mesa path, remove artificial TTM/RADV heap limits and load one packed weight copy with bounded staging. Source identifies an approximately half-RAM TTM default and split APU heap presentation as concrete controls. These are far larger gains than deleting a few UI buffers. [NixOS GPU execution path](LINUX-GPU.md).
2. **Execute the existing low-bit graph efficiently.** Start from one coherent Prism revision, `43f31f400c66dd44ce52a044119db77c271fed06`, with PTQ1_0, signed Hadamard, grouped GDN and scalar Vulkan paths already implemented. Validate on GFX7, profile and tune the dominant kernels. Adapt Garlic's useful tiling and memory techniques where they address an actual cost. [Engineering method](METHODOLOGY.md).
3. **Reuse prompt work and branch state correctly.** Qualify unified KV and parent-prompt fanout, preserve exact recurrent state, then use both nodes as replicas or specialized workers. Avoid duplicate prefixes and unconstrained checkpoint copies. This improves the workload the user actually described. [Existing branching mechanisms](FLEET.md).

**INFERRED process:** Freeze the published artifacts and numerical contract; inventory tensors and operators; establish reference outputs; qualify the Linux allocation path; validate kernels and whole-model state; profile real prompts; apply those three optimizations; then qualify API behavior and long-running operation. The Slim establishes the procedure. Each original console receives its own driver, memory, Ethernet, thermal and recovery qualification. NixOS packaging belongs in the existing fleet, with heavy builds on Strix and explicit Jaguar CPU flags.

## Unknowns and proposed defaults

- Actual PS4 Linux bandwidth, operator placement, peak scratch and sustained speed remain unmeasured. Default: preserve the source-derived envelopes and obtain hardware receipts before publishing performance claims.
- The text floor is 16K total context. Default: qualify it at the fixed precision, then 24K/32K and shared-prompt branches; do not reduce precision or truncate inputs to claim success.
- Full-memory and shared-KV capabilities exist in source but are not qualified on these consoles. Default: use the pinned runtime and measured kernel/driver heap settings, retaining failure evidence.
- Dual boot is acceptable. Default: retain Orbis boot/recovery components on disk, inactive during NixOS inference; no wipe is required by this plan.
- The second permanent node's best role depends on actual demand. Default: compare speech specialization, typed decisions and replica operation as explicit profiles rather than adding a new orchestration framework.
- Public quant preference is Unsloth except Bonsai. Default: pin exact published artifacts and test their task quality; preset names alone do not establish equivalent tensor precision or answers.
- Additional optimizations wait for evidence that they matter. Default: focus implementation on memory access, packed execution and prompt reuse.
