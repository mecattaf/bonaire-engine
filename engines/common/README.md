# Common hardware execution boundary

The family engine emits statically bound calls. The common layer packs their typed arguments, resolves buffer IDs plus offsets to GPU VAs, records traces, and uses the existing Bonaire device runtime. It does not select providers or interpret a universal numerical graph.

`engine.h` separates actual pointers (`p`) from unsigned 64-bit scalars (`q`). Garlic's original argument strings used `p` for both. The distinction matters for the attention cache's scalar split offset: rebasing that value as a GPU pointer would corrupt the cache.

Trace headers pin source, bundle, text and descriptor identities. Dispatch records carry the full numerical interface, a kernel key containing entry/resource facts, layer, position, position count, geometry, typed arguments and the dependency barrier. They contain symbolic buffer bindings rather than machine pointers. Actual EOP profiling is a separate observer; a recording trace supplies no GPU timing.

Ordinary BO bindings and contiguous GPU VA span bindings share this boundary. A span is backed by ordinary BOs, each within the device's size limit. Full mapped coverage and every physical backing BO must be in the submission resource list. A span cannot be released while its children or their fences remain live.

`load.h` streams a pinned file through one bounded cached staging buffer into already allocated BOs. The whole-file hash includes CPU-only file regions without making them resident. Per-BO SHA256 and `mix-sum32-xor32-v1` receipts are produced before optional GPU verification. A host load without the verification callback never claims GPU visibility. CPU writes refuse BOs retained by GPU work.

`visibility.h` supplies that callback without the diagnostic CLI. Create its context before weight reads, then pass `bne_visibility_verify` and the context to `bne_load_fd` or the family package loader. It checks the fixed diagnostic bundle and kernel resource facts, submits the unchanged 64-group checksum through the common cost/policy/fence adapter, and compares all GPU partials against the pinned load receipt. Receipts bind the piece SHA, placement, kernel bundle and cost profile. Its three scratch BOs consume exactly 12,288 bytes; a bounded 64KiB auxiliary reservation covers scratch, transient IB, bundle and context within the control's existing 8MiB runtime reserve. A missing cost profile refuses creation. Mock executions always remain unsupported, including coincidental checksum matches. An accepted timeout retains the source and scratch until explicit retirement proves fence completion; retirement never establishes visibility or clears poison.

The executor honors the governor's prefill cap and level-2 idle gap, then checks policy again. The device still independently checks the fresh lease before every submission. Failure after a device transition poisons the session; there is no hidden rewind or automatic device restart.

`stream.h` preserves dispatch order while draining before the qualified cost cap, kernarg arena or command-buffer limit is reached. Its owner supplies a hash-identified profile with positive per-call and submission-overhead upper bounds. Missing costs and individual calls exceeding the cap are refused. A plan-only walk validates the same ABI, resources, geometry and limits without writing BOs. Real drains wait before reusing command or argument storage; intermediate submissions complete zero output tokens. The model owns the distinction between a partly executed state transition and a completed batch. Synthetic profiles in host tests exercise this machinery and provide no hardware calibration.

Session snapshots here are identity/frontier guards only. A model engine must copy its actual state bytes, establish fence completion, and then apply those metadata guards. The model owns state layout and bytes; the standalone appliance supplies bounded cache/admission policy. Gufo is a reference for selected ideas, with no required host or API dependency.

## Unknowns and proposed defaults

The current evidence is CPU mock and recording evidence on Strix. PS4 execution, GPU visibility, clocks, reset recovery and performance remain console gates. Model packages choose their own precision and state interpretation; the control's TQ/int8 policy is not inherited by published Bonsai or Ornith packages.
