# Qwen3.5 family and the Garlic control

The original PS4 Linux control has a measured non-MTP trial at 24.780024 tok/s.
The new native MTP implementation is source/host-verified and explicitly
unqualified on the console. See the [overnight findings](../../docs/operations/overnight-mtp-27b-2026-12-05.md)
for its exact 16K layout, draft/verify/commit/carry proof and remaining gates.

The first C recipe is the unchanged Garlic Qwen3.5-9B control. Its source donor is upstream `e8263d9cea086297d826092b668d5c86a89a793a`. The production implementation re-expresses its decode, batched prefill, SWAR selection and recurrent-state copy schedule as calls over `engines/common`. The recording oracle compiles thirteen named, unchanged scheduling functions, including `engine_run`, against dispatch and submission stubs; it does not retain the Orbis allocator, application or server.

The canonical PKRN bundle has 130 kernels. The scalar control recipe has 70 symbolic slots, of which four optional q3/w16 slots are absent from that bundle. Those providers are refused. Q4/w16 coverage uses a valid per-shape recipe while q3 retains supported variants. `generate_control_manifest.py` generates the C resource/schema/interface facts from the canonical sidecar. The loader checks the exact sidecar hash and every selected PKRN record before use.

The initial recording-only experiment compared 122,563 dispatches across 173 synthetic cases, but supplied names for absent optional kernels. It is superseded as package-availability evidence by the canonical-metadata-aware suite. It never established numerical, GPU or console parity. Non-TQ admission is also restricted to its supported context cap; a raw source function accepting a larger position does not qualify a cache allocation.

The separate MTP scheduler selects eight additional kernels from those same
130 canonical facts; it does not recompile or modify their arithmetic. Its
588-byte PMTP metadata index describes 12 tensors and the draft table. The
full MTP allocation and both GPU weight-checksum requirements are explicit.

The PMQ5 index has 308 records. The control's 248,070 sampled rows map to token IDs through the final record; its head is padded to 248,192 rows. That head exceeds one BO's size limit, so the loader preserves its unchanged dispatch through a contiguous GPU VA span backed by smaller BOs. CPU embeddings remain in the pinned file with the donor's row cache and exact control decoder. Published full-head models do not inherit that row map or decoder.

The allocation plan distinguishes system/GTT, VRAM and host budgets. Linux MemTotal already excludes the carveout, so VRAM is accounted separately. Only accessed TQ planes are physically allocated; the unused Orbis voice-lending reservation is omitted while accessed offsets and split values stay identical. The cap is immutable for a loaded package. Every model destination exists before weights are read. Plan results remain provisional until unit memory and placement qualification.

Readiness requires the whole-file weight hash, per-BO GPU checksums, the recorded Orbis SWAR choices, and an exact Orbis RoPE input hash or imported table. CPU `pow`/`cos`/`sin` implementations are not assumed to round identically across Orbis and Linux. The package identity includes weights, bundle, sidecar, graph, RoPE, precision and tuning. The mock backend cannot execute inference.

The Orbis tuning export remains the source fixture. `tuning.py` converts its exact, hash-pinned JSON to a bounded little-endian BTUN record for the C loader. Both the source JSON SHA and BTUN SHA are required during import and become part of the package identity. Duplicate fields/shapes, unavailable providers, malformed geometry and oversized records are refused. The converter preserves SWAR and MM choices; this control recipe refuses nonempty MM tables because its weights use the SWAR path. Manual tuning arrays are available for recording experiments but cannot establish readiness. The fixture under `tests/fixtures/` is synthetic and establishes parser behavior only.

The package exposes the single-token path and a raw-token prompt wrapper. Prompt policy preserves the donor's scalar path for fewer than four tokens, then first-eight/prefill-row batches with alternating staging halves and sampling only the final input. A hash-identified calibrated cost profile is mandatory for prompt execution. The common stream adds bounded submission drains between unchanged dispatches; each original batch commits its state only after all its fences complete. A failure after a partial batch poisons state. Full native request traces, including the eight-token/32-token boundaries, are compared against unchanged donor `engine_run` in the host oracle. A full per-kernel prompt-stream cost profile has not been collected, and this qualified prompt wrapper has not executed inference. The separate Linux trial has measured checksum costs and actual scalar inference evidence. Native MTP replay/commit lives in `spec.c` and the explicit Linux-trial package/CLI. The qualified prompt wrapper refuses MTP until its own head tuning, numerical replay and carry proof exists; ordinary state-copy support does not establish that qualification. No complete serving API or console-ready control drop is claimed from these libraries.

## Unknowns and proposed defaults

All PS4 gates remain open until operator evidence. The full control package needs extracted original weights, golden input fixtures and tuning, the qualified device path and matched Orbis/Linux traces. Published Bonsai/Ornith descriptors and conventions are separate inputs: they keep full vocabulary, FP16 KV, FP32 state and the context floor from the handoff. They cannot pass through the control recipe by changing its name.
