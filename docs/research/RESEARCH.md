> Historical research snapshot, 27 November 2026. Private operator/harness locators were removed or replaced with portable placeholders. Original technical claims and superseded proposals are retained as research history. Current repository status, package manifests and qualification records take precedence. See [snapshot policy](README.md).

# PS4 inference appliance feasibility

The current synthesis is [PS4 inference limits and appliance sweet spots](THEORETICAL-LIMITS.md). This companion retains the broader source investigation.

27 November 2026. End state: two 500 GB first-generation PS4s at home, one Japanese and one European, become bespoke members of Tom's NixOS fleet. They run fully headless over Ethernet through the BE550, serving specialized models or concurrent variants of prompts to the NixOS gateway. An available Slim belongs to a friend and is the first test/setup machine. NixOS is mandatory on the PS4 nodes. Gaming is unnecessary. Primary targets include unchanged Bonsai 2.5, newer Qwen speech recognition and synthesis, and typed decision inference.

**REPORTED, Tom's binding target:** Use the console's physical 8 GB GDDR5 for Bonsai 2.5 at its published precision and for subsequent inference appliances. Further model or cache quantization and older or smaller Bonsai substitutes are outside the proposed path. Orbis may remain on disk for boot/recovery and dual boot, inactive while NixOS inference runs.

**INFERRED:** The central engineering task is to expose that memory to the inference engine. Garlic demonstrates that the GPU is useful; its present Orbis application allocation is a limit to get past. A headless Linux environment reached through kexec can repurpose memory previously held by Orbis, and current PS4 GPU support gives a concrete route to investigate. Reusing Prism's PTQ1_0 Vulkan implementation could be a shorter path than porting every Garlic operator to a new backend. A minimal DRM backend reusing Garlic's compiled kernels remains another route. Both require measured memory placement, correctness and throughput.

Evidence convention: **MEASURED** means source inspection, metadata parsing or arithmetic in this research; **REPORTED** means a maintainer, model publisher or hardware vendor reports a result; **INFERRED** means an engineering conclusion to qualify on the consoles. No on-console tests, model inference, builds, exploits, disk changes or deployments were performed. Read a source-derived memory estimate as an estimate, never as an observed peak on Tom's hardware.

## Reading order

This report brings together the decision-relevant findings. Companion files retain deeper source evidence:

- [Garlic source, issues and forks](GARLIC.md).
- [Model formats, Bonsai and context calculations](MODELS.md).
- [Platform, Linux, NixOS and boot](PLATFORM.md).
- [Full-memory independent audit](MEMORY.md).
- [NixOS GPU execution path](LINUX-GPU.md).
- [Qwen speech appliances](AUDIO.md).
- [Fleet roles, concurrency and decision models](FLEET.md).
- [NixOS gateway and Gufo inspiration](INTEGRATION.md).

## What the Qwen 3.5 maintainer built

**MEASURED:** Garlic is a model engine specialized for the PS4, rather than a port of a generic GGUF runtime. Its CPU code drives native Orbis allocation and GPU submission; compiled compute shaders implement the inference operators. The shader toolchain targets the compatible `bonaire` GCN 1.1 ISA. The package contains its own model index, packed weights and compiled kernel bundle. [Upstream source snapshot](https://github.com/leonardo-alegria/garlic-llm/tree/e8263d9cea086297d826092b668d5c86a89a793a), [compiler](https://github.com/leonardo-alegria/garlic-llm/blob/e8263d9cea086297d826092b668d5c86a89a793a/pc/gpu.py).

**MEASURED:** The Qwen3.5 9B index describes 32 layers, hidden width 4096, 16 query heads, four KV heads and head dimension 256. Its attention mask `0x88888888` selects eight full-attention layers; the others carry convolution and recurrent DeltaNet state. The engine implements that mixed graph, quantized projections, the attention cache, token generation and a separate MTP path. This specialization explains both its speed and the limits of a simple weight-file swap. [Engine data structures](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine.h), [model loading and allocation](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine.c).

**REPORTED / MEASURED:** Upstream compresses the especially large gate and up projections to three bits while retaining higher precision elsewhere. Its checked-in index puts 3,880.15 MiB of weights in the GPU arena; an approximately 545.63 MiB input embedding section is accessed from disk. On-disk model size is consequently not the same as resident GPU weight size. Upstream's reported base-console generation rates use its particular quantization and speculative implementation; they do not predict the speed of every 9B or 27B checkpoint. [Upstream design explanation](https://github.com/leonardo-alegria/garlic-llm/blob/e8263d9cea086297d826092b668d5c86a89a793a/README.md), [engine implementation](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine.c).

**INFERRED:** The reusable appliance foundation is the GPU command machinery, allocator, matrix kernels, normalization, attention, DeltaNet implementation, conversion tooling and reference workflow. A successor requires a comparison of the actual graph and every tensor layout. The useful question is which operators and dimensions match, rather than whether both models have Qwen in their name.

## Native memory and what headlessness can recover

**MEASURED:** The inspected server fork first queries direct memory, caps its attempt at 4608 MiB on a base console, probes allocations downward in 32 MiB steps, then subtracts a configurable margin. When the 32 MiB UI screen pool succeeds, main.c sets that margin to 32 MiB; otherwise it is 64 MiB. The arena equals the actual successful probe minus the chosen margin. The 4544 MiB example below is one possible result, not a quantity derived from the cap alone. This is a software policy plus a successful-allocation condition, with no proof that it is the PS4's immutable ceiling. [Allocator, line 156 onward](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine.c#L156).

**MEASURED, static estimate:** For the checked-in Qwen 9B configuration, the engine allocation ledger is approximately:

| Allocation | MiB |
| --- | ---: |
| Resident weights | 3880.15 |
| Recurrent and convolution state | 50.25 |
| Allocated 16K attention-cache regions | 162.50 |
| Other core buffers and kernels | 26.55 |
| Core subtotal | 4119.45 |
| Server MTP reservation | 256.00 |
| Two state snapshots | 100.53 |
| Server total in this configuration | 4475.98 |
| Remainder of an assumed 4544 MiB arena | 68.02 |

The ledger is derived from the model index and allocation expressions, with the exact assumptions retained in [GARLIC.md](GARLIC.md). It excludes unrelated process and OS allocations and does not demonstrate a successful full-size arena on either console.

**MEASURED / INFERRED:** The server build removes conversational voice and dictation, but retains a visual model picker, framebuffers, screen storage, fonts, controller setup and video initialization. A truly headless build can remove approximately 48 MiB of direct display allocations and around 26 MiB of font data in flexible memory, subject to allocator/margin interactions. Sending only token IDs from the gateway can also avoid console tokenization work. These are useful savings measured in tens of MiB. Removing MTP or a snapshot saves additional explicit allocations but changes functionality or performance. None of these should be counted twice as both a smaller buffer and a larger arena. [Startup and model picker](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/main.c#L2231).

**MEASURED:** Native code can also map GPU-readable flexible memory: upstream uses that path for approximately 338 MiB of Parakeet weights and includes a GPU-access probe. This makes a multi-pool allocator a legitimate investigation. It does not establish another freely available gigabyte or identical sustained bandwidth. [Flexible-memory allocation](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine.c#L1485).

**INFERRED:** An imperative appliance build should select a configured model automatically, initialize networking and inference without controller input, avoid requiring successful video initialization, and report allocations and readiness over the network. The current fork's server label alone does not establish these properties: ordinary startup waits for Cross, and video failure enters a sleep loop. Native process headlessness and unattended recovery from a cold console boot are separate engineering tasks.

## Using the physical memory for unchanged Bonsai 2.5

**MEASURED / INFERRED:** The Linux loader's ordinary RAM map before its selected VRAM carveout totals approximately 8174.04 MiB. GPU-visible system pages and static VRAM share this physical pool. The target design keeps one packed copy of the published PTQ1_0 weights accessible to the GPU, preserves its Hadamard transforms, and bounds temporary buffers. It avoids retaining a second complete host copy after upload or dequantizing the entire checkpoint to a larger persistent representation. [Loader memory map](https://github.com/ArabPixel/ps4-linux-loader/blob/de22b91e58ecbb7151cb622047e2786f9a9b9965/linux/ps4-kexec-common/linux_boot.c#L91), [Prism backend](https://github.com/PrismML-Eng/llama.cpp).

| Baseline component at published weight precision | 16K context | 32K context |
| --- | ---: | ---: |
| PTQ1_0 tensor payload | 5705.56 MiB | 5705.56 MiB |
| FP16 attention KV | 1024 MiB | 2048 MiB |
| FP32 recurrent matrices | 144 MiB | 144 MiB |
| Convolution history | 5.625 MiB | 5.625 MiB |
| Subtotal before scratch, kernels and operating system | 6879.19 MiB | 7903.19 MiB |
| Remainder of the inspected physical map | 1294.85 MiB | 270.85 MiB |

All entries are **source-derived arithmetic**, with no console allocation result implied. The 16K subtotal leaves a meaningful engineering budget to investigate. The 32K subtotal requires much tighter handling of scratch, state snapshots and memory placement; it is not qualified by the total alone. This baseline preserves FP16 KV and FP32 recurrent state as well as the published weights, so cache quantization is not silently used to make the result fit. A second full hybrid-state snapshot adds roughly 149.625 MiB, and keeping two adds about 299.25 MiB. A lean appliance should allocate checkpoints deliberately.

**INFERRED:** The immediate source probe is therefore memory-first: determine how the Linux Vulkan/DRM implementation maps the packed model into shared GDDR5, which memory heaps are exposed, whether large allocation and buffer-addressing limits permit the graph, and the peak during loading and batched prefill. The deployment is NixOS; the backend choice is an existing Vulkan implementation or a custom submission path where it supplies a material benefit. The detailed [Linux GPU review](LINUX-GPU.md) and [independent memory audit](MEMORY.md) provide the concrete options and remaining gates. Input-embedding row streaming can save approximately 265.23 MiB at unchanged precision for the tighter 32K target; its page cache and staging must still be counted.

## Bonsai 27B has several materially different versions

**MEASURED:** The published artifacts establish the following comparisons. Sizes below are whole files; runtime metadata, resident layout and precision support still matter.

| Model artifact | File bytes | GiB | Native consequence |
| --- | ---: | ---: | --- |
| Ternary Bonsai 2.5 27B PTQ1_0 | 5993834848 | 5.582 | Exceeds current direct arena before context |
| Same model PQ2_0 | 7253354848 | 6.755 | Larger representation; cannot substitute it in the same budget |
| Same model Q2_0 | 7673194848 | 7.146 | Larger upstream-oriented representation |

Source: [Bonsai 2.5 files and runtime requirements](https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-GGUF). Exact metadata and header-derived arithmetic are retained in [MODELS.md](MODELS.md).

**MEASURED:** Ternary Bonsai 2.5's tensor payload alone is approximately 5705.56 MiB. Its input embedding and untied output head each occupy approximately 265.23 MiB and are already extremely compressed. Streaming the input embedding leaves approximately 5440.33 MiB resident weights, 896.33 MiB over the assumed 4544 MiB arena before state, KV cache and scratch. Even removing both matrices from that arena leaves approximately 5175.09 MiB. The output head is needed for every generated token; treating it like a single-row input-embedding read is invalid.

**MEASURED:** PTQ1_0 stores blocks of 128 weights using 26 bytes of trits and a two-byte scale, or 1.75 bits per weight. The selected backend must retain these packed values and the associated transforms. Further weight quantization, pruning and distillation are outside the proposed path.

**MEASURED:** Bonsai 2.5 additionally requires Hadamard activation transforms. The existing Maple ternary shader is not sufficient by itself. Its 64-layer hybrid graph also exceeds the existing Qwen engine's 32-bit attention-layer mask; its 24-query-head/four-KV-head grouping ratio is six, while an inspected engine check permits no more than four. These are concrete porting changes independent of memory. [Prism implementation](https://github.com/PrismML-Eng/llama.cpp), [Garlic engine](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine.c), [Prism release](https://prismml.com/news/bonsai-2-5-27b).

**REPORTED:** Other Bonsai versions and their formats are recorded in the model appendix for identification. They are not proposed replacements for Tom's chosen precision or target.

## Context length needs both memory and an engine implementation

**MEASURED:** The Bonsai 2.5 configuration has 64 layers, with 16 full-attention layers and 48 recurrent layers, four KV heads and head dimension 256. For one sequence, the growing KV storage is:

`tokens × 16 layers × 4 heads × 256 dimensions × 2 for K and V × storage per element`

| Context tokens | FP16 KV |
| ---: | ---: |
| 16384 | 1024 MiB |
| 32768 | 2048 MiB |
| 65536 | 4096 MiB |

The recurrent matrix state contributes approximately 144 MiB at FP32, before convolution and scratch. That state precision and FP16 KV remain the baseline. Table entries are source-derived arithmetic, not backend support claims. Garlic's existing low-bit cache is historical implementation evidence and is not a proposed further quantization step for Bonsai. [Model configuration and calculations](MODELS.md).

**MEASURED / INFERRED:** Garlic's current Qwen cache path implements 16K using two 8192-position regions. A 32K or 64K appliance requires changes to allocation, offsets, RoPE, attention reductions, state handling, API limits and quality tests. A small enough KV calculation does not create an existing context flag. In a hybrid model, prefix reuse also requires the correct recurrent state at the matching position. A cache on disk reduces repeated prompt work; it does not enlarge the live attention window.

**INFERRED:** Use 16K as an initial qualification point for unchanged Bonsai 2.5, then pursue 32K and longer with explicit memory and correctness results. This does not impose a permanent context ceiling. Long-context engineering should address cache placement, prefill working storage and checkpoint policy before changing numerical precision.

## Maple and the community server work

**REPORTED:** Fanom reports approximately 104 tokens/s for Maple near the beginning of a conversation, around 80 at 14K depth, and about 200 prompt tokens/s on a base PS4. These are author measurements for that model and engine, not this research's measurements. An 8K cold prompt at 200 tokens/s takes roughly 40 seconds before generation; a warm cache hit is a separate case. [Garlic Server design and benchmarks](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/docs/SERVER.md).

**MEASURED:** Maple is a ternary mixture-of-experts model with about 20B total parameters and 1B active. The fork adds a dedicated converter, engine and shaders. It holds the converted GPU weight blob resident while reading input-embedding rows from disk. The raw GGUF subtotal excluding input embeddings is 4153.953 MiB; the converter also casts routers from FP32 to FP16, saving 24 MiB, so the converted GPU subtotal is about 4129.953 MiB before alignment. It preserves ternary expert values while changing router precision. That numerical change is distinct from repacking, and is not an implicit policy for Bonsai. This is a concrete example of useful selective streaming. [Maple converter](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/pc/maple/convert_maple.py#L150), [Maple model](https://huggingface.co/deepgrove/maple-preview).

**MEASURED:** In the server architecture, PS4 port 8080 accepts token IDs on `/v1/raw`. A Python companion on the NixOS server can own tokenization, the model's chat template and tool-call parsing, exposing OpenAI Chat Completions and an Anthropic-compatible facade. Its default client-facing bind is loopback. One engine lock serializes requests; the current design does not establish model sharding or continuous batching. [Server documentation](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/docs/SERVER.md), [Python gateway](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/proxy/proxy.py).

**REPORTED / MEASURED:** Upstream's evolving 1.20 source, the Hugging Face packaged release, Fanom's source-only server, and other forks are distinct deliverables. Fresh work includes native tool calling, model switching and task queues, while some cluster branches explicitly say they have not run on hardware. Read issues and pull requests as part of the implementation record. The detailed community inventory in [GARLIC.md](GARLIC.md) identifies which changes are merged, merely proposed, author-tested or untested.

## NixOS and Linux GPU support remain viable options

**MEASURED / REPORTED:** There is a public NixOS PS4 configuration. Current loader source offers server VRAM allocations below 512 MiB; at 128 MiB the inspected memory map leaves approximately 7.857 GiB ordinary RAM before Linux overhead. The current Strawberry kernel maintainer reports working GPU compute, RADV Vulkan and radeonsi OpenGL, including on Aeolia. This is materially newer than the prelude's blanket dismissal of Linux GPU acceleration. [NixOS configuration](https://github.com/ritiek/dotfiles/tree/c957b2329655b27e27c47270bc0b694148a4d672/machines/nixstation), [current loader](https://github.com/ArabPixel/ps4-linux-loader/blob/de22b91e58ecbb7151cb622047e2786f9a9b9965/README.md), [Strawberry kernel](https://gitlab.com/rmuxnet/linux/-/blob/88f8f4308079/README.md).

**INFERRED:** A low-VRAM Linux payload maximizes CPU RAM. GPU inference needs the actual VRAM/GTT mapping and allocation behavior qualified; VRAM and GTT draw on the same physical memory and must not be counted twice. Porting Garlic to Linux requires replacing Orbis buffer allocation, GPU submission, synchronization and recovery. Its existing shader math is useful, but the native program is not a ready-made Linux backend.

**MEASURED / INFERRED:** Jaguar supports AVX and F16C, without AVX2 or FMA. CPU runtimes and conversions must target that instruction set. Building on the Strix coordinator with native Strix flags can produce an incompatible binary. A standard x86-64 label or a downloadable GGUF file does not establish runtime compatibility. [LLVM Jaguar target](https://llvm.googlesource.com/llvm-project/+/fffc7fb7ad48d64d164565fdf54bec25267c9d22/llvm/lib/Target/X86/X86.td).

**REPORTED / INFERRED:** Dual boot is explicitly acceptable. Retain Orbis on disk and the existing components needed to reach the exploit/kexec handoff. The supplied Linux kernel, NixOS system and runtime do not need Sony signatures through that route. During inference NixOS owns the running environment; the inactive Orbis installation on disk does not preserve its application-memory allocation. The 500 GB drive can hold a substantial model roster, fixtures, data and serialized state. Cold start, power-loss recovery and monitor-free startup need separate qualification. [Boot and operational evidence](PLATFORM.md).

## Building the full memory appliances

These are **INFERRED** engineering steps, with test gates rather than performance promises:

1. Use the friend's Slim for the first NixOS image, driver and inference qualification. Record its exact firmware, CUH label and boot path. Use Garlic's existing native engine as a reference for the hardware-specific execution approach. Repeat southbridge, memory and thermal qualification on the two original permanent nodes.
2. Establish headless Linux/NixOS GPU access and measure the physical, VRAM and GTT budgets. Prove one packed allocation without a second full model copy, then validate PTQ1_0 and Hadamard operations on the actual GPU.
3. Bring unchanged Bonsai 2.5 through the existing Prism Vulkan backend if its feature and memory gates pass. Otherwise adapt the necessary GPU operators or use a minimal DRM backend with Garlic's relevant kernels. Keep the published numerical representation as the invariant.
4. Account for load peaks, scratch, full-attention KV and recurrent snapshots. Qualify 16K first and extend context through memory engineering. Reuse Garlic's successful memory and kernel techniques where appropriate within the NixOS runtime.
5. Qualify Qwen ASR and TTS separately against the existing Strix service, including all encoders, predictors and codecs. Only then choose simultaneous residency, unload/reload scheduling or distinct console roles.
6. Connect the qualified backends to the NixOS gateway. Test streaming, cancellation, queue behavior, network loss, model identity, context overflow and recovery. Support either specialized roles or same-model replicas with session affinity for prompt reuse. Preserve the same client contract for the harness and web UI.

The detailed audio findings and qualification matrix are in [AUDIO.md](AUDIO.md); the gateway responsibilities are in [INTEGRATION.md](INTEGRATION.md).

## Unknowns and proposed defaults

- Exact CUH labels, firmware, existing working exploits and disk health are unknown. Default: inventory them when console work starts and preserve working firmware.
- The real direct/flexible memory ceiling of these consoles is unknown. Default: treat the 4544 MiB arena as a conditional software baseline, then measure a headless build's allocations.
- Bonsai 2.5 27B at published precision is the target. Default: change the execution environment and memory access instead of reducing weight precision or substituting an older model.
- Long-context usefulness depends on cold prefill latency, cache behavior and model correctness as well as RAM. Default: qualify at 16K, then 32K and beyond with an output reserve and representative agent prompts.
- Newer Qwen STT/TTS are desired roles, not qualified PS4 services. Default: keep the current Strix endpoints as references and fallbacks while testing.
- Fully headless app launch does not establish unattended cold boot or recovery. Default: report these as separate capabilities and count physical-intervention cases.
