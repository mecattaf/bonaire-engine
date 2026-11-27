> Historical research snapshot, 27 November 2026. Private operator/harness locators were removed or replaced with portable placeholders. Original technical claims and superseded proposals are retained as research history. Current repository status, package manifests and qualification records take precedence. See [snapshot policy](README.md).

# Parallel eight-hour track A: Slim Linux runtime

27 November 2026. Scope only: no implementation, builds, model runs, console access or remote changes in this research turn.

**Track A receives its own full eight-hour session.** Its job is to run the known Garlic Qwen3.5-9B computation under headless NixOS on the Slim, with correct GPU execution, fast memory access and Ethernet access. Preserve the existing compiled kernels, weight packing, computational graph, cache configuration and sampling fixtures while replacing the Orbis backend. **Bonsai integration is absent from A's critical path.** Track B independently spends its full eight hours on Bonsai operators/graph/state in the existing Garlic-style Strix lab/reference environment.

This is not a three-hour runtime / three-hour model / two-hour integration sequence. Neither track must wait for the other to finish. A passing Linux host and passing Bonsai fixtures are separately useful deliverables; full cross-track Bonsai execution is subsequent integration, or an optional demonstration only if both finish early.

## Track A ownership and boundary

A owns the small Linux buffer/code/dispatch/fence layer, explicit CPU-pointer versus GPU-VA handling, compute initialization, coherency, memory placement, clock/resource observations, error reporting and a minimal Ethernet-facing execution surface. Reuse the known Qwen9B graph/runtime logic to exercise it; do not redesign that graph while measuring the host. Remove Sony API calls and opaque GNM state, plus application/UI/audio features irrelevant to this control. Existing Qwen performance features remain available, but isolate no-MTP decode first.

NixOS installation, boot media and recovery are a **separate parallel owner's deliverable**. A supplies its needed kernel/firmware/device-access requirements immediately. Do not silently charge installation work to A or declare runtime success from a Strix-only build. If the Slim is not booted in time, A can deliver a ready package and fixtures, but hardware acceptance remains blocked and explicitly unclaimed.

The current source basis is Garlic/Fanom `0dbdb782c57c2e686d8e2320cbd1dc78231a48ee` and PS4 Linux `88f8f4308079fa3b542988816b18f2510ad8ce37`. Full dependency reasoning is in `/tmp/ps4-orbis-dependency-audit-2026-11-27.md`; this document specifies the parallel work contract instead of repeating it.

## Hour-zero contract: B can work without A

Freeze this as a short manifest plus a few existing-style C/Python records and raw fixtures. It is an interchange boundary, **not a new plugin framework, graph compiler or generalized tensor runtime**. B keeps using its existing lab host/reference runner and emits the same portable fixture descriptions; A implements only the Linux side. Neither side needs the other's live machine or runtime to compile its work.

| Item | Contract supplied at hour zero |
|---|---|
| Reproducibility | Source commits; compiler executable/version/hash and exact invocation; kernel-bundle/text hashes; model/config/tokenizer identifiers; build switches including MTP/cache choices. `amdgcn-amd-amdhsa`, `-mcpu=bonaire` (LLVM gfx704), current disabled FLAT/DS128 lowering and fast-math policy are explicit. Strix's own GPU target must never leak into PS4 binaries |
| Buffer identity | Stable buffer ID, byte size, required alignment, usage, ownership and suballocation offset. Runtime representation separates **CPU mapping** from **64-bit GPU VA**. All GPU arguments/code/IB/state use GPU VA; CPU code accesses CPU mappings. Fixtures serialize buffer-ID + byte-offset bindings, never a machine's pointer values |
| Kernel identity/resources | Existing `PKRN` header `<4sII>` and 52-byte records `<32sIIIII>`: name, entry offset, RSRC1, RSRC2, user-SGPR count, kernarg-SGPR index; complete `.text` follows. Add sidecar metadata for kernarg byte size/schema, declared LDS/scratch, local dimensions and expected address space. Existing 9B control is 130 kernels, 411,460 text bytes, all six user SGPRs/kernarg at SGPR4/256-byte entry alignment/no scratch |
| Dispatch/arguments | Symbol + resource record + three-dimensional group/local sizes; current kernels use X groups with Y/Z=1. Kernarg block alignment 64 bytes; pointer fields eight-byte aligned/eight bytes, `u32`/`f32` fields four bytes. Existing six user values are four zero private-buffer SGPRs then low/high kernarg VA. New incompatible scratch, hidden arguments or SGPR requirements fail explicitly; no out-of-bounds six-element-array extension |
| Operation and shape | Model-qualified operation ID, actual kernel symbol, tensor dimensions/strides, logical dtype and physical codec. Retain existing Qwen symbol names in A; B may add Bonsai symbols without renaming A. Fixture captures exact arguments and dispatch dimensions rather than inferring them from an operation name |
| Packed-weight/decoder layout | Model-module manifest specifies tensor offsets/sizes, rows/columns, scales location, format ID and codec version. A retains its existing Qwen Q3/Q4/SWAR packing exactly. B specifies Bonsai PTQ143 group-128 packing, signs/normalized Hadamard basis and grouped-GDN ordering separately. Reusing machine-code ABI does **not** make those weight codecs interchangeable |
| State transition | Model configuration/layer types, token position, valid KV extent, pre-state, inputs and expected post-state. Record cache dtype/codec and physical strides per model. A preserves its known Qwen cache configuration for host parity; B preserves Bonsai FP16 KV and FP32 recurrent/convolution state. No global cache setting silently changes either control |
| Visibility/lifetime | CPU writes finish before GPU use; dependent kernels see earlier writes; CPU reads occur after completion and required visibility; arguments/code/buffers remain live through their fence. The semantic contract is shared; Linux PM4/cache operations belong to A, existing lab behavior to B |
| Numerical evidence | Little-endian raw input/output/state bytes + dimensions/dtypes + hashes, deterministic seed/token IDs and reference identity. Copy/add self-tests are exact. Floating operators record max absolute/relative error and chosen tolerance per operator; recurrent fixtures include multi-step drift. No universal tolerance invented to pass a failing graph |
| Result record | Fixture ID, output/state hashes/errors, submitted/completed status, timeout/reset errors, GPU work time where calibrated and wall time. Unsupported capability produces an explicit unsupported result, not silent CPU fallback labeled as GPU success |

The existing bundle SHA256 is `5e06cd28a07f37ed858bf77c9e1feee079a5d5cf8f953f93c053a62cee8e20fa`; text SHA256 is `1bfafc89262aecd93ea02e2465ba562cf4c650c12f59c604e36abb28bd10873d`. B can immediately prepare code/fixtures against this ABI while extending the model-specific codec and state schema in its own module. A does not need B's complete Bonsai graph to validate dispatch, pointers, coherence or throughput.

The first shared fixture is existing `add`, args `ppu`, two F32 buffers of 16,384 elements, 64 groups × 256 work-items. Preserve the three chained dispatches and the second submission after CPU rewriting the same addresses. Then share actual selected Qwen projection fixtures and B's actual PTQ/Hadamard/GDN shapes. The checked source, not guessed dimension constants, defines each complete call record.

## Full-window A milestones and acceptance

These are ordered evidence gates within **A's entire eight-hour window**, not fixed serial time allocations. Compilation/fixture preparation can run on Strix while Slim measurements proceed. A owns runtime/performance work throughout; it never hands its remaining hours to Bonsai integration.

| Checkpoint | Concrete milestone | Acceptance / useful failure artifact |
|---|---|---|
| Start | Freeze manifests, control assets/config and minimal backend boundary; agree with boot owner | Commits/hashes, package inputs and device/firmware requirements recorded; B already has the shared contract |
| Early | Headless Linux host opens render node, queries IP/CUs/rings/budget, maps BOs and uploads unchanged code | Correct distinct CPU/GPU address handling, fence completion/error paths and chained-add/self-rewrite pass; actual firmware, CU and ring observations captured |
| Early-to-middle | Establish memory placement and cache correctness before drawing speed conclusions | Cached GTT, WC GTT and reserved VRAM tested with matched shader streaming/copy and packed GEMV. Log BO/PTE/cache/domain choices and hot versus weight-sized working sets; reject corrupt/unstable configurations |
| Middle | Run preserved Qwen runtime with selected projection/state fixtures, then graph/decode | Matching control arithmetic/config and expected outputs/state; no accidental re-quantization, dequantized weight cache, narrowed head or hidden CPU fallback. Measure submit/barrier/work costs separately |
| Middle-to-late | Recover specialized performance on the best correct mapping | Compare identical raw kernels/shapes, sustained clocks and native control conditions. Concentrate on the measured dominant issue: memory route, dispatch/cache cost or a demonstrated state mismatch. Do not change numerical policy while attributing host performance |
| Late | Exercise preserved no-MTP decode and prefill over Ethernet; retain repeatability | Headless request returns token IDs/text and explicit errors; tokenizer/template/sampling fixed, GPU work vs end-to-end throughput separated. Repeated warm requests and clean process restart do not produce stale state or false success |
| End of A's eight hours | Deliver the working slice and its evidence, or the narrow blocking reproducer | NixOS package/service invocation, source changes, fixture/results manifest, memory/clock/performance ledger and remaining gate. A full Qwen graph is the target, not a guaranteed result; operator-only progress is reported as such |

Known Qwen9B native reports remain **approximately 21 tok/s without MTP, 31–39 with MTP and 43 for code**. These are comparison references, not acceptance numbers guaranteed on Linux, and the source does not state the exact 21-tok/s context. Reproduce matched checkpoint/codec, full output head, prompt/token IDs, cache settings, MTP setting and hardware. Establish the no-MTP host baseline first; MTP is a later controlled toggle if the graph is already correct. Prefill and long-context cases get their own timing; short decode cannot qualify them.

The highest-value runtime question remains whether Linux TT/GTT's `SYSTEM`/`SNOOPED` mappings reach native Garlic-equivalent bandwidth. WC CPU mapping alone does not prove that. Direct DRM and Vulkan with the same BO/PTE placement can share a bottleneck; a source-supported, measured kernel mapping fix belongs to A if needed. Existing Linux source already supplies firmware/MEC setup, compute MQDs, GPUVM and fences; writing a new driver is not the starting task. Preserve native-kernel FLAT/DS128 workarounds while isolating this host question.

Ethernet does not require building a new server stack. Expose the smallest existing Gufo-compatible/request adapter needed for text control, health/capability status and error reporting. Bind/configure it explicitly for the test network and retain request IDs/timing. UI, discovery, distributed scheduling and all-model API completion are outside A's critical path.

## How the two tracks join later

B delivers model-specific raw code/metadata where available, decoder/layout rules, exact call fixtures, state transitions and numerical evidence. A delivers a Linux executor satisfying the shared buffer/dispatch/visibility contract plus measured capabilities. Subsequent integration binds B's kernel arguments to A's GPU VAs and runs B's fixtures before full Bonsai decode. No automatic cross-device session-cache compatibility is assumed.

The common host boundary remains usable by later Gemma E4B/12B, Qwen ASR/TTS, Maple and Parakeet modules. Keep per-module codec/state/preprocessing/fixtures and explicit capability reports; do not build the whole roster during A or advertise unqualified modules. Qwen9B is the known computational control, not a mandatory product dependency. Bonsai keeps its unchanged published weights, full vocabulary, FP16 KV, FP32 state and minimum 16K context in B and later integration.

Runtime-sensitive eventual tests run through `runtime-test` on the target, with normal timeout/reset evidence retained. That wrapper does not isolate a GPU-wide hang. Compilation/reference fixtures go to Strix; NAS does not become a fallback builder. This document authorizes no tests or changes by itself.

Primary source entry points: [Garlic compiler/descriptor ABI](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/pc/gpu.py#L172), [kernel export format](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/pc/export_chat.py#L35), [runtime argument/dispatch code](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine.c#L711), [native coherence self-test](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine.c#L1114), [Linux compute initialization](https://gitlab.com/rmuxnet/linux/-/blob/88f8f4308079fa3b542988816b18f2510ad8ce37/drivers/gpu/drm/amd/amdgpu/gfx_v7_0.c#L4044), [maintainer performance statement](https://github.com/leonardo-alegria/garlic-llm/issues/4#issuecomment-6914295266).

## Unknowns and proposed defaults

- **Slim readiness:** boot/install is separately owned. Default: deliver the package/contract immediately and record target availability; never report Strix-only evidence as Slim acceptance.
- **Runtime duration:** eight hours is A's full work window, not a promised port completion. Default: use evidence gates, retain failed reproductions, and avoid an arbitrary handoff to model integration.
- **Performance equivalence:** fast mapping, clocks, compute-state parity and stable long-context execution remain unmeasured. Default: unchanged Qwen kernels/config first; one variable at a time, no-MTP baseline and explicit memory/clock records.
- **Parallel independence:** B must not wait for A's live runtime. Default: freeze the short artifact/ABI/fixture contract at hour zero, support B's existing lab host and serialize symbolic buffer bindings rather than pointers.
- **Control versus Bonsai precision:** current Qwen cache/activation policies and Bonsai's FP16-KV/FP32-state policy differ. Default: encode both per module; never silently apply Qwen's low-bit cache or activation transformations to Bonsai.
- **Scope:** A owns Linux runtime and Ethernet correctness/performance for the whole window; B owns Bonsai adaptation for the whole window. Default: join after independent qualification; preserve the broader roster through small model contracts rather than adding all modules to either critical path.
