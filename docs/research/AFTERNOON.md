> Historical research snapshot, 27 November 2026. Private operator/harness locators were removed or replaced with portable placeholders. Original technical claims and superseded proposals are retained as research history. Current repository status, package manifests and qualification records take precedence. See [snapshot policy](README.md).

# PS4 afternoon: two full parallel eight-hour workflows

27 November 2026. **Planning and source research only.** No builds, model execution, console commands or deployment were performed. This plan supersedes the earlier serial time allocation.

Architecture and source context: [unified runtime and donor contracts](UNIFIED-RUNTIME.md), [stopped support-session and psX lineage reconciliation](SUPPORT-RECONCILIATION.md). The supplied [psX handoff](psx-lineage.md) adds current platform/Nix packaging sources. Direct Garlic instructions remain the initial control, with specialized Vulkan eligible where measured kernel/host results favor it; both workflows retain the same model and execution-contract goals.

## Two independent results

| Workflow | Machine and starting point | Entire eight-hour objective |
| --- | --- | --- |
| **A. Linux execution runtime** | Slim with headless NixOS; existing Garlic Qwen3.5-9B kernels, packing, graph and state behavior | Replace the Orbis host dependencies, establish correct and fast Linux GPU execution, and serve the existing model over Ethernet |
| **B. Bonsai model adaptation** | Strix Halo 128 GB; existing Garlic kernel/model contracts inside a compute lab or emulator | Implement and validate Bonsai 2.5 PTQ, transforms, state and model graph independently, producing deployable Bonaire kernels and a model package |

A does not wait for Bonsai. B does not wait for the Linux host. They agree on a small execution contract at the start, then exchange artifacts and evidence. The late integration is one result, not a prerequisite for either workstream to make progress.

The product is a hardware-specialized PS4 Linux runtime and model packages, with FastFlowLM as the closer deployment analogy and Gufo as the serving/extension reference. Reuse selected Garlic GCN compute work; bypass its UI, app shell, Orbis wrappers and native server. Keep the complete model roster and a repeatable contribution path.

## Workflow A: perfect the Linux inference execution

Give A the full window. Preserve the known Qwen9B computation while changing its host services.

1. Pin the working kernel bundle, model/packing, compiler, tokenizer, graph/cache settings and baseline. Inventory the actual Slim firmware/boot handoff, kernel, compute rings, memory and clocks. Keep the installation session as the owner of disk/reboot/boot-argument changes.
2. Replace Orbis allocation and CPU-pointer-as-GPU-address assumptions with explicit DRM buffer handles, CPU mappings and GPU virtual addresses. Run an unchanged Garlic kernel, then chained updates and repeated submissions. Keep fences, visibility and errors explicit.
3. Establish useful GPU access to Linux memory: compare the same packed GEMV and weight-sized streaming traffic in actual reserved VRAM versus cached/write-combined GTT. Record residency, loading peaks, clocks and thermal behavior. A large successful allocation is not yet a bandwidth result.
4. Run the existing Qwen9B graph under Linux. Compare a non-MTP control first, then its existing MTP path where ready. Preserve native cache/packing choices for that comparison and state them in the results; Bonsai's FP16-KV/FP32-state policy belongs to B's model contract.
5. Spend the remaining window localizing measured host/mapping/submission costs, retaining native shader choices and proving long-context/service behavior. Finish an Ethernet endpoint with readiness, streamed results, cancellation and a clean subsequent request.

The milestones are acceptance gates, not a division of hours with the model track. **A's target is a correct, fast Linux Qwen9B runtime.** It need not implement Bonsai.

The inspected source already supplies Linux firmware loading, compute queues, GPUVM and fences. Garlic's raw Qwen bundle is a concrete same-byte control: 130 spill-free kernels, six user SGPRs with kernarg at SGPR4, entries aligned to 256 bytes. Native-equivalent speed still needs evidence about dispatch state, mapping, coherence and clocks. [Track A handoff](PARALLEL-LINUX.md), [Orbis dependency audit](ORBIS-DEPENDENCIES.md).

## Workflow B: optimize the Bonsai model in the Garlic world

Give B the full window too. Keep the existing kernel/layer/dispatch conventions while developing the new model integration against the published references.

1. Freeze the exact PTQ artifact, signs, graph, FP16 K/V, FP32 recurrent/convolution state and full vocabulary. Establish the lab with one known Garlic kernel and an independent numerical reference.
2. Implement direct PTQ group-128 decoding and packed projections. Add signed normalized block-1024 FWHT, inverse embedding lookup and compatible shared transforms. Retain one packed model representation.
3. Integrate the published PTQ QKV/Z projections and separate unrotated F32 alpha/beta gates. Handle 48-row projection tails; preserve the canonical normalization and grouped-state contract.
4. Adapt attention to six query heads per KV head, including softmax metadata and reductions; preserve F16 K and V. Assemble recurrent and attention layers, then the 64-layer graph and explicit state/cache ownership.
5. Validate operators, layer intermediates, logits, continuation and state frontier against the exact-artifact teacher. Profile the model work in the lab to identify redundant reads/transforms/layout changes. Compile the target Bonaire bundle and record resource/ABI checks throughout.
6. Emit the Bonsai model package, fixtures, allocation ledger and deployable kernels against the shared host contract. Integrate with A when its host is ready, without making that availability a dependency for B's preceding work.

These are repeatable integration tasks. The PTQ decoder, FWHT, gate projections, attention schedule and state fixtures become reusable coverage for subsequent models.

**B's target is a validated Bonsai integration and PS4-target artifacts.** A real Slim run is the final target-specific check, not something a Strix result can claim to have passed. [Model/operator change map](BONSAI-REPO-CONTRACT.md).

## What the Strix “emulator” means

The existing shadPS4 emulator can translate GCN compute into host Vulkan, and an open guest-test project supplies compute loading, Garlic-memory buffers, raw PM4 helpers and PASS/FAIL readback. This is a genuine route to testing original kernel binaries on Strix, subject to a short compatibility proof. It is different from simply asking RDNA hardware to execute Bonaire instructions natively.

Known lab integration work includes the shader metadata envelope and original kernel addressing conventions. The emulator has extra-direct-memory configuration for a development lab; the lab should not inherit the old Orbis application arena. Keep a separate **PS4 Linux logical allocation ledger** even if emulator backing is more generous.

Timebox the first actual-kernel probe. If substantial emulator/recompiler development is needed, use a Garlic-compatible source-level compute lab on Strix: the same packing, operation, state and argument contracts, with a gfx1151 execution backend and independent CPU/Prism checks. Keep compiling the deployable Bonaire source in parallel. This validates model semantics, not the raw GFX7 execution or its speed. Neither path justifies writing a new emulator during the model session.

The important boundary is executable evidence: distinguish a kernel compiled, a kernel executed in the lab, a model numerically validated there, and a model executed on the PS4. The [open compute guest tests](https://github.com/kaaburgh/shadps4-open-test) are the source-backed starting point. The [Strix lab handoff](STRIX-LAB.md) records exact source pins, the first-hour probe, backend contracts and unresolved cases.

## Agree once on the shared contract

- Buffers have symbolic identity, size, dtype/layout and ownership. CPU pointers and GPU virtual addresses are separate; fixtures use buffer ID plus offset, never one machine's pointer.
- Kernel packages declare instruction target, code hash, compiler/features, argument positions/sizes/alignment, workgroup shape, SGPR/VGPR/LDS/scratch requirements and completion/visibility semantics.
- Model packages declare tensor roles/codecs, transforms, graph/state geometry, committed-token frontier, reset/continue/branch behavior, artifact identity and numerical fixtures.
- Evidence names the runtime/lab backend, model/code/kernel hashes, exact input and output, tolerances, memory peak and timed scope.

Reuse the existing descriptor/dispatch format where it is sufficient. New Bonsai kernels add entries to that contract; they do not require B to wait for A or a new plugin framework.

## Keep speech on the roster

Garlic's existing baseline is **Parakeet STT plus Chatterbox TTS**. Retain these alongside Qwen3-ASR/TTS 0.6B/1.7B and the relevant LFM audio models. Shared PCM/resampling/network/service machinery is useful; each model supplies its own frontend, graph and codec.

Prepare matching recordings/texts and model recipes without taking time away from A or B's full-window objectives. On the established Linux runtime, compare recognition WER/CER, names/numbers/noise/silence/languages; for speech generation compare intelligibility, prosody, speaker similarity, complete tails, first playable audio, sustained RTF and peak memory. Keep voice cloning and fixed-voice modes distinct. Newer-model quality is a hypothesis to measure on the chosen public artifact.

All models remain integration targets; availability is qualified per model and capability. Roster does not mean simultaneous residency. [Existing speech size/speed arithmetic](SPEECH-THROUGHPUT.md), [current audio roster, exact artifacts and comparison fixtures](AUDIO-ROSTER.md).

## Repository and supervision

Own the Linux execution core, PS4 kernel/driver integration where required, offline kernel compiler/descriptor checks, Nix packages/modules, per-model operators/recipes/fixtures and measured capability cards. Keep donor versions/notices/licenses; Garlic is GPLv3. FastFlowLM's same-weights Flash releases and Strixflerp's provenance/recipe/parity gates are useful packaging and contribution precedents.

Maintain separate short progress records for A and B: source/artifact hashes, last passing case, active experiment, current evidence, next command and rollback point. The supervisor reads both after compaction and checks the common contract before integration. This is a handoff convention, not another orchestration service. Use separate scratch worktrees under /tmp and push working branches at stopping points.

## Unknowns and proposed defaults

- **A:** no identified active-Orbis requirement inside the kernels; actual fast mappings, clocks, state and coherence need hardware tests. Keep the known kernel/compiler conditions as the initial control.
- **B:** use an existing emulator only after a bounded real-kernel proof; a source-compatible lab remains an independent model-development route. Lab timing is not PS4 throughput.
- **Bonsai:** published PTQ/full vocabulary, FP16 KV, FP32 state and at least 16K total text capacity remain fixed. The custom runtime need not allocate reference-engine full-matrix expansions or unconstrained snapshots.
- **Afternoon outcome:** A aims at Linux Qwen9B execution/service; B aims at validated Bonsai semantics and target kernels. End-of-window joint Bonsai execution depends on both results, while neither workflow's earlier progress does.
- **Fleet and installation:** incoming Slim is the prototype; both permanent originals require their own hardware qualification. Boot/disk/recovery belongs to the parallel installation owner.
- **Execution rules:** no work performed in this scoping turn. Later heavy builds/reference runs go to Strix with the required disk check; runtime-sensitive experiments use runtime-test on their actual host and preserve failures.
