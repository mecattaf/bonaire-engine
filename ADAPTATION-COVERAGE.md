# Bonsai adaptation and prepared-package contract

This is the implementation coverage map, reconciled against the final handoff,
the feasibility study's 22-operation map and the donor audits. It is also the
work order for subsequent Codex sessions. It does not assert model readiness.
`STATUS.md` and source-bound receipts record the current passing frontier.

The 27B release card names Qwen3.8-27B. Its pinned GGUF architecture is
`qwen35`: 64 layers, hidden 5120, FFN 17408, 24 query/4 KV attention heads,
16 key/48 value recurrent heads. Garlic's control and Bonsai 9B have different
dimensions and conventions. A shared family identifier does not establish
interchangeable graphs, quantization or state layouts.

The intended distribution is a versioned, ready-to-load **PS4/Bonaire model
package on Hugging Face**, loaded by model-specific engines through the common
runtime.
Prepare graph bindings, kernels, layouts and metadata offline. Preserve the
published model's numerical representation and retain reproducible proofs.
Compilation and offline parity can precede receiving the console. Actual PS4
capacity, visibility, clocks, thermal behavior and end-to-end execution need
operator evidence before a package can be labeled PS4-verified.

## Preserve the model through preparation

Preserve each published tensor's codec and copy existing F32 tensors unchanged.
Official Ornith's Q4_K alpha/beta remain Q4_K. Keep PTQ1_0 trit values, every
scale bit including half subnormals, explicit sign vectors, transform
axis/block/order, full vocabulary,
FP16 K/V and FP32 convolution/recurrent state. Retain one packed resident
weight representation. Reversible tiling and row permutations must round-trip
to the same decoded tensors; record source, imported and packed digests.

Apply signs in the FWHT path while retaining the unsigned normalized input for
alpha/beta. Norm multipliers and negative A are already converted in these
artifacts. Import tiled heads once, respecting metadata that says folded output
columns are already grouped. Preserve original and transformed input views.
The original control keeps its separate Garlic precision/layout contract.

Two proofs are required: preparation preserves the logical tensors, and the
compiled execution preserves reference numerics. The preserved long-state
failure demonstrates why matching weight bits alone is insufficient. Every
new approximation, reduction order, fusion or layout requires its own proof;
a source-compatible function name provides none.

## Where to lift behavior

| Donor | Pin and source anchors | Transfer boundary |
| --- | --- | --- |
| Prism llama.cpp | `43f31f400c66dd44ce52a044119db77c271fed06`; `src/models/qwen35.cpp`, `src/llama-graph.cpp`, `ggml/src/ggml-cpu/ops.cpp`, quant and Vulkan operator sources | Canonical model graph, raw versus transformed inputs, exact codec, ordered transforms, RoPE, state and backend-operation tests. CPU matmul's Q8 activation path is not the sole F32 oracle; use NP64 and the forced-float Vulkan reference where required. |
| Published MLX | `aa432fd0e17612f6684e728d4d3c42b6656bcabb`; published runtime/codec metadata | Independent codec, signs, transform and head-layout checks. Preserve distinctions between its normalization conventions and the chosen Prism contract. |
| Garlic upstream | `e8263d9cea086297d826092b668d5c86a89a793a`; `shaders/{qwen35.cl,attn.h,prefill.h,common.h,spec.h}`, `chat/engine.c` | Bonaire wave64 work organization, register-resident recurrence, bounded attention and native schedule. Re-express the runtime boundary; adapt shapes and numerics explicitly. Canonical control bytes stay unchanged. |
| Gufo | `9faf2a84717aeb80930f9305f675f3c0c8dd3f40`, extension API 0.3; `include/gufo/ext/`, `src/ext/text.hpp`, `src/cache/` | Registry, metadata-only probes, factories, runner lifecycle, resource claims, cache identity, cancellation, streams/completions and serving. Supply DRM implementations below those contracts. |
| FastFlowLM | `c0d6198c38d107b42ab5f2896979ea0e8497dac6`; published runtime/model packaging | Hardware-specialized execution and compatible model packages over published weights. Its device code and model-specific restrictions do not define our model contract. |

Primary planning anchors are the final `handoff-afternoon.md`,
`bonsai-feasibility/00-FEASIBILITY.md` (especially R10),
`04-BONSAI-REFERENCE.md`, `11-EXECUTION-PERFORMANCE.md` sections 4/5/9/10/11,
`BONSAI-REPO-CONTRACT.md`, `BONSAI-ADAPTATION.md`,
`GUFO-PLUGIN-DONOR.md` and `UNIFIED-RUNTIME.md` in the PS4 journal. The final
handoff supersedes older schedules, two-node proposals, 32K suggestions and
older memory margins.

## Coverage and remaining acceptance slices

“Lab” below means Strix CPU or same-source gfx1151 wave64 evidence. It is not
native gfx704 execution evidence. Complete model qualification remains open.

| Seam | Implemented / measured | Required completion |
| --- | --- | --- |
| Published identity, dimensions, 64-layer schedule | Pinned inventories and generated descriptors; tests cover the 64-bit attention mask, ratio 6 and full vocabulary. | Execute the published 64-layer graph. Descriptors alone do not implement it. |
| PTQ codes/scales and lossless packed layout | Complete 9B/27B R1 CPU C/MLX/numpy and repack checks pass; half subnormals are preserved. | Bind verified import and consumption to each assembled package and actual device. |
| Forward/inverse signed FWHT | Ordered implementations and R2 receipts cover actual signs, 9B block 4096 and 27B block 1024 with widths 5120/6144/17408. | Production transform reuse must key on input identity/frontier, signs, axis and block. |
| Original versus transformed projection input / R10 | Separate F32 gates; actual 27B proof covers all 48 recurrent layers, 576 CPU cases and 36 GPU cases. All 1920 required wrong-basis/refold controls are detected; compensated-fold identities are bit-exact. | Bind this gate-only proof into assembled-model conventions; it does not establish full-block or full-model execution. |
| Norm multipliers, negative A and head import | Exact F32 copying; reversible tiled-to-grouped row maps; double permutation of already-folded `ssm_out` is rejected. | Bind the complete model-specific convention/import proof to B4. |
| Embedding gather, inverse transform and row cache | Inverse FWHT exists; the control has its original CPU embedding cache. | Published PTQ embedding gather/cache and qualified streaming recipe. Existing published recipes refuse unqualified streaming. |
| Full head and sampling | Descriptors retain all 248320 rows; generic PTQ GEMV and control sampler exist. | Published full-head execution, logits/top-k proof and sampler binding. Preserve full row identity and packed head. |
| PTQ arithmetic/telescoped/LUT GEMV | Native builds and lab synthetic/real-9B R3 checks pass for `ta_mv`, `ta2_mv`, `tb_mv`. | Actual 27B shapes, multi-vector coverage and PS4 cost qualification. |
| LUT accumulation and arithmetic/LUT hybrid | One exact `t1p` representation supports the prototypes; assembly counts are recorded. | K-range accumulation, incremental table build and a measured hybrid row selector. Counts do not prove throughput. |
| Batched FP32 PTQ GEMM | Single-vector primitives exist. | Bounded prefill/verify path at N=1..4 and relevant microbatch sizes; reject scratch-spilling variants. |
| Four-tap convolution and history | Primitive 32/48-value-head fixtures and actual 9B block coverage. | Scalar versus chunked published-prefill history/frontier equality. |
| Canonical L2 and gated recurrence | Near-zero fixtures and adapted register-resident recurrence; preserve `1/max(sqrt(sum),eps)`. | Keep model-specific raw/activated gate semantics; test trained slow-decay heads. |
| FP32 recurrent state and long drift | Stable-math native rebuild and same-source lab pass 32/48-head primitive cases. Formal actual-9B block endpoints pass 1/64/16384 under criterion `775b886b`: state NMSE 4.10e-13 stays below the unchanged 1e-12 limit. The original failure and failed first candidate remain preserved. | Actual 27B block and complete graph. Never relax a frozen threshold to promote a result. |
| Q/gate views, head norm, RoPE, FP16 cache | Explicit deinterleave; source-pinned C text-RoPE oracle; exact store/frontier fixtures; actual 9B full-history fixture writes all 16384 cache positions and passes checkpoint output NMSE checks. | Actual 27B block. Half-bit differences are reported separately; no cache bit-identity claim. Text-only RoPE proof does not qualify multimodal positioning. |
| Ratio-4/6 blocked attention and merge | All-head lab tests cover tails, subnormal KV and lengths through 16384. Ratio 6 shares each KV read across all six query heads. | Actual-weight ratio-6 full block, native resource/performance proof and whole-model use. |
| RMSNorm, sigmoid gate, SwiGLU, residuals | Native primitives and actual 9B full-block composition. | All-layer integration, full logits and graph-equivalent fusion proofs. |
| Named tensor roles and graph execution | Typed interfaces, descriptors, provider-bound recipes and blocked package plans exist. | The executable C family path currently implements the Garlic control; published Bonsai/Ornith graphs remain to implement. |
| One-pass/chunked prompt execution | Control donor batching has host recording parity; bounded common stream drains preserve dispatch order. | Numerical Bonsai chunk equivalence, complete 16K frontier, reset/restore and next-logit equality. |
| MTP graph, primal draft basis and shared head | Published descriptors keep MTP off; Orbis observes the original control's MTP. | Qualified Q4_0 27B/Q8_0 9B draft kernels, inverse embedding, draft graph and shared transformed trunk head. |
| Replay/commit and acceptance | Source donor and instrumentation exist. | Linux control/Bonsai draft and sequential committed-state equivalence, rejection rollback and acceptance tests. |
| Hybrid prefix KV and recurrent tails | Session identity/frontier guards and control copy scheduling exist. | Physical ownership, guarded sharing or bounded copies, snapshots, divergent branches and cancel-one/continue-other tests. |
| Single weight copy and physical lifetime ledger | Bounded loader, VA spans, placement-aware ledger, source hashes and reusable GPU visibility adapter exist; host failure tests pass. | Actual PS4 high-water load/prefill/decode/restore measurements. Separate recipes account for embeddings, snapshots and MTP. |
| Profiling and fusion | Cost records, Orbis EOP observer, raw clock candidates and streaming profile harness exist. | Qualified PS4 costs; load/math/setup decomposition; fused norm/sign/FWHT/table setup, residual epilogues, batched-query attention and larger recurrence partition where measured. |
| Complete package compatibility | PKRN ABI/resources, numeric interfaces, compiler/source hashes, `BNR-MODEL-IDX-1`, ledger and payload manifest exist. | Tokenizer/template, all providers and convention/layer/logit proofs before runnable B4 assembly. Current recipes are blocked. |
| Gufo probe, factory and capabilities | Exact API 0.3 donor inspected; C runtime supplies device/model machinery. | Implement a metadata-only probe, deterministic factory/registration, accurate capability limits and static HIP-off integration. |
| Gufo runner and sampling frontier | Control raw-token prompt/decode functions exist. | Separate Prefill/SelectNext/Advance and expose logits/frontier/reset/slot state. Current internal sampling cannot silently implement that contract. |
| Gufo cache streams, completions and cancellation | Common fences retain possibly-live resources; partial transitions poison state. | Failed-slot latch and completion quarantine/drain. Gufo completion failure requires all buffer access settled; a possibly-live timeout cannot authorize recycling. Start with synchronous cache copies after completed inference fences. |
| Gufo resource claims, switching and modalities | Device ledger and explicit load/fence ownership provide lower-layer pieces. | Runner claims/plans, Idle/PollDevice/health, drain-fence-unload-load switching, HIP-free error/audio paths, tokenizer/template identity and separate roster qualification. |
| Hugging Face release | Exact layout/kernel/descriptor/receipt groundwork exists. | Complete payload, source/licenses, model card, runtime ABI, declared capabilities, immutable hashes and explicit candidate versus PS4-verified status. No model package has been uploaded. |

The three optimization apertures from the study remain explicit: the exact
PTQ LUT/hybrid family, profile-guided small-kernel fusion, and memory/state
discipline including embedding streaming, prefix reuse and replay/commit.
Each follows correctness and resource proof. The original control stays the
Orbis/Linux comparison floor while published packages use their own contracts.

The Gufo source audit identifies specific integration requirements, beyond a
C++ wrapper. Its broad Qwen probe is not proof of Bonsai codec/basis support;
the provider must match the exact package conventions and test PTQ's
unknown-sized tensor path explicitly, using `accepts_unsized_tensors` and its
own reserved-byte decoding where needed. Selection takes the first matching
probe. Select the static extension set and
unique provider IDs so a broad existing probe cannot select the wrong runner.
Start with one serial execution slot: creating one current opaque package per
slot would duplicate its packed weights, state and workspaces.

Keep a sampled pending token separate from retained logits and the committed
frontier. Add tokenizer/template and component-layout versions to package
identity. Complete cache capture includes logits/frontier, attention rows,
convolution and recurrent state; the existing metadata snapshot and recurrent
copy schedule do not implement that physical snapshot. A command-buffer drain
does not establish a Gufo yield/checkpoint boundary.

Initially override Gufo's default-true `prefix_reuse` to false. Advertise
partial-prefill retention, rollback, in-pass checkpointing, vision, multi-token
and batched decode as unavailable until their actual runner paths are proved.
Start with serial width-one plans, `max_layer_groups=1`,
`max_yield_decode_width=1` and nonzero scheduling pass-token bounds. Override
`PollDevice` and `DeviceUsable` using DRM poison/reset/fence/lease state: the
HIP-off default probe and base runner cannot establish that health. Bind every
stream borrower before overwrite/unload and explicitly bound prepared backing
and host-cache budgets; the donor's automatic 2GiB/32GiB defaults do not fit
this appliance. Use `ENGINE_ENABLE_HIP=OFF`, `serving.hip=false` and matching
API-0.3 source/toolchain static registration.

Switch or release a model only after confirmed completion. A timeout leaves
storage quarantined; Gufo completion destruction and move assignment must
settle all buffer access as well as explicit `Wait`.

## Implementation method for each seam

1. Pin the model, donor revision, exact source function and license. Record
   actual tensor roles/shapes/types and the convention that changes from the
   control. Resolve conflicting donor semantics before changing code.
2. Commit an independent oracle and acceptance criterion before the formal
   run. Use exact code/scale/round-trip checks for preparation, ordered-FWHT
   checks, FP32/NP64 operator checks and model-specific state/logit checks.
   Include a negative control that detects the known wrong adaptation.
3. Adapt the smallest operator/graph slice behind the existing runtime
   boundary. Compile offline with pinned Clang for gfx704; reject FLAT,
   ds128, scratch and ABI/resource mismatches. Retain one packed weight copy.
4. Validate on Strix with ordinary compiled HIP gfx1151 wave64 for source
   correctness and CPU mocks for lifecycle/PM4 bytes. Bind every active source,
   compiler, module, descriptor, inventory and prerequisite receipt to the
   criterion snapshot. Do not submit hand-built PM4 to Strix.
5. Compose actual-weight blocks and check state/cache frontiers at 1/64/16384.
   External-input fixtures may compute output only at declared checkpoints
   after prefix equivalence proves that omitted outputs cannot feed persistent
   state; record that scope explicitly. This is not whole-model generation.
6. Integrate the complete family graph, embedding/head/sampler and tokenizer
   template. Check full logits, greedy IDs, chunk equivalence, continuation,
   reset/restore and cancellation. Failed or absent gates block assembly.
7. Package reproducibly, then qualify the operator's PS4 gates and matched
   Orbis/Linux control. Measure the actual physical peak and per-call costs
   before choosing hybrid schedules or fusion. Record rollback points.

Agent work should split by a concrete slice with exclusive source ownership,
an independent reviewer and a common fixture/ABI. Source/build/lab/console
states remain distinct. Preserve failures unchanged, append execution bindings,
and commit/bundle at stopping points. No project CLI is used.

The next implementation sequence is concrete:

| Slice | Prerequisite | Reviewable completion |
| --- | --- | --- |
| Published input/head path | R1/R2 and convention import | PTQ embedding gather with inverse FWHT; full 248320-row logits/head; exact tokenizer/template; greedy sampling compared with the same packed reference. |
| Executable published graph | Passing block/state slices and input/head path | Named tensor binding and a complete 9B decode graph first; then actual 27B blocks and the 64-layer graph. Preserve original/transformed views and FP16/FP32 state contracts. |
| Bounded prefill and state ownership | Correct single-sequence decode | FP32 batched PTQ path, scalar/chunk equivalence, committed frontier, physical reset/restore, then guarded prefix sharing and cancellation. |
| Gufo provider | Retained-logit/frontier/slot APIs and explicit health | Static HIP-off metadata probe/factory; serial runner; separate selection/advance; bounded claims and synchronous completed-fence cache operations. Enable each extra capability only after its proof. |
| Prepared model release | Complete providers, graph/conventions/logits and packaging identities | Reproducible candidate payload, model card and licenses; PS4 operator qualification promotes its evidence state. |

Operator platform work can proceed independently using the immutable preview.
Measured-cost optimization follows passing inference. Optional MTP and speech
retain their own recipes and qualification gates.

## Prepared Hugging Face artifact

The release payload should contain `weights.bin`, versioned `model.idx`,
compiled `kernels.bin` and resource manifest, tokenizer **and chat template**,
model conventions/graph bindings, runtime ABI/version pin, memory ledger,
fixtures and source-bound receipts, per-file hashes, model card, model/kernel
licenses and corresponding-source references. Runtime loading verifies these
identities and performs no compilation, graph discovery or quantization.

Publish a candidate only with explicit unverified capabilities. A PS4-verified
release requires matching unit/context/clock/precision evidence and actual
inference gates. A model card must state the supported unit family, context,
prefill/decode paths, cache/MTP capabilities and measured limitations. Disabled
features fail explicitly. The declared floor remains 16K, with FP16 KV and
FP32 state; 24K needs its own fit proof. Every model runs whole on one console.

This packaging direction matches FastFlowLM's explanation of optimized
execution over existing weights in its
[v1.0.6 release](https://github.com/ROCm/FastFlowLM/releases/tag/v1.0.6).
It does not authorize copying its device binaries or changing the model's
precision/continuation contract.

## Unknowns and proposed defaults

No PS4 has been contacted. Whole-model published inference, Gufo integration
and Hugging Face publication remain open. GitHub repo ownership/visibility is
D1; source is preserved as journal Git bundles. Hugging Face namespace and
visibility must be selected when a concrete release candidate is reviewable.
Boot D2 and per-unit qualification remain operator work. Current code and
receipts, rather than a planned row in this map, determine readiness.
