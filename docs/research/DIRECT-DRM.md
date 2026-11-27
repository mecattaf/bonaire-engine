> Historical research snapshot, 27 November 2026. Private operator/harness locators were removed or replaced with portable placeholders. Original technical claims and superseded proposals are retained as research history. Current repository status, package manifests and qualification records take precedence. See [snapshot policy](README.md).

# Extending Garlic onto headless NixOS: direct AMDGPU submission

27 November 2026. Source research only; no compilation, model execution, console access, GPU test or runtime change. This preserves the completed text estimates in `/tmp/ps4-text-throughput-scope-2026-11-27.md`.

**Finding:** Extend Garlic's specialized packed kernels and graph under a small Linux host layer. Existing PS4 Linux amdgpu already supplies BO allocation, GPUVM, compute-ring submission and fences; the source does not establish a need to write a new kernel driver. **A working Linux Garlic/direct-DRM engine is still work to do.** Prism and MLX remain numerical oracles/selective donors, not a requirement to retain a whole inference engine whose allocation behavior defeats the capacity target.

**Recommended first prototype:** direct libdrm submission of an unchanged Garlic packed kernel, because that preserves its existing ISA and ABI while isolating the Linux host/mapping cost. This may be a smaller initial slice than re-expressing many native kernels through Vulkan, provided GFX7 dispatch initialization is bounded. Decide the production host after this evidence; retain specialized Vulkan as a control and selective donor.

Vulkan and direct libdrm submission eventually use the same Linux amdgpu driver. Direct submission adds control of the exact native ISA, kernel ABI, command packets and allocation/lifetime policy. It cannot manufacture bandwidth or bypass a slow GPU memory mapping merely by changing API.

## The useful implementation already in Garlic

The inspected baseline is Fanom **`0dbdb782c57c2e686d8e2320cbd1dc78231a48ee`**, preserving the original Qwen3.5-9B lineage and adding Maple. Four entry points matter:

| Source | What transfers | Linux-specific replacement / adaptation |
|---|---|---|
| `pc/gpu.py`, `load_cl`, `Kernel`, `cl_dispatch` | OpenCL-C compiler invocation, ELF `.text`/symbol extraction, 64-byte kernel-descriptor parsing, RSRC/LDS/user-SGPR metadata | Compile offline on Strix; retain descriptor checks. Upload code into a Linux BO and relocate entry/kernarg addresses to GPU virtual addresses |
| `chat/engine.c`, `reserve_garlic`, `gpu_alloc`, `W` | One packed copy, explicit aligned suballocation, bounded scratch, tensor offsets and row-I/O overlap | Replace `sceKernelAllocate/MapDirectMemory` and CPU-pointer-as-GPU-address assumptions with BO handles plus separate CPU map/GPU VA fields |
| `chat/engine.c`, `dispatch`, `begin`, `submit_go/wait` | Per-dispatch register state, batched command lists, argument lifetime, dependency/cache intent and timestamps | Replace GNM initialization/submission/polling with GFX7 compute IBs, libdrm CS/fence handling and Linux cache visibility rules |
| `shaders/{common,qwen35,prefill,maple}.cl` and `attn.h` | Wave64 reductions, packed tiling, fused convolution/DeltaNet, prompt register reuse, ternary decode, full-head execution | Keep Qwen9B as the control; adapt Bonsai's codec/basis and 64-layer/ratio-six/48-value-head geometry against Prism/MLX fixtures |

Sources: [compiler/ABI loader](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/pc/gpu.py#L172), [native host](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine.c#L746), [recurrent kernel](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/shaders/qwen35.cl), [Maple kernels](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/shaders/maple.cl).

Garlic already uses **OpenCL C as a source language without an OpenCL runtime**: Clang targets `amdgcn-amd-amdhsa`, `-mcpu=bonaire`, `-nogpulib`. The actual compiler target matters: LLVM calls Bonaire **gfx704**; some shader comments say gfx701. Do not silently substitute Strix's ISA. The current flags disable **FLAT global-memory lowering** and **128-bit LDS instructions**, citing hangs/wrong data on PS4. They also use fast math, which requires numerical qualification for new model modules. [Actual flags](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/pc/gpu.py#L177), [LLVM target table/ABI](https://llvm.org/docs/AMDGPUUsage.html).

The loader reads descriptor SGPR/VGPR/LDS requirements instead of guessing. Existing kernels commonly receive four zero private-segment SGPRs, a 64-bit kernarg pointer in the following two, and hardware-provided group/work-item IDs. Code entries are 256-byte aligned. Kernel argument padding and every GPU pointer must match the compiler ABI. Garlic rejects spills/scratch and unsupported user-SGPR features; retain those failures until there is deliberate support. Changing compiler version can change descriptors or instruction selection even when source is identical.

## The Linux host that would actually be built

Use the existing PS4 kernel and a regular render-node service with the necessary device permission. The pinned Strawberry kernel **`88f8f4308079fa3b542988816b18f2510ad8ce37`** initializes Liverpool/Gladius GFX7 MEC compute queues, MQDs, GPUVM and fence machinery. Its `AMDGPU_GEM_CREATE`, `GEM_VA`, `BO_LIST`, `CS` and wait/info IOCTLs are render-node allowed. Kernel code owns firmware loading, ring management, VMIDs, scheduling and recovery. [Compute initialization](https://gitlab.com/rmuxnet/linux/-/blob/88f8f4308079fa3b542988816b18f2510ad8ce37/drivers/gpu/drm/amd/amdgpu/gfx_v7_0.c#L5641), [IOCTL table](https://gitlab.com/rmuxnet/linux/-/blob/88f8f4308079fa3b542988816b18f2510ad8ce37/drivers/gpu/drm/amd/amdgpu/amdgpu_drv.c#L3098).

A minimal host has six concrete responsibilities:

1. Open the render node; query actual ASIC/IP version, available compute rings, VA limits and memory budget; create a normal-priority amdgpu context.
2. Allocate/map BOs using `amdgpu_bo_alloc`, CPU mapping, VA range allocation and `amdgpu_bo_va_op`. Represent each buffer as **handle, CPU mapping, GPU VA, size, domain/cache flags and ownership**. Put only GPU VAs into kernels/PM4.
3. Place code, kernargs, IB and small outputs in bounded allocations; map packed model/state BOs once. List every referenced BO in submissions so the kernel can validate and retain residency/dependencies.
4. Emit the necessary GFX7 `SET_SH_REG` program address/resource/thread/user-data state and `DISPATCH_DIRECT`, with correct compute packet/dispatch flags and required barriers. Reuse Garlic's intent, not its 256-dword Sony default-state blob. Audit GNM thread-management/default/trap assumptions against Linux queue state.
5. Submit an indirect buffer with `amdgpu_cs_submit` on an available compute ring; wait/query a kernel fence, handle timeout/reset errors and read coherent results. Kernel compute fences already emit `RELEASE_MEM` with cache flush/invalidate; barriers between kernels within one IB remain the userspace host's job.
6. Retain allocations/arguments until their fence completes; bound staging, record GPU timestamps and distinguish CPU submit/wait from GPU work. Add reset/error reporting without silently declaring a failed kernel successful.

The direct path does **not** need HSA queues, `/dev/kfd`, HIP, a display server or Sony libraries when using the ordinary DRM CS path. It also does not need user trap/debugger support for spill-free, nontrapping kernels. Avoid debugfs/MMIO register tools in normal inference. [BO/VA implementation](https://gitlab.freedesktop.org/mesa/drm/-/blob/libdrm-2.4.125/amdgpu/amdgpu_bo.c), [CS/fence implementation](https://gitlab.freedesktop.org/mesa/drm/-/blob/libdrm-2.4.125/amdgpu/amdgpu_cs.c), [GFX7 fence and IB code](https://gitlab.com/rmuxnet/linux/-/blob/88f8f4308079fa3b542988816b18f2510ad8ce37/drivers/gpu/drm/amd/amdgpu/gfx_v7_0.c#L3382).

**Important evidence limit:** libdrm's compute NOP/CP-copy examples demonstrate the API family. Its `shader_test_for_each` at **libdrm 2.4.125** only selects shader fixtures for GFX9/10/11 and skips other versions. Running its dispatch test on GFX7 can therefore report a skip, not shader success. A GFX7 kernel fixture plus correct packet initialization must be supplied. [Compute CS example](https://gitlab.freedesktop.org/mesa/drm/-/blob/libdrm-2.4.125/tests/amdgpu/basic_tests.c#L1357), [explicit version gate](https://gitlab.freedesktop.org/mesa/drm/-/blob/libdrm-2.4.125/tests/amdgpu/shader_test_util.c#L90).

## The mandatory memory-route gate

Native Garlic allocates write-combined **Garlic** memory; Aether separately uses write-back **Onion** control memory. Linux's names “VRAM,” “GTT,” “device local” and “host visible” are not enough to identify the same physical bus/cache behavior.

Pinned Linux source sets **`AMDGPU_PTE_SYSTEM` for TTM TT/GTT backing**. Cached TTM adds `PTE_SNOOPED`; `CPU_GTT_USWC` selects write-combined CPU caching but does **not remove SYSTEM**. The inspected GFX7 PTE hook does not supply a PS4-specific SYSTEM override. Thus neither shared physical GDDR5 nor a WC CPU mapping proves native-Garlic-equivalent GPU access. [TTM PTE flags](https://gitlab.com/rmuxnet/linux/-/blob/88f8f4308079fa3b542988816b18f2510ad8ce37/drivers/gpu/drm/amd/amdgpu/amdgpu_ttm.c#L1439), [GFX7 PTE hook](https://gitlab.com/rmuxnet/linux/-/blob/88f8f4308079fa3b542988816b18f2510ad8ce37/drivers/gpu/drm/amd/amdgpu/gmc_v7_0.c#L507).

The first comparison must measure **cached GTT, WC GTT and reserved VRAM**, using identical streaming reads, copy, packed Qwen GEMV and CPU/GPU readback correctness. Qualify both small hot buffers and weight-sized working sets. Direct DRM using the same BO/PTE choices can inherit the same slow path as Vulkan. Conversely, a correct mapping/cache fix may benefit both hosts. Raising the TTM ceiling exposes allocation capacity, not a proven fast route. **176 GB/s is the nominal memory interface, not an achieved number for these mappings.** A kernel/PTE change is conditional on this evidence; writing a new kernel driver is not the starting assumption.

## Existing ports and what they prove

- **Garlic Qwen3.5-9B is the principal control.** The original maintainer reports approximately 21 tok/s without MTP and 31–39 with MTP. Preserve its mixed Q3/Q4 layout, full target head and actual cache configuration while isolating the Linux host. Then separately change to Bonsai's required FP16 cache. No measured same-checkpoint Qwen9B native-versus-Linux comparison was found here. [Maintainer](https://github.com/leonardo-alegria/garlic-llm/issues/4#issuecomment-6914295266).
- **Aether `eea3115…` is an actual native GNM/GGML operator bridge**, with `ggml_compute_forward_mul_mat` → `ps4_gnm_try_mul_mat`, candidate logging, early CPU verification and fallback. It is opt-in and limited to F32/Q4_K/Q5_K/Q6_K matvec shapes. Its cached transpose **dequantizes weights to F32** and has a 1536 MiB cap: useful hook/host-validation ideas, but unsuitable as Bonsai's packed memory design and not a Linux DRM port. [GPU contract](https://github.com/helloitu/aether-llm/blob/eea3115ccdca09e3e18dbe3a73aaee22a8c0e310/GPU.md), [bridge implementation](https://github.com/helloitu/aether-llm/blob/eea3115ccdca09e3e18dbe3a73aaee22a8c0e310/source/ps4_gnm_bridge.cpp).
- **Jupi's Linux PS4 Pro work** reports a working Qwen0.6B Vulkan matvec route after forcing small batches; the companion audit verifies 481/481 matvec cases and failed matmul cases. Its suspected 128-bit LDS problem aligns with Garlic's explicit compiler restriction, but a modified-Mesa A/B is still needed to prove causation. This is evidence for targeting a concrete compiler/kernel issue, not evidence that generic Vulkan must always be slow or that 0.6B results predict 9B/Bonsai. [Garlic issue 10](https://github.com/leonardo-alegria/garlic-llm/issues/10), [Jupi source/benchmarks](https://github.com/kamdog6414/jupi/tree/e76750add3f25514e75c0a045f67545fa6af9c35/benchmarks/2026-11-19-full-offload).
- **Other primary Linux inference evidence is limited but real:** Carlos Georges reports all 25 layers offloaded with exact expected short-prompt output, followed by a longer-prefill fault and unsuccessful recovery. Felipe's independent Linux project supplies Vulkan inference/evaluation records and GPU hangs. Neither establishes reliable 16K Bonsai or a ready direct-Garlic Linux engine. [Carlos's result and limits](https://carlosgeorges.com/notes/ps4-linux.html), [Felipe source](https://github.com/FelipeSales18/llm-ps4).
- **A raw Linux PM4 example exists on other hardware:** `allbilly/amdgpu` at `d0f11604…` opens DRM, maps BO/VA, uploads ISA, submits a compute IB and verifies simple outputs on Renoir gfx90c. Reuse its API scaffolding, not its GFX9 ISA/register assumptions. [Source example](https://github.com/allbilly/amdgpu/tree/d0f11604a305eccc262e05fd60330e85095f941c).

The bounded search did not identify a qualified ready-made Linux direct-DRM Garlic engine. The current kernel API, Garlic compiler/kernel/graph code and existing userspace examples substantially reduce the unknowns, without eliminating bringup work.

## What direct control gains over specialized Vulkan

Direct submission can preserve Garlic's exact compiler/ISA and raw argument ABI, expose allocation/cache choices explicitly and remove an unnecessary general-purpose runtime layer. It gives a useful way to isolate whether shader lowering, barriers, submission or mappings cause a regression. Standard Vulkan does not directly ingest arbitrary Garlic ELF/native ISA; its GLSL/SPIR-V kernels need their own lowering and resource binding.

However, specialized Vulkan can also pre-record batches, retain packed BOs, fuse adjacent operations and reuse explicit allocations. Better tiling, prefix reuse, fewer copies and correct GQA are not exclusive to direct DRM. Removing Vulkan does not add native FP16 arithmetic, matrix cores, memory capacity or a fast GTT route. Choose by the **matched packed kernel + same memory mapping** comparison; keep the Gufo/model API independent of this host choice.

## The bounded first slice

For a seven-to-eight-hour implementation session, the concrete direct-path target is **one reusable Linux host plus matched Qwen9B operator evidence**, then a Bonsai PTQ/FWHT operator if the host is sound:

| Slice | Concrete result | Difficulty / gating fact |
|---|---|---|
| Host and compiler manifest | Jaguar host; Bonaire raw `.text`/descriptor; BO/GPU-VA/kernarg/IB ownership; explicit fence/error handling | Systems adaptation with known APIs; device-specific GFX7 packet state and available rings still untested |
| Fill/copy and readback | Correct CPU→GPU→CPU updates, including reused addresses and chained kernels | Coherence/ABI gate before any speed result; a CP copy alone is insufficient |
| Memory and Qwen control | Same packed Q3/Q4 projection, same shape/input/output, WC/cached/VRAM timing | Determines whether Linux memory mapping or kernel/submit cost dominates; retain full head and no-MTP control |
| Bonsai operator slice | PTQ group-128 + signed/inverse FWHT and actual 5120/17408 dimensions | Numerical/format adaptation; preserve codes/scales, F32 state and grouped ordering; no full dequantization cache |
| Gufo extension contract | Common Linux/GCN buffer/dispatch boundary with model-specific codec, graph, preprocessing, cache identity and fixture manifests | Keep Bonsai, Gemma E4B/12B, Qwen ASR/TTS, Maple and Parakeet modules; report qualification per capability |

Reserve the first half for host/coherence/Qwen evidence and the second for one dominant kernel and reproducible measurements. A whole Bonsai engine, long-context branch/state management and all speech/media graphs require subsequent model-module work; the roster remains part of the architecture. Strix can compile and generate fixtures, but cannot validate this GPU's mappings/ISA. Runtime-sensitive target tests eventually use `runtime-test`; it does not turn a GPU hang into an isolated virtual GPU. No such tests are authorized or performed in this source-research turn.

## Unknowns and proposed defaults

- **Kernel sufficiency:** source provides the required GFX7 DRM mechanisms. Default: use the current PS4 amdgpu kernel; require observed available-ring/BO/dispatch evidence before proposing kernel modifications.
- **Fast memory route:** native Garlic versus SYSTEM/SNOOPED GTT remains unmeasured. Default: make identical packed-GEMV/streaming/coherent-readback tests across cache/domain choices the first bandwidth gate for both APIs.
- **Shader ABI and compiler hazards:** default: pin Garlic's Bonaire compiler settings and descriptor parser, reject spills/unsupported features, preserve disabled FLAT/DS128 lowering initially and check disassembly.
- **First comparison:** unchanged Garlic Qwen3.5-9B operators and no-MTP decode; then Bonsai's additional shape/codec/basis changes. Do not explain a 9B performance gap using an unrelated small-model benchmark.
- **Implementation direction:** extend Garlic specialization under a small Linux host, with Prism/MLX oracles and selective code donors. Direct DRM and specialized Vulkan are alternative host/backend choices sharing the same physical driver/memory gates.
- **Community roster:** keep common host interfaces and independent model contracts/fixtures; advertise only qualified modules. Bonsai's published model, full vocabulary, FP16 KV, FP32 state and 16K floor remain binding.
