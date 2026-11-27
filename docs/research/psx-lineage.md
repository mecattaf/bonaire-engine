> Historical research snapshot, 27 November 2026. Private operator/harness locators were removed or replaced with portable placeholders. Original technical claims and superseded proposals are retained as research history. Current repository status, package manifests and qualification records take precedence. See [snapshot policy](README.md).

# psX lineage: recent PS4 Linux users, NixOS precedents and the inference backend

27 November 2026. Research handoff for the main PS4 agent. Sources below are public owner reports, implementation files and dated hardware records. No console, model, compiler or GPU experiment was run for this document.

## Objective and starting point

Build a **PS4-specific, optimized Bonsai inference appliance on lean, headless NixOS**, reclaiming the memory reserved by the active Orbis environment. The consoles in scope are original PS4s and the Slim prototype.

**Garlic's working Qwen3.5-9B implementation with mixed Q3/Q4 weights is the central implementation reference.** Carry its packed execution, wave64 organization, memory discipline, fusion and scheduling into the appropriate Bonsai implementation. This is hardware-focused optimization in the Gufo/FastFlowLM sense; it is not a requirement to port the actual Gufo ROCm engine.

The recent Omarchy and NixOS installations supply an existing Linux platform lineage. They make the host work concrete. The inference implementation still takes its numerical contract from Bonsai and its PS4 execution reference from Garlic.

**Assessment:** Vulkan compute is a credible production execution route for optimized Bonsai, as is direct amdgpu submission. OpenGL is useful evidence of a working desktop/GPU stack, but there is no demonstrated inference advantage that makes it the preferred new backend. **Bonaire is a compiler target, not an API competing with Vulkan or OpenGL.** Choose the fastest qualified kernels and execution path on the PS4 rather than treating API proximity as a speed measurement.

## 1. Recent people actually using Omarchy on PS4

The activity spans August–November 2026 and includes independent users, not only the port's developer.

| Date | Person / hardware | What the source establishes | Source |
| --- | --- | --- | --- |
| 23 August | **meerzulee**, Slim / Baikal B1 | Published a cold-boot-to-desktop demonstration and the v0.31 Baikal beta launcher. The release names Omarchy 4.0.0 and Linux 6.18.44, with the desktop root on external USB. | [Upstream Omarchy Show and Tell](https://github.com/omacom/omarchy/discussions/7968), [beta release](https://github.com/meerzulee/omarchy-ps4/releases/tag/v0.31-baikal-beta) |
| 22 October | **meerzulee**, Slim / Baikal B1 | Posted Omarchy PS4 Quattro 4.0.0-8 on Linux 7.2.11. The owner reports Ethernet, hardware video decoding, HDMI audio and USB-root/internal-storage use; a separate detailed hardware record accompanies this work. | [Firsthand experiment record](https://github.com/meerzulee/omarchy-psx/blob/master/platforms/ps4/experiments/BAIKAL-LINUX7-HYBRID-20261022.md), [original post](https://x.com/meerzulee/status/2113252938525347845), [dated archive](https://www.omarchyarchive.com/posts/meerzulee-ps4-slim-baikal-linux-7-2-11/) |
| 29 October | **alimohameedstudent-beep**, Slim CUH-2106A / Baikal | Explicitly reports that Omarchy boots successfully and handles the display correctly. Their help request concerns a separate Android TV installation; the issue title must not be mistaken for a failed Omarchy installation. | [Firsthand GitHub issue #4](https://github.com/meerzulee/omarchy-ps4/issues/4) |
| 2 November | **@GameBayoumy**, original CUH-1000A | Reports repurposing a previously unused PS4 as a development machine. The archived photo/video shows Omarchy 4.0.6-1, Hyprland 0.57.0 Wayland and Linux 7.1.7-Strawberry-General-FullLTO+. This is directly relevant to the original-console target. | [Original post](https://x.com/GameBayoumy/status/2117272206569054486), [dated archive with mirrored media](https://www.omarchyarchive.com/posts/gamebayoumy-ps4-running-omarchy-dev-machine/) |

Direct X access returned HTTP 403 during this research. The social-post dates and displayed versions were recovered from the linked archive; the GitHub issue is a directly readable independent owner report. Do not turn forks or reposts into additional installation counts.

There is also shared kernel-community evidence outside Omarchy itself. **suds-mcduff** reports a Slim CUH-2002A/Baikal running a psxitarch/Arch root, including a 14-hour Ethernet run, with subsequent storage/shutdown contributions. This is useful platform work for a headless node, although it is not another Omarchy installation. [Hardware report](https://github.com/meerzulee/linux-psx/issues/2), [internal-root report](https://github.com/meerzulee/linux-psx/issues/5), [shutdown contribution](https://github.com/meerzulee/linux-psx/pull/4).

### The repositories and what to take from them

- **[meerzulee/omarchy-ps4](https://github.com/meerzulee/omarchy-ps4):** historical launcher, root-image integration, early boot/desktop experiments and public beta.
- **[meerzulee/omarchy-psx](https://github.com/meerzulee/omarchy-psx):** successor distribution/integration work and imported PS4 experiment history.
- **[meerzulee/linux-psx](https://github.com/meerzulee/linux-psx):** kernel, firmware, Mesa and hardware-test work supporting that lineage.
- **[rmuxnet/Strawberry kernel](https://gitlab.com/rmuxnet/linux):** another important PS4 kernel line; it underlies several recent installations, including the NixOS precedent below. These source trees and artifact sets must be pinned individually rather than treated as one interchangeable kernel.

Older accepted desktops and newer image/launcher candidates are distinct releases. A current installation guide describing pending first-boot qualification does not erase the dated working installations above. Conversely, the October desktop does not qualify every subsequent image. Reuse the actual successful source/build combination relevant to the console.

For this appliance, take the boot, kernel, firmware and GPU integration. The Omarchy desktop and its applications need not be part of the deployed headless system.

## 2. A recent NixOS installation already matches much of the host design

**Ritiek Malhotra's 14 November account reports NixOS running on a Baikal PS4 Slim, firmware 9.00, with Strawberry 7.0.8 and an external drive.** He describes remote operation over Ethernet and a Tailscale node running on the PS4 once NixOS starts. His Raspberry Pi provides the pre-Linux access path; the running NixOS node can then be reached directly. This is a firsthand installation, with implementation published. [Owner's account](https://ritiek.github.io/2026/11/14/navigating-linux-on-jailbroken-ps4-remotely/).

The working configuration is **[ritiek/dotfiles, machines/nixstation](https://github.com/ritiek/dotfiles/tree/c957b2329655b27e27c47270bc0b694148a4d672/machines/nixstation)**, inspected at `c957b2329655b27e27c47270bc0b694148a4d672`. The relevant host/image work was added on 2 November; that checkout was still current on 26 November. The separate `ritiek/nixos-ps4` repository was empty when checked, so use the dotfiles implementation.

| Piece | Existing implementation | Relevance to this appliance |
| --- | --- | --- |
| PS4-to-NixOS handoff | The external PS4 kernel/initramfs mounts a labelled root and enters `/sbin/init`. NixOS's init script forwards into the selected system generation. | Reuse this bridge rather than assuming a PC UEFI/GRUB boot flow. |
| NixOS host | NixOS kernel/initrd/GRUB generation is disabled because the PS4 boot set is supplied separately. SSH and Tailscale are declared in Nix. | A working precedent for declarative services over a PS4-specific kernel. |
| Reproducible image | FAT partition for `bzImage`, initramfs, boot arguments and loader payloads; Btrfs root with the initial executable `/sbin/init` and filesystem-growth handling. | Source for building a prepared external NixOS system. |
| Graphics packaging | A PS4 Mesa patch adds Liverpool recognition and returns `bonaire` as its LLVM processor name. | Concrete Nix packaging of the relevant userspace GPU support. |

Implementation: [host configuration](https://github.com/ritiek/dotfiles/blob/c957b2329655b27e27c47270bc0b694148a4d672/machines/nixstation/default.nix), [image builder](https://github.com/ritiek/dotfiles/blob/c957b2329655b27e27c47270bc0b694148a4d672/machines/nixstation/sd-image.nix), [Mesa patch](https://github.com/ritiek/dotfiles/blob/c957b2329655b27e27c47270bc0b694148a4d672/machines/nixstation/mesa-ps4.patch).

Reuse this architecture selectively. Its desktop packages, personal imports and firewall policy are not the appliance specification. In particular, its older kernel lacks netfilter and the configuration disables the ordinary firewall; our Tailscale-gated service exposure needs its own appropriate kernel/network policy. Its boot arguments live in the external boot set, so merely setting `boot.kernelParams` would not change that boot's command line.

There is also recent kernel packaging work: **[jim3692/ps4.nix](https://github.com/jim3692/ps4.nix)**, created 12 November, inspected at `27370f39dc3977187e122c3bda73a529541cd547`. It packages Strawberry sources/patches/firmware through Nix and exports NixOS module scaffolding, including a Server profile. It is a kernel-build donor, not a second demonstrated NixOS installation. [Module](https://github.com/jim3692/ps4.nix/blob/27370f39dc3977187e122c3bda73a529541cd547/nix/modules.nix), [flake](https://github.com/jim3692/ps4.nix/blob/27370f39dc3977187e122c3bda73a529541cd547/flake.nix).

The older **[Nomkid/ps4-linux-nixos](https://github.com/Nomkid/ps4-linux-nixos)** is a kernel fork with Nix-build changes dating to November 2024; it should not be counted as another recent demonstrated NixOS root-system deployment.

## 3. OpenGL, Vulkan, Bonaire and direct submission are different layers

| Term | Its role here |
| --- | --- |
| **Liverpool** | The physical GPU in the original PS4 and Slim. |
| **Bonaire / gfx704** | The LLVM compatibility target selected by Garlic's offline compiler. It is not an inference runtime or operating system. |
| **GCN instructions** | The machine code ultimately executed by the GPU. |
| **amdgpu** | The Linux kernel driver providing device, buffer, GPU-address-space and submission services. |
| **RADV / Vulkan** | A userspace API/driver path that compiles compute shaders and submits GPU work through amdgpu. |
| **radeonsi / OpenGL** | The OpenGL driver/API path; the inspected psX candidate builds it with ACO. |
| **Direct libdrm/amdgpu host** | Our userspace owns more of the code-loading, register state, PM4 recording, allocation and synchronization work. |

LLVM identifies `bonaire` as `gfx704`. Garlic invokes Clang with that target, extracts the generated code/metadata, and constructs its own dispatches. No OpenCL runtime is required simply because its source kernels are written in OpenCL C. [LLVM target/ABI documentation](https://llvm.org/docs/AMDGPUUsage.html), [Garlic compiler and loader](https://github.com/leonardo-alegria/garlic-llm/blob/e8263d9cea086297d826092b668d5c86a89a793a/pc/gpu.py).

For Vulkan, the normal compilation path is **SPIR-V → NIR → ACO → native GPU instructions**. RADV also generates command streams and uses amdgpu to submit them. On the graphics/compute queues, those streams use PM4. Thus a Vulkan compute dispatch is native GPU execution; it does not emulate the PS4 or execute shader instructions on the Jaguar CPU. [Mesa RADV architecture](https://docs.mesa3d.org/drivers/radv.html).

The PS4 Mesa patch explicitly gives Liverpool its proper identity and a compatible compiler target. Choosing Vulkan therefore changes the compiler/host boundary; it does not replace the physical GPU with a different accelerator.

**The inspected psX build actually uses ACO, not LLVM.** At linux-psx `886e35141787c26c2eb5df0558109d3ac35d38ad`, `build-candidate.py` enables `radeonsi` and the AMD Vulkan driver while setting `-Dllvm=disabled`, `-Damd-use-llvm=false` and `-Ddraw-use-llvm=false`. The family patch's `bonaire` LLVM-name mapping remains useful compatibility code, but is not evidence that this build invokes LLVM. Both compiler paths produce instructions for the same Liverpool hardware. [Candidate build options](https://github.com/meerzulee/linux-psx/blob/886e35141787c26c2eb5df0558109d3ac35d38ad/userspace/mesa/build-candidate.py#L19), [family patch](https://github.com/meerzulee/linux-psx/blob/886e35141787c26c2eb5df0558109d3ac35d38ad/userspace/mesa/patches/0001-ps4-graphics-families.patch).

**Headless Vulkan compute needs no graphical desktop, window or swapchain.** It can operate through a render node using buffers, compute pipelines and a queue. The render-node interface permits GPU access without owning the display. [Linux render-node contract](https://docs.kernel.org/gpu/drm-uapi.html#render-nodes), [compute-only implementation example](https://github.com/SaschaWillems/Vulkan/blob/master/examples/computeheadless/computeheadless.cpp).

## 4. Which route serves the fastest Bonsai inference?

### Direct Garlic-derived GCN host

This is the closest continuity with the native Qwen9B implementation. It can preserve an existing compatible shader's actual instruction bytes and argument ABI while replacing Orbis allocation/submission with Linux buffer objects, GPU virtual addresses and fences.

It gives direct control over the final instruction program, packed layouts and command sequence. It also makes us responsible for the host contracts previously supplied by GNM or a userspace graphics driver. That work is implementation scope, not a reason to abandon the native Garlic reference.

Use **an unchanged Q3/Q4 Garlic projection with matching packed inputs and activation preparation** as the initial execution/performance control. Keep its numerical choices fixed and disable speculative differences for a matched full-model comparison. A complete Qwen9B application port is not a prerequisite for that control.

Garlic's maintainer reports approximately 21 generated tokens/s without MTP, versus 31–39 with it. The mixed Q3/Q4, activation preparation, cache representation and speculation settings are part of that reference recipe. They cannot be silently assigned to unchanged Bonsai. [Maintainer's explanation](https://github.com/leonardo-alegria/garlic-llm/issues/4#issuecomment-6914295266).

### Specialized Vulkan compute

Vulkan is a genuine candidate for the final fast implementation, not merely a desktop convenience. We can still specialize packed PTQ reads, workgroup/wave organization, register/LDS reuse, reductions, fused transforms and recurrent operations. Persistent pipelines and buffers avoid treating every operator as a new compilation/allocation. Record and batch enough dependent work to amortize the Jaguar host, with correct execution/memory dependencies. Multiple logical queues are not automatically extra hardware parallelism. [Vulkan queue contract](https://docs.vulkan.org/guide/latest/queues.html), [pipeline-cache reuse](https://docs.vulkan.org/samples/latest/samples/performance/pipeline_cache/README.html).

There is already exact-format code to borrow: Prism `43f31f400c66dd44ce52a044119db77c271fed06` contains the PTQ1_0 trit accessor, packed matrix-vector/matrix-matrix paths and FP32 Hadamard machinery. Its graph contains Bonsai's signed/grouped transformations. These are valuable operators and numerical references; adopting them does not require adopting an entire generic serving stack or all its memory defaults. [PTQ accessor](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/ggml/src/ggml-vulkan/vulkan-shaders/ptq1_0.glsl), [Vulkan implementation](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/ggml/src/ggml-vulkan/ggml-vulkan.cpp), [Hadamard shader](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/ggml/src/ggml-vulkan/vulkan-shaders/fwht.comp).

This includes material optimization work, not only a generic dequantization fallback:

| Existing kernel mechanism | Why it matters for fast Bonsai |
| --- | --- |
| [Dedicated packed PTQ/F32 GEMV](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/ggml/src/ggml-vulkan/vulkan-shaders/mul_mat_vec_ptq1_0.comp) | Reads a 28-byte block as seven words, decodes its trits efficiently and reuses activation loads across output rows. No full floating-point matrix copy is required. |
| [Signed FWHT fusion](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/ggml/src/ggml-vulkan/ggml-vulkan.cpp#L7326) | Incorporates sign multiplication into the transform path, eliminating a separate pass. |
| [Chunked FP32 GDN](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/ggml/src/ggml-vulkan/vulkan-shaders/gated_delta_net.comp) | Retains state shards in registers across a prompt chunk, reducing repeated state traffic. |

Verify actual pipeline selection on Liverpool. The source also contains optional quantized-activation and expanded-weight paths; these must not silently change the matched numerical baseline or consume the physical memory needed by the appliance. Existing optimized kernels are a starting point for GFX7 tuning, not proof that their current tile sizes are optimal on the PS4.

A Vulkan adaptation of a Garlic algorithm normally requires a suitable SPIR-V shader and produces newly compiled ISA. Vulkan's ordinary public shader interface does not take the original arbitrary Garlic machine-code blob. Preserve the algorithm/layout, inspect the emitted instructions and compare outputs rather than assume the two programs are byte-identical.

### OpenGL compute

OpenGL's compute-shader facilities could express GPU inference operations. A working Hyprland/OpenGL desktop, however, does not establish the presence of a Bonsai inference implementation. The useful numerical/code donors identified here are direct Garlic GCN and Prism Vulkan; this investigation did not identify an equivalent ready PTQ/Bonsai OpenGL backend.

OpenGL remains a possible implementation substrate, but it adds another port without a demonstrated performance advantage for this project. Do not choose it merely because a desktop demonstration uses OpenGL. Prioritize the two paths with directly relevant inference code and inspectable execution.

### Performance decision

**Keep one specialized inference design with a narrow submission/backend boundary.** Retain the native Qwen9B control. Evaluate the specialized Vulkan route and direct GCN route against the same work rather than build two complete unrelated engines.

The relevant comparison is kernel quality, useful memory traffic, physical memory peaks, host gaps and complete-request performance. A low-level API can still launch an inefficient kernel; a Vulkan shader can still be strongly specialized. Neither API label establishes the winner.

Compare these costs separately:

1. Model loading and shader/pipeline preparation.
2. Cold prefill, using bounded prompt chunks and weight reuse.
3. Warm-prefix restoration/reuse.
4. Ordinary decode, with speculation disabled for the first matched comparison.
5. Host recording/submission/waits, including sampling readback.

Move additional work into the direct host when it preserves a useful exact ISA program, exposes a needed allocation/control option, or produces a measured end-to-end improvement. Keep Vulkan when its generated kernels and host path perform as well or better. No matched PS4 measurement found in this research establishes that one API is universally faster.

## 5. What the new lineage contributes to optimization

There is a particularly useful Liverpool example in linux-psx: a Mesa metadata-fill patch exposes an existing address bound to NIR so the compiler can use a buffer-store path. The associated hardware record reports successful guarded 4092/4096-byte fills with MUBUF `buffer_store_dwordx4`, followed by a previously failing rendering workload completing. This is a bounded compiler change plus a console result, not just a build claim. [Pinned patch](https://github.com/meerzulee/linux-psx/blob/886e35141787c26c2eb5df0558109d3ac35d38ad/userspace/mesa/patches/0005-radv-bound-meta-fill-offset.patch), [hardware record](https://github.com/meerzulee/linux-psx/blob/886e35141787c26c2eb5df0558109d3ac35d38ad/docs/MESA-TESTING.md).

Garlic independently disables FLAT global-memory lowering and 128-bit LDS lowering in its working compiler recipe. The newer result reinforces the value of checking actual instruction selection. It does not establish that every FLAT instruction is defective or that the complete native Garlic bundle has already been qualified on Linux.

This is the appropriate role for the **Strix Halo 128 GB** machine: prepare builds, inspect Bonaire/GCN code and resource use, generate independent numerical references and compare candidate implementations. Actual Liverpool timing, memory bandwidth and hardware behavior are measured on the PS4. Four-console emulation is not part of the current scope.

## 6. Memory mapping and the Bonsai contract

The independently documented Linux inference installation, FelipeSales18's original PS4, provides a useful mapping example:

| Reported quantity | Meaning |
| --- | --- |
| 8 GB GDDR5 | One shared physical memory pool. |
| 1024 MiB VRAM | A fixed carveout within that pool. |
| `MemTotal = 7078948 kB`, displayed as about 6.8 GiB | Ordinary Linux-managed RAM after the carveout and other reservations; not memory exclusive to the CPU. |
| 3455 MiB GTT budget | A GPU backing-memory budget using some of ordinary RAM, not another physical memory bank. |

Its `-ngl 99` requests GPU offload; actual startup allocation/layer records determine placement. Its Qwen3-1.7B Vulkan evaluation demonstrates Linux GPU inference on original hardware. It is supporting platform evidence, while **Garlic's optimized Qwen9B remains the central execution reference**. [Inventory](https://github.com/FelipeSales18/llm-ps4/blob/264577222fc45d50ba71f16ea337d9573da89d72/ps4/INVENTARIO.md), [experiment](https://github.com/FelipeSales18/llm-ps4/tree/264577222fc45d50ba71f16ea337d9573da89d72/experiments/vulkan-check-20261105).

For the proposed headless configuration, the inspected loader map can leave about **8046 MiB of ordinary RAM with a 128 MiB carveout**, before Linux/runtime allocations. The same bytes are shared by CPU-managed allocations and GTT backing; do not add them together. The kernel's default GPU backing limit also needs an explicit budget appropriate to the model. A smaller display reservation is a capacity choice, independent of Vulkan versus direct submission. [Loader map](https://github.com/ArabPixel/ps4-linux-loader/blob/de22b91e58ecbb7151cb622047e2786f9a9b9965/linux/ps4-kexec-common/linux_boot.c#L91).

Keep Bonsai's **published PTQ weights, full vocabulary, FP16 K/V, FP32 recurrent/convolution state and at least 16K total context** as the current contract. Existing arithmetic puts weights, generated transforms and one 16K live state at about **6883 MiB**, leaving about **1163 MiB** against that loader map for all other allocations. This is a capacity ledger, not a measured final peak. One packed weight copy and bounded loading/workspace/checkpoint buffers are essential. [Detailed source-derived ledger](BONSAI-ADAPTATION.md#capacity-and-allocation-lifetimes), [model integration contract](BONSAI-REPO-CONTRACT.md).

Both candidate APIs ultimately depend on the Linux memory mappings. Measure the same packed Q3/Q4 projection over actual VRAM/GTT placements before attributing a difference to the API. Do not assume that a larger reported heap alone produces native Garlic bandwidth, or that changing to direct DRM alone changes the physical route.

## 7. Handoff to the main agent

1. **Use the recent installations as platform lineage.** Omarchy is running on original and Slim consoles; Ritiek supplies a running NixOS/SSH/Tailscale precedent and a concrete image/init bridge.
2. **Keep the appliance lean.** Reuse the needed PS4 kernel/firmware/boot integration with NixOS services. The desktop is not a deployment dependency.
3. **Keep Garlic Qwen9B central.** Freeze a known mixed-Q3/Q4 kernel/projection and its arithmetic as the Linux control. Transfer useful operators/layout/scheduling techniques into Bonsai's distinct PTQ graph.
4. **Treat Vulkan as a full optimization candidate.** It can host specialized native GPU execution. Preserve direct GCN submission for exact-byte controls and demonstrated instruction/host/memory advantages. Do not choose OpenGL solely from desktop success.
5. **Optimize the actual measured cost.** Packed reads, shared transforms, ratio-six attention, grouped recurrence, bounded prefill and reduced host gaps matter more than the API name. Retain source/model/compiler identities and numerical fixtures with each candidate.
6. **Use Strix for kernel preparation; PS4 for selection.** Cross-compile/inspect/reference on Strix, measure final throughput and memory behavior on Liverpool. Include the intended headless services in the final physical-memory measurement.

The deliverable remains optimized Bonsai on headless NixOS, using the demonstrated Garlic engineering approach and the recent psX/NixOS platform work.
