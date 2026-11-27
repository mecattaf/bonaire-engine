> Historical research snapshot, 27 November 2026. Private operator/harness locators were removed or replaced with portable placeholders. Original technical claims and superseded proposals are retained as research history. Current repository status, package manifests and qualification records take precedence. See [snapshot policy](README.md).

# A unified PS4 runtime: the concrete donor architecture

27 November 2026. Source-backed design, not an implementation. Bonaire is the GPU compiler/ISA target; this repository would provide the Linux runtime around it. The existing Garlic Qwen9B execution is the control, while Bonsai is an independent model integration. The two full eight-hour workflows remain in [AFTERNOON.md](AFTERNOON.md).

## One device core, specialized model providers

**Proposed architecture:** Linux amdgpu execution core, checked compiled-kernel packages, model-family providers, and Gufo-compatible serving. Providers can use a specialized Vulkan path where qualified; direct libdrm is the first exact-instruction control. These are implementations behind a narrow execution boundary, not two unrelated products.

The device core owns buffer objects, CPU mappings, GPU virtual addresses, code/argument lifetime, submission, fences, visibility and device health. It should know about bytes, resources and dispatches without hardcoding Bonsai tokenization or speech preprocessing. It must expose measured memory and completion behavior rather than equate a large heap with fast usable RAM.

A model provider owns its artifact reader, tensor roles/layouts, numerical graph, tokenizer/template or audio frontend, state geometry and capability declarations. Its execution can be fused and model-specific. A unified runtime need not force dense text, MoE, decisions and speech through a universal graph interpreter.

## Gufo: lift the complete extension concept

**Established donor:** published Gufo `9faf2a84717aeb80930f9305f675f3c0c8dd3f40` has a registry, GPU-free probes, factories and distinct text/ASR/TTS/decision runners. It also supplies resource claims, lifecycle/cancellation, capability reporting and model-owned cache interfaces. The inspected local `12effe369662ac572cb100cd20157f56a74e2da0` lacks that extension tree, so this is an explicit source donor, not a switch already available locally.

Keep registry/manifest semantics, provider IDs, deterministic registration, artifact discovery and execution callbacks. Gufo's borrowed `Host` is not a GPU allocation HAL: the PS4 device implementation still has to exist behind providers. Generic cache adapters, streams/completions, resource claims and compatibility identity transfer; HIP page mappings, state materialization and convenience copy helpers need DRM equivalents.

The documented non-HIP provider flag is implemented for selected text paths, but inspected audio selection and load-failure diagnostics still contain HIP assumptions. Start the PS4 host without the HIP backend and explicitly adapt those paths. Actual extension API series is 0.3; the guide's 0.2 prose is stale. Matching-build static registration/Nix extension packages are the sensible first delivery. Experimental dynamic modules use C++ types and exact build identities, not a universally stable binary ABI. [Full donor audit](GUFO-PLUGIN-DONOR.md).

## FastFlowLM: complete hardware/model packages

**Established donor:** official FastFlowLM `c0d6198c38d107b42ab5f2896979ea0e8497dac6` separates frontend/backend factories, family engines, compiled hardware kernels and complete model-file manifests. Its development kit warns that incompatible engine/kernel/weight combinations can yield wrong output or hangs. Its state API leaves physical snapshot allocation to the engine and eviction/budget policy to the caller.

Transfer that ownership and packaging discipline. A PS4 package identifies source/compiler/features, raw code and resource descriptors, argument schemas, target, workgroups, codecs, unchanged model hashes, tokenizer/config/templates, encoder/codec sidecars and tested limits. Validate the combination before dispatch. A successful compile is not sufficient evidence of compatibility.

FastFlow's same-weights Flash releases are the right optimization analogy. XDNA instruction binaries, Q4NX conversion and AVX-512 host assumptions are separate hardware choices and do not become PS4 requirements. [Full donor audit](FASTFLOW-DONOR.md).

## Strixflerp: disciplined composition without another framework

**Established donor:** Strixflerp `229b1538b8354ef61af62d571bb32fa5a024f09e` assembles kernel, format, runtime and executor modules through recipes. Its versioned executor contract preserves capability and state/speculation distinctions instead of pretending every executor behaves identically. Numerical comparison must use the same forward shapes/history when exact identity is claimed. [SPEC](https://github.com/TheBeaninator/strixflerp/blob/229b1538b8354ef61af62d571bb32fa5a024f09e/SPEC.md), [executor ABI](https://github.com/TheBeaninator/strixflerp/blob/229b1538b8354ef61af62d571bb32fa5a024f09e/include/flerp/executor.h).

Use a small provenance/recipe convention for PS4 contributions: source origin/version/license; numerical and tensor-layout contract; target/compiler/resource requirements; fixtures; measured end-to-end result. Distinguish harvested, compiled, numerically checked and benchmarked code. Borrow coalescing, reuse, fusion and scheduling algorithms, then adapt them to GCN and the actual codec. Retain one packed weight copy; a faster donor layout with a second full representation may be unsuitable here.

## Model integration is repeatable work

For Bonsai, add PTQ group-128 decoding, signed/inverse FWHT, F32 gates, canonical recurrence, ratio-six attention and explicit long-context state. Independent fixtures specify each operation; completed operators become reusable coverage. Preserve full vocabulary, FP16 KV and FP32 recurrent/convolution state. No additional quantization is part of this design.

The same provider pattern retains Maple, Gemma E4B/12B, Qwen ASR/TTS, Parakeet, Chatterbox and LFM audio. Sidecars and capabilities belong in each complete package. A fixed-voice TTS provider is distinct from cloning; a typed decision model is distinct from generic generation. Packages can be available without simultaneous residency.

Reuse existing llama-swap process lifecycle where useful. Prefix capture/restore belongs inside the new runtime/provider and includes both attention and recurrent state. Budget snapshots explicitly, stream disk transfers, bind them to model/tokenizer/template/graph/precision identity, and wait for device work before freeing state. Existing Gufo flags do not implement this automatically in the new backend.

## Unknowns and proposed defaults

- Keep the extension concept coherent at one pinned API version, with static/matching-build packages first.
- Qualify the device core using unchanged Garlic instructions before changing model math. Measure memory route, clocks and coherence on actual original/Slim hardware.
- Preserve exact artifact/code/ABI identities and donor notices; Garlic is GPLv3, while other donors and model weights have their own licenses.
- Keep direct and Vulkan execution choices behind a narrow boundary. Select measured correct kernels rather than an API label.
- No runtime, repository, model package or GPU experiment was created/executed by this design note.
