> Historical research snapshot, 27 November 2026. Private operator/harness locators were removed or replaced with portable placeholders. Original technical claims and superseded proposals are retained as research history. Current repository status, package manifests and qualification records take precedence. See [snapshot policy](README.md).

---
target_pages: 6
---

# From Garlic to a headless NixOS inference appliance

## 1. The mechanism: GPU machine code, data and a small host

27 November 2026. This read-up explains the proposed PS4 runtime and its source-backed starting point. **Established** below means inspected implementation or artifact arithmetic. **Proposed** means work to build. **Reported performance** means another developer's measurement. No PS4 kernel, emulator or model has been run during this research.

The objective is specialized Bonsai inference on a fully headless NixOS PS4, using the same hardware-focused approach that made Garlic's Qwen3.5-9B implementation useful. We can reuse selected compute code and techniques without keeping Garlic's application. A second objective is a common runtime and model-extension system, so each subsequent model adds reusable operators, recipes and tests.

**Established:** Bonaire is the compiler and instruction-set target used by Garlic. It is not a runtime to install. The runtime is the software that loads data and GPU programs, launches them, manages state and returns results. The PS4 GPU remains the same physical compute device whether its host runs Orbis or Linux.

Garlic writes kernels in OpenCL C, a language for parallel GPU functions. Its build invokes Clang for `amdgcn-amd-amdhsa`, with `-mcpu=bonaire`. Clang emits an ELF object containing GPU instructions in `.text` and a 64-byte descriptor for each kernel. The descriptor describes argument size, registers and local shared memory. Garlic extracts the code and metadata, rather than installing an OpenCL runtime on the console. [Compiler and loader, Garlic/Fanom 0dbdb782](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/pc/gpu.py).

At execution time, the host copies code into GPU-accessible memory, prepares arguments and emits PM4 command packets. Those packets tell the command processor which program to run, where its arguments live and how many workgroups to launch. The GPU executes the compiled instructions; a completion signal tells the host when their results are available.

That explains the statement “neither Vulkan nor an OpenCL runtime is needed.” OpenCL C is the offline source language. PM4 is the command format. Bonaire machine code does the arithmetic. The native application uses Orbis services to submit the work; a Linux implementation would use amdgpu/libdrm services instead.

The checked-in Qwen9B bundle is a particularly useful control: 130 spill-free kernels and about 402 KiB of instruction bytes. Every inspected entry has the same six-user-register argument convention and 256-byte entry alignment. This is a bounded, inspectable execution contract, not an unexplained inference binary.

## 2. What makes Garlic optimized

**Established:** The optimization is a combination of representation, work assignment, fusion and scheduling. Direct submission gives control over those choices. Bypassing an API alone does not make a matrix operation fast.

First, Garlic's Qwen implementation keeps its mixed Q3/Q4 weights packed. A kernel reads the compact codes and scales and performs the operation without retaining a full floating-point copy of each matrix. Its layout is arranged for neighboring GPU lanes to fetch useful contiguous data. The native engine uses explicit tensor offsets and scratch lifetimes, rather than allocating an unrestricted intermediate tensor for every graph operation.

Second, the kernels are organized around GCN's wave64 execution: 64 lanes cooperate on a piece of work. Different matrix shapes use different row tiles, wave counts and split reductions. Local shared memory and registers retain reusable inputs. The important tuning choices are contiguous memory access, register pressure, occupancy, reduction order and actual matrix dimensions. A generic kernel that supports every shape may leave substantial performance unused.

Third, the engine specializes model operations. Convolution, gating and recurrent-state updates can be fused or scheduled with their data already available. Prompt kernels reuse state across several input rows. The host batches dependent GPU work into command lists, reducing repeated CPU setup and synchronization on the relatively modest Jaguar processor. [Kernel source and execution host](https://github.com/Fanom2813/garlic-llm/tree/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee).

Some Qwen fast paths also use packed integer products and temporarily quantized activations. That is part of that implementation's numerical recipe. For Bonsai, we retain its prescribed numerical contract and transfer the useful tiling, reuse and scheduling techniques into the appropriate PTQ/F32 kernels.

**Reported performance:** Garlic's maintainer gives approximately 21 generated tokens per second without multi-token prediction, versus 31–39 with it and up to 43 on code. MTP proposes several tokens and verifies them; its gain is separate from making one ordinary forward pass faster. Those numbers therefore cannot all be attributed to raw kernel speed. There is no verified matched 9B PS4 CPU comparison in this audit. [Maintainer explanation](https://github.com/leonardo-alegria/garlic-llm/issues/4#issuecomment-6914295266).

The implementation also records concrete compiler workarounds. It disables FLAT global-memory lowering and 128-bit LDS operations because of observed PS4 failures. Its loader rejects unsupported argument features and scratch spills. Preserve these known working conditions for the first Linux control. They are testable implementation choices, not permanent context limits or proof that Orbis is required.

## 3. What Orbis supplies, and what Linux must replace

Orbis is the PS4 operating system. It is not merely a frontend. In native Garlic it supplies memory allocation, GPU initialization and submission services. Garlic supplies its model computation, kernels and much of the command sequencing.

**Proposed:** Retain the useful computation and replace its host dependencies with a small Linux execution core. There is no requirement to retain the UI, application shell, native network server or every part of the original model engine.

| Native dependency | Linux responsibility |
| --- | --- |
| Orbis direct-memory allocation | Allocate and map amdgpu buffer objects; track domains, cache policy and lifetime |
| CPU pointers treated as GPU addresses | Track CPU mappings and GPU virtual addresses separately; translate every buffer reference correctly |
| Sony default-state initialization | Use Linux's driver setup plus an audited compute-only dispatch state |
| GNM command submission and polling | Submit indirect command buffers through libdrm; wait/query fences and propagate errors |
| Native cache and completion assumptions | Establish CPU/GPU visibility and dependencies within and between submissions |

The address distinction is consequential. A buffer has a CPU mapping used to load data and a GPU virtual address used by the shader. They need not be numerically equal. Kernel code, arguments, nested data pointers, command buffers and completion storage must all use the correct address. Copying the native pointer assumptions unchanged could produce faults or plausible-looking wrong results.

The Linux host must also retain code, arguments and data until their completion fence. A fence at the end does not replace every dependency between kernels inside a command list. Reusing a scratch buffer before its last reader finishes is incorrect even if the process does not crash.

**Established:** The inspected PS4 Linux kernel already includes compute-firmware loading, compute queues, GPU virtual memory, scheduling and fences. These are substantial existing counterparts to the platform services Garlic uses. The source does not establish a need to write a new GPU driver. It also does not prove that every raw Garlic command sequence can be replayed unchanged. [Linux GFX7 implementation, 88f8f430](https://gitlab.com/rmuxnet/linux/-/blob/88f8f4308079fa3b542988816b18f2510ad8ce37/drivers/gpu/drm/amd/amdgpu/gfx_v7_0.c).

An ordinary direct libdrm compute path needs neither a display server nor HIP/HSA on the PS4. It still uses the amdgpu kernel driver. Vulkan also uses that driver; the distinction is how much compilation, resource binding and submission work our userspace runtime owns. Reusing the exact native instructions makes direct submission a useful first proof.

## 4. Headless NixOS, memory and useful bandwidth

**Established:** The inspected native Garlic application has an approximately 4.5 GiB arena. That is an implementation boundary within its Orbis environment, not the physical capacity of the console. Transitioning to Linux replaces the active Orbis runtime. Keeping Orbis installed on disk for boot or recovery does not reserve its application RAM during Linux inference.

Headless NixOS avoids a graphical desktop and permits a small static display/VRAM carveout. The inspected loader map leaves approximately 8,046 MiB of ordinary memory with a 128 MiB carveout, before Linux and runtime allocations. CPU memory, GPU GTT and reserved VRAM all occupy the same physical GDDR5 pool. They cannot be added as independent capacities.

Three different measurements matter. **Capacity** asks whether the required buffers can be allocated. **Bandwidth and coherence** ask whether GPU reads/writes are fast and correct. **Clocks** ask what the hardware actually achieves under load. A successful seven-gigabyte allocation settles only capacity.

The default TTM backing-page limit is roughly half ordinary RAM. It has a configuration control and must be set before the GPU memory manager initializes. GPU-visible heap presentation can impose another application-facing budget. Those are software policies to configure and verify; changing them creates no new physical RAM.

The more important performance question is the route used by reclaimed RAM. Cached and write-combined GTT mappings have different visibility/cache conditions, and their flags do not establish native Garlic-like bandwidth. Test the same packed projection and weight-sized streaming reads across actual mappings. Direct DRM over an identical slow mapping would retain the same bottleneck.

Clock reports also require care. In the inspected kernel, `liverpool_clk_force_max` returns immediately on non-Baikal boards. That is source evidence about the control path, not proof that an original PS4 runs slowly. The Slim and both originals need their own achieved-work, clock and thermal evidence. [Pinned clock implementation](https://gitlab.com/rmuxnet/linux/-/blob/88f8f4308079fa3b542988816b18f2510ad8ce37/drivers/gpu/drm/amd/amdgpu/liverpool_clk.c#L296).

For Bonsai, packed weights plus 16K FP16 KV and FP32 recurrent state total about 6.72 GiB, before system and workspace costs. Full-matrix expansion, extra retained weight copies and unlimited snapshots are not required model costs. A direct packed output-head kernel, implicit Hadamard transform and bounded staging avoid specific reference-runtime allocations. The implementation must establish the final peak, rather than deduct an arbitrary amount for “the OS.”

## 5. Bonsai: repeatable model integration

The published Bonsai 2.5 27B artifact uses a known hybrid attention/recurrent graph. Compared with Garlic's 9B control, it has 64 layers, 16 full-attention layers, wider projections, six query heads per KV head and 48 recurrent value heads. These differences define integration work with available references.

**Proposed:** Add a direct PTQ decoder. Published PTQ stores 128 ternary weights and their scale in 28 bytes. It is distinct from Garlic's Q3/Q4 and Maple's ternary codec. Preserve the decoded values, scales and row ordering. Build decode and bounded prompt kernels around that representation instead of expanding whole matrices. [Published artifact](https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-GGUF/tree/28a7093cc25bc151cc2b284c5570f12ce343fdcf).

Add the signed, normalized block-1024 Hadamard operations that are part of this model's graph. Compatible projections can share one transformed input. Embedding lookup needs the inverse transform after fetching the selected row. These are specified algorithms in both MLX and Prism references, not speculative model changes. [MLX runtime](https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-mlx-2bit/blob/aa432fd0e17612f6684e728d4d3c42b6656bcabb/runtime/runtime.py), [Prism graph, 43f31f40](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/src/models/qwen35.cpp).

Keep original and transformed input views where required. Bonsai's QKV/Z projections use PTQ and the prescribed basis transform; alpha/beta gates are separate F32 projections consuming the original normalized input. The donor's combined quantized projection cannot simply replace those operations.

Reuse the recurrence's fused update organization, while matching the canonical normalization and grouped head layout. Its head counts are already parameters. Adapt the F32 gate kernel for 48-row outputs, and adapt attention's actual work assignment: increasing an array limit from four to six does not create two additional waves to calculate softmax metadata.

Preserve full vocabulary, FP16 K/V, FP32 recurrent/convolution state and at least 16,384 total text tokens. Add independent operator, layer, long-state and continuation fixtures. Each completed decoder, transform, attention schedule or state adapter becomes reusable library coverage for later model plugins.

**Inferred estimate:** At 16K, an ordinary Bonsai step has about 7.09 GB of useful weight/state/KV traffic. An effective 80 GB/s gives roughly 11.3 tokens/s before other costs. This supports a working 9–13 tokens/s estimate for a successfully specialized path; it is not a measured result or a speed guaranteed by removing Orbis.

## 6. A unified runtime and the parallel build

The proposed repository owns a Linux execution core, user-compilable kernel packages, model plugins, numerical fixtures, Nix packaging and measured capability cards. Where a missing Linux behavior is demonstrated, its kernel/driver integration belongs in that platform work. The installation configuration owns the actual console's boot route, disk layout and network identity.

FastFlowLM provides a useful separation: device runtime, compiled kernels, model-family engine, complete model-file manifest and API. Its Flash releases demonstrate faster kernels over the same weights. Transfer that packaging and compatibility discipline; do not transplant XDNA binaries or introduce another Bonsai quantization. [FastFlowLM development kit](https://github.com/ROCm/FastFlowLM/blob/c0d6198c38d107b42ab5f2896979ea0e8497dac6/flm-dev-kit/README.md).

Gufo's extension lineage supplies provider registration, capability probes, factories, execution callbacks and model-owned state. Reuse that complete concept. Its Strix-specific device/cache materialization and some HIP-dependent selection/error paths need Linux/DRM counterparts. A plugin contract is reusable even when its current GPU backend is not. Start with matching-build registration and explicit versions; live plugin unloading while GPU work exists is unnecessary. [Gufo extension registry, 9faf2a84](https://github.com/gufo-org/gufo/blob/9faf2a84717aeb80930f9305f675f3c0c8dd3f40/include/gufo/ext/registry.hpp).

Strixflerp adds provenance and recipe discipline: record a kernel's origin and numerical contract, compose compatible components, and distinguish code harvested from code tested and benchmarked. Model executors can remain specialized behind one interface. A unified runtime does not require forcing speech, dense text, MoE and multimodal graphs into one universal executor. [Pinned architecture](https://github.com/TheBeaninator/strixflerp/blob/229b1538b8354ef61af62d571bb32fa5a024f09e/SPEC.md).

Keep the complete roster: Bonsai, Maple, Gemma E4B/12B, Qwen ASR/TTS, Parakeet, Chatterbox and LFM audio. Packages declare tokenizer, encoder/codec sidecars, precision, state geometry, context and tested capabilities. They need not all be resident together. Existing llama-swap lifecycle machinery can supervise model processes; persistent prefix capture/restore must be implemented and qualified inside this runtime, including both attention and recurrent state.

The afternoon has two full parallel eight-hour workflows. **A** uses unchanged Garlic/Qwen9B computation on the Slim to establish Linux execution, memory, speed and Ethernet. **B** uses the Garlic-compatible Strix lab to develop Bonsai kernels and graph independently. Both share a buffer/argument/resource/state contract from the start. Strix compiles Bonaire code and generates references; only the PS4 establishes target speed and physical behavior. Their integration is the meeting point, not a reason to serialize the work.

## Unknowns and proposed defaults

- No identified computation-level requirement for active Orbis remains. Equivalent performance needs actual mapping, clock, cache and dispatch measurements.
- Preserve known compiler/ABI conditions for the first control; investigate changes with isolated tests rather than assuming permanent hardware limits.
- Preserve Bonsai's published model and declared state precision. Treat format/graph changes as repeatable plugin work with independent fixtures.
- Keep one packed weight copy and bounded allocations. Measure loading, prefill and decode peaks separately.
- The existing exploit/boot handoff remains an initial dependency. Headless inference and unattended cold-boot recovery are separate results.
- This document scopes the implementation. It reports source inspection and arithmetic, not completed hardware tests or a deployed runtime.
