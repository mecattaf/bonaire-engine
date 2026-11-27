> Historical research snapshot, 27 November 2026. Private operator/harness locators were removed or replaced with portable placeholders. Original technical claims and superseded proposals are retained as research history. Current repository status, package manifests and qualification records take precedence. See [snapshot policy](README.md).

# PS4 full memory and headless execution audit

27 November 2026. Independent source review for two dedicated first-generation PS4 inference appliances connected by Ethernet to the NixOS gateway. The primary target is the published Ternary Bonsai 2.5 27B checkpoint without further weight quantization. The primary cache budget below preserves FP16 attention K/V and FP32 recurrent state. Smaller or older models are not substitutes for this objective.

**MEASURED** below means source or metadata inspection and arithmetic, not a console allocation result. **REPORTED** means an upstream author's statement. **INFERRED** means an engineering conclusion. No console, remote host, model runtime, build or imported repository script was executed. Only source reads and independent small metadata/arithmetic calculations were performed.

## Main findings

1. **MEASURED:** The earlier 4119.449 MiB Qwen core and 4475.980 MiB server allocation sums reproduce independently. They describe the checked-in Qwen 9B engine allocations, not process RSS or the hardware memory ceiling.
2. **MEASURED:** The ordinary server sets its margin to `64 - ui_screen_pool_mb()`. If the 32 MiB UI pool succeeds, the margin is 32 MiB. The final arena is successful probe size minus that margin. A 4544 MiB arena is an illustrative conditional result, not a number derivable from the 4608 MiB cap alone.
3. **INFERRED:** An app with no video/controller/fonts is a useful appliance improvement, but source removal of approximately 48 MiB of display allocations does not establish a 48 MiB larger model arena, much less access to all physical memory. The cap and compensating margin can cancel the gain.
4. **MEASURED / INFERRED:** The published Bonsai 2.5 tensor payload plus FP32 recurrent/conv state and FP16 KV is about 6879.186 MiB at 16K total context. At 32K it is 7903.186 MiB, before nearly all scratch, kernel and process overhead. A near-8-GB environment makes 16K materially plausible. A resident 32K FP16 configuration needs additional exact-memory engineering and measurement; it is not an automatic fit. At 64K FP16 KV, those tensors alone exceed physical capacity.
5. **MEASURED / INFERRED:** Linux kexec actually replaces the Orbis execution environment and publishes a near-full physical memory map. That is stronger evidence for reclaiming OS-owned memory than a proposed native allocator-cap change. Garlic remains dependent on Orbis services; a standalone inference payload would need their replacements, including GPU submission, storage and networking.

## Source snapshots

The principal native source snapshot is [Fanom2813/garlic-llm at 0dbdb782](https://github.com/Fanom2813/garlic-llm/tree/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee). The published Bonsai metadata and GGUF header were independently reviewed from the model lane's saved inputs in `/tmp/ps4-model-research/`. Linux map evidence is [ArabPixel loader de22b91](https://github.com/ArabPixel/ps4-linux-loader/tree/de22b91e58ecbb7151cb622047e2786f9a9b9965). Original kexec design is [fail0verflow e79feb8](https://github.com/fail0verflow/ps4-kexec/tree/e79feb87311f79084ee63a354e5646135efc4ac5).

## What the native allocator actually establishes

**MEASURED:** `reserve_garlic` queries `sceKernelGetDirectMemorySize`, rounds the reported quantity down to a multiple of 32 MiB, caps the search at 4608 MiB on base hardware, then attempts contiguous allocate/map pairs in descending 32 MiB steps. After one succeeds, it releases that mapping and allocates again at the successful size minus `eng_margin_mb`. The final engine arena is therefore:

`arena = largest successful searched block after existing app allocations - configured margin`.

The selected base cap is a source constant. The successful probe and the returned direct-memory size are runtime facts still to measure. The source does not establish a permanent physical limit of 4.5 GiB. [Allocator lines 156-183](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine.c#L156).

**MEASURED:** Main first initializes video and the UI, then sets `eng_margin_mb = 64 - ui_screen_pool_mb()` before `engine_init`. A successful direct screen pool is 32 MiB, making the margin 32 MiB. Without that pool, the ordinary code leaves 64 MiB. Thus saying that the current ordinary server always uses a 64 MiB margin is inaccurate. [Main lines 2291-2326](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/main.c#L2291), [screen pool lines 368-397](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/ui.c#L368).

**INFERRED, illustrative scenarios only:** If the UI run's successful probe is 4576 MiB with margin 32, its arena is 4544 MiB. A screenless run that reaches cap 4608 but restores margin 64 also has a 4544 MiB arena: no arena gain. If both already reach the cap, restoring the larger margin actually reduces the arena by 32 MiB. If removing the display permits another probe step, the result changes discretely, with fragmentation also relevant. None of these examples describes Tom's consoles.

**INFERRED:** Log actual probe results before deciding that native memory recovery is sufficient. Raising or removing the cap permits a larger request; it does not make that request succeed or make Orbis release memory belonging to active services. A larger GPU-readable flexible allocation is another avenue, not evidence that nearly all eight gigabytes are available with Orbis still running.

## Independent verification of the existing Qwen ledger

**MEASURED:** An independent parser read the checked-in PMQ5 model index: 32 layers, width 4096, intermediate 12288, 16 query heads, four KV heads, D=256; recurrent geometry has 16 key heads, 32 value heads and 128 by 128 recurrent matrices. Resident model size is 4,068,630,528 bytes. Replaying the source's allocation sizes with its 256-byte alignment independently reproduces these totals:

| Component | MiB |
| --- | ---: |
| Resident model | 3880.148438 |
| Recurrent and convolution state | 50.250000 |
| Allocated attention blocks | 162.500000 |
| Other core allocations and alignment | 26.550293 |
| Core arena use | 4119.448730 |
| Optional server MTP allocation | 256.000000 |
| Two saved recurrent-state copies, including MTP carry | 100.531250 |
| Server arena use if those allocations succeed | 4475.979980 |

Source: [engine initialization lines 398-569](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine.c#L398), [server extras lines 2333-2355](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/main.c#L2333). The two temporary GPU-self-test arrays restore the allocator mark; they are not permanent extra allocations. [Self-test lines 1124-1177](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine.c#L1124).

**MEASURED:** MTP reserves a block from the engine arena; its own weights, cache and work arrays are placed inside that block. Counting both the 256 MiB reservation and every MTP subarray again would double-count them. Conversely, merely setting draft length to zero does not release that reservation. Capacity recovery requires skipping/loading differently or adding an actual release policy. [MTP layout and load](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine_spec.inc#L134).

**MEASURED:** The two snapshots copy recurrent and convolution state, with one additional 16 KiB carry if MTP is loaded. They do not each clone the whole attention KV array. Full-attention cache remains in place and is usable only while the relevant prefix has not been overwritten. These snapshots are not independent concurrent sessions. [State size/copy lines 1195-1225](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine.c#L1195), [prefix validity](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/api_run.inc#L279).

## Outside the arena and the real headless delta

**MEASURED:** Two 1080p RGBA buffers require 16 MiB after the source's alignment, and the UI screen pool requests another 32 MiB. Those are external direct-memory allocations, rather than part of `eng.next`. Fonts and the tokenizer consume flexible memory. Independent parsing of the tokenizer confirms approximately 5.302 MiB retained input data plus 10.602 MiB derived tables, totaling 15.904 MiB before heap metadata. The CPU embedding-row cache is another 9 MiB plus tags, with small vocabulary/index allocations alongside it. [Framebuffers](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/main.c#L103), [tokenizer retained pointers and tables](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/tokenizer.c#L18), [embedding cache](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine.c#L606).

**MEASURED / INFERRED:** A raw-token server still needs a vocabulary bound and stop-token identities. Current raw request validation reads `tok.n_vocab`, and the API callbacks still invoke drawing/controller code. Therefore deleting the tokenizer/UI startup alone leaves dependencies to repair; use model metadata for token bounds and replace UI callbacks with network/logging status. [Raw validation](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/api_run.inc#L314).

**MEASURED:** Flexible memory is already GPU-readable in a Parakeet fallback, and a diagnostic maps 64 MiB using GPU permissions and checks reads, writes and bandwidth. That proves an implemented path, rather than a measured available capacity on either console. Free flexible memory must remain sufficient for network buffers, model metadata, runtime libraries, heap and thread stacks. The HTTP code can hold a receiving buffer and a copied request body together; it also allocates JSON nodes and response strings. [Flexible-memory probe](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine.c#L1755), [HTTP allocation](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/api.c#L110).

**INFERRED:** Minimal native headless work consists of a noninteractive model selection path, no mandatory video/fonts/controller/IME initialization, log-only progress and errors, an API request loop without drawing, and network cancellation and health. Retain GPU correctness checks. Make the memory margin an explicit appliance policy and measure it; do not silently convert reserved service space into model space. These are app changes, not an established method to release Orbis's entire memory footprint.

## Headless recovery ledger without double counting

The quantities below are **MEASURED source allocations**. Their effect on a future model budget is **INFERRED** until actual pools are measured.

| Change relative to inspected Fanom server | Allocation removed or avoided | Where the benefit appears | Limitation |
| --- | ---: | --- | --- |
| Remove video framebuffers | 16 MiB | External direct-memory use | Final arena gain depends on successful probe and cap |
| Remove cached UI screen pool | 32 MiB | External direct-memory use | Restoring the ordinary 64 MiB margin can cancel the entire 32 MiB saving |
| Remove fonts | About 26 MiB | Flexible memory | Does not automatically enlarge the direct arena |
| Host-only tokenizer and template | About 15.904 MiB plus heap metadata | Flexible memory | Raw API validation and callbacks must stop requiring the tokenizer |
| Skip loading the optional Qwen MTP block | Up to 256 MiB | Space within the engine arena | Setting draft length to zero after loading does not release it; affects speculative throughput |
| Omit one Qwen recurrent snapshot | About 50.266 MiB when MTP carry exists | Space within the engine arena | Reduces rollback/prefix reuse; attention KV is not cloned |
| Omit one Bonsai recurrent/conv snapshot in the future port | About 149.625 MiB before any MTP carry | Space within the future arena | Model-dependent; cannot reuse the Qwen snapshot figure |
| Replace unnecessarily large upper Qwen cache region | Up to about 30.5 MiB at the inspected 16K shape | Space within the existing arena | Requires a text-only allocation policy and correct new offsets; not a general Bonsai saving |

**INFERRED:** Do not add all rows to a promised recovery figure. The first two affect the search pool, several affect a different memory pool, and the MTP/snapshot rows describe optional policies. A Bonsai-only full-memory backend starts with its own manifest and does not inherit every stock Qwen allocation.

## Published Bonsai 2.5 with FP16 KV in a near 8 GB environment

**MEASURED:** The saved PTQ1_0 header's tensor payload is 5,982,713,856 bytes = 5705.560547 MiB. It includes both compressed input embedding and untied output head. The whole file is 5,993,834,848 bytes; its metadata need not be permanently loaded as a second weight copy. The 64-layer text graph has 16 full-attention layers, four KV heads and D=256. Recurrent geometry is 48 layers × 48 value heads ×128×128 FP32 elements =144 MiB. Conventional three-position convolution history adds 5.625 MiB. [Published checkpoint](https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-GGUF).

**MEASURED calculation:** FP16 K and V require 64 KiB per token for this graph. The following table preserves the published weights and full FP16 KV:

| Total context | Tensor weights | Recurrent plus conv | FP16 KV | Tensor/state subtotal | Example RoPE and partial-attention work | Subtotal with those two work arrays |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 16384 | 5705.561 MiB | 149.625 MiB | 1024 MiB | 6879.186 MiB | 10.047 MiB | 6889.232 MiB |
| 32768 | 5705.561 MiB | 149.625 MiB | 2048 MiB | 7903.186 MiB | 20.094 MiB | 7923.279 MiB |
| 65536 | 5705.561 MiB | 149.625 MiB | 4096 MiB | 9951.186 MiB | 40.188 MiB | 9991.373 MiB |

The example work arrays extrapolate Garlic's source formulas: `tokens × rope_dim64 ×4` and `24 query heads × (tokens/64 blocks) ×(256+2) ×4`. They are not a complete port scratch budget. Commands, arguments, compiled kernels, activation work, Hadamard work, logits, prefill batch matrices, alignment, API/process data, kernel/driver allocations and any snapshots remain to add.

**MEASURED / INFERRED:** The inspected loader's ordinary-memory map after a 128 MiB carveout is approximately 8046.039 MiB before Linux overhead. Using that as a conditional comparison leaves 1156.807 MiB after the 16K subtotal above, but only 122.760 MiB after the 32K subtotal. The 128 MiB reserved GPU region is not another independently free 128 MiB to add to a model budget; actual VRAM/GTT placement must account for the shared physical pool once. [Loader map lines 91-113](https://github.com/ArabPixel/ps4-linux-loader/blob/de22b91e58ecbb7151cb622047e2786f9a9b9965/linux/ps4-kexec-common/linux_boot.c#L91).

**INFERRED:** 16K FP16 is the credible initial capacity target for a full-memory backend. 32K FP16 is close enough to deserve exact engineering, rather than rejection by the native app cap. In particular, the already demonstrated input-embedding row-streaming design could keep about 265.234 MiB off the resident GPU weight allocation without changing weight precision or the model. It introduces disk/page-cache accounting and row-transfer latency that must be measured. A compact headless OS, no duplicate host weights and deliberate checkpoint policy are also necessary. Source alone cannot establish the final fit.

**MEASURED / INFERRED:** Two Bonsai recurrent/conv snapshots add approximately 299.25 MiB, excluding any MTP carry. Blindly inheriting Fanom's two-snapshot policy can consume much of the 16K headroom or defeat the 32K budget. Keep one live state and add checkpoints only where their latency benefit justifies the measured memory. Host memory in the same PS4 is not free offload; the separate NixOS server can hold serialized snapshots, with transfer/restore costs.

**INFERRED:** At 64K, resident FP16 KV plus these weights exceeds physical capacity even before other overhead. Exact execution could tile and stream KV blocks from storage or another memory owner using an online-softmax reduction, preserving attention semantics up to floating-point rounding. It would pay transfer bandwidth on every applicable attention layer; it is an algorithm/backend project with unqualified latency, not a flag or an inferred fast 64K service. Memory-efficient tiled prefill should avoid allocating full quadratic attention-score matrices at every context size.

Optional KV codecs must be presented separately. **MEASURED calculation:** conventional Q8_0 gives 544/1088/2176 MiB at 16K/32K/64K; Q4_0 gives 288/576/1152 MiB. Those preserve the published weight artifact but change cache numerical precision. They are not the baseline requested here, nor are they interchangeable with Garlic's TurboQuant implementation.

## Native permission changes versus replacing Orbis

**MEASURED:** Garlic depends on Orbis kernel memory mapping, GNM submission, threading, timing and network calls. Its custom shaders and PM4 packets do not make the complete application independent of the running OS. Upstream's roughly 4.5 GB application statement is a report about that environment, while a header constant or a successful small flexible mapping cannot establish how much of physical RAM an arbitrary native process may own. [Maintainer application-budget statement](https://github.com/leonardo-alegria/garlic-llm/issues/4), [native submission](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine.c#L1050).

**INFERRED:** Privileged memory-budget changes are not equivalent to releasing physical pages still occupied by active kernel/services or updating the GPU's page tables correctly. This audit found no inspected, demonstrated native patch that gives Garlic nearly all 8 GiB while keeping its GNM/network dependencies operational. It would be speculative to prescribe one or to infer that killing dashboard services safely achieves it.

**MEASURED:** The established kexec design transitions from Orbis into a supplied kernel and rebuilds the physical map. The loader also reprograms GPU framebuffer memory registers for the chosen carveout. This is a concrete architecture that can repurpose former OS-owned RAM. [Original kexec design](https://github.com/fail0verflow/ps4-kexec/blob/e79feb87311f79084ee63a354e5646135efc4ac5/README.md), [VRAM reconfiguration](https://github.com/ArabPixel/ps4-linux-loader/blob/de22b91e58ecbb7151cb622047e2786f9a9b9965/linux/ps4-kexec-common/linux_boot.c#L123).

**INFERRED:** The practical full-memory branch is Linux with a measured GPU-readable GTT/VRAM allocation and a backend that reuses suitable Garlic shaders while replacing Orbis allocation, submission, synchronization and recovery. A bespoke standalone payload is conceptually possible but also needs storage, Ethernet, memory management and GPU initialization. Linux already supplies those subsystems; a standalone payload cannot continue calling discarded Orbis services.

## Corrections to the earlier lower ambition budget

These are audit notes about the earlier reports, not substitutions for Bonsai 2.5:

- The original binary 27B subtotal 3616.771 MiB +144 MiB recurrent +288 MiB Q4_0 at 16K =4048.771 MiB is arithmetically correct but omits 5.625 MiB conv, scratch, snapshots and process memory. Its conventional Q4_0 geometry is correct; it is not an implemented Garlic cache path.
- At 32K, that old binary subtotal 4336.771 MiB becomes about 4641.646 MiB after convolution and two recurrent snapshots, already over a 4544 MiB arena before scratch. Thus a tight 32K claim must specify that snapshots are absent or differently placed.
- None of the earlier native 4.5 GiB failures proves Bonsai 2.5 cannot use a full-memory execution environment. The correct conclusion is that the inspected application environment is too small for its published weights plus ordinary runtime state.

## Unknowns and proposed defaults

- Actual direct pool size, successful contiguous probe, free flexible memory and native service reservations vary with console/firmware and remain unmeasured. Default: log all four separately before interpreting headless savings.
- Native full-memory budget modification is not established. Default: keep it as a research branch, while treating Linux/kexec as the source-backed route that replaces Orbis and reclaims physical RAM.
- The current published Bonsai 2.5weights remain the target. Default: 16K FP16 KV/FP32 state for first capacity qualification, with 32K exact-memory engineering measured separately; no implicit weight or cache requantization.
- Linux GPU allocation policy, current GTT bandwidth and nonduplicating load behavior need qualification by the Linux backend lane. Default: one physical allocation per weight byte, bounded staging, and measured driver/kernel/process high-water marks.
- GPU scratch and hybrid prefix checkpoints depend on the new port. Default: produce a complete allocation manifest before selecting the final context limit.
