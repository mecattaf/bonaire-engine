# Qwen3.5 family and the Garlic control

The first C recipe is the unchanged Garlic Qwen3.5-9B control. Its source donor is upstream `e8263d9cea086297d826092b668d5c86a89a793a`. The production implementation re-expresses its decode, batched prefill, SWAR selection and recurrent-state copy schedule as calls over `engines/common`. The recording oracle compiles twelve named, unchanged scheduling functions against a dispatch stub; it does not retain the Orbis allocator, application or server.

The canonical PKRN bundle has 130 kernels. The control recipe has 70 symbolic slots, of which four optional q3/w16 slots are absent from that bundle. Those providers are refused. Q4/w16 coverage uses a valid per-shape recipe while q3 retains supported variants. `generate_control_manifest.py` generates the C resource/schema/interface facts from the canonical sidecar. The loader checks the exact sidecar hash and every selected PKRN record before use.

The initial recording-only experiment compared 122,563 dispatches across 173 synthetic cases, but supplied names for absent optional kernels. It is superseded as package-availability evidence by the canonical-metadata-aware suite. It never established numerical, GPU or console parity. Non-TQ admission is also restricted to its supported context cap; a raw source function accepting a larger position does not qualify a cache allocation.

The PMQ5 index has 308 records. The control's 248,070 sampled rows map to token IDs through the final record; its head is padded to 248,192 rows. That head exceeds one BO's size limit, so the loader preserves its unchanged dispatch through a contiguous GPU VA span backed by smaller BOs. CPU embeddings remain in the pinned file with the donor's row cache and exact control decoder. Published full-head models do not inherit that row map or decoder.

The allocation plan distinguishes system/GTT, VRAM and host budgets. Linux MemTotal already excludes the carveout, so VRAM is accounted separately. Only accessed TQ planes are physically allocated; the unused Orbis voice-lending reservation is omitted while accessed offsets and split values stay identical. The cap is immutable for a loaded package. Every model destination exists before weights are read. Plan results remain provisional until unit memory and placement qualification.

Readiness requires the whole-file weight hash, per-BO GPU checksums, the recorded Orbis SWAR choices, and an exact Orbis RoPE input hash or imported table. CPU `pow`/`cos`/`sin` implementations are not assumed to round identically across Orbis and Linux. The package identity includes weights, bundle, sidecar, graph, RoPE, precision and tuning. The mock backend cannot execute inference.

The actual package wrapper currently supports the single-token control path. The low-level batched prefill schedule is implemented and tested separately. Full request batching and submission checkpoints still need the calibrated device cost/qualification path. MTP replay/commit remains explicitly unsupported; state-copy support does not imply MTP support. No complete serving API or console-ready control drop is claimed from these libraries.

## Unknowns and proposed defaults

All PS4 gates remain open until operator evidence. The full control package needs extracted original weights, golden input fixtures and tuning, the qualified device path and matched Orbis/Linux traces. Published Bonsai/Ornith descriptors and conventions are separate inputs: they keep full vocabulary, FP16 KV, FP32 state and the context floor from the handoff. They cannot pass through the control recipe by changing its name.
