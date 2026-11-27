> Historical research snapshot, 27 November 2026. Private operator/harness locators were removed or replaced with portable placeholders. Original technical claims and superseded proposals are retained as research history. Current repository status, package manifests and qualification records take precedence. See [snapshot policy](README.md).

# Building bespoke NixOS PS4 inference appliances: the engineering method

Research snapshot: 27 November 2026. This is the method extracted from Garlic's Qwen3.5 and Parakeet implementations, Fanom's Maple engine, Prism's current low-bit runtime, and Gufo/FastFlow's qualification and serving work. It targets Tom's two original 500 GB PS4s, with a friend's Slim used to establish the reproducible prototype. Inference runs under fully headless NixOS; Ethernet connects each console through the BE550 to the existing NixOS gateway. The original Orbis installation may remain on disk for the exploit/kexec boot handoff. It is inactive during Linux inference.

The Bonsai baseline is the published Bonsai 2.5 PTQ1_0 artifact, FP16 K/V and FP32 recurrent state. **No further weight or cache quantization is part of this method.** Garlic's older numerical choices are evidence of what its author did, not permission to apply those choices to Bonsai.

Evidence terms: **SOURCE-DERIVED** means inspected source, artifact metadata or explicit arithmetic. **REPORTED** means an author or tester's result. **INFERRED** means an engineering conclusion to qualify. No builds, runtime tests, console access, GPU experiments or deployments were performed here.

## The transferable result

The 80/20 priorities are three concrete changes: expose the full shared GDDR5 and load one packed copy; execute the existing PTQ/Hadamard graph and optimize its measured dominant kernels; then reuse exact prefixes for fanout/concurrency. Preserve the existing Garlic 16K total context as a floor. Smaller diagnostic cases establish parity and do not redefine the appliance's target.

The useful achievement in Garlic is the process: identify the exact model computation, preserve a trustworthy reference, choose a physical memory layout, implement only the operators needed, validate each transformation, then spend optimization effort on measured costs. Its four-and-a-half-gigabyte Orbis arena explains the original compromises. That arena is not the capacity target for a NixOS appliance using the physical GDDR5.

The Bonsai route selectively adapts **both published MLX and Prism llama.cpp implementations** into a PS4-specialized Garlic-lineage execution path. MLX provides codec, shared-transform, embedding and grouped-state references; Prism at `43f31f400c66dd44ce52a044119db77c271fed06` supplies the exact PTQ/F32 graph, Vulkan execution and memory ownership. Integrate adapted Garlic wave64 tiling, packed PTQ, signed/inverse Hadamard, ratio-six attention and 48-value-head recurrence behind the Linux host where useful. Keep Prism as a numerical control and bringup substrate while performing that adaptation. An independent Linux Garlic host additionally requires buffer allocation, GPUVM, submission, fences and cache visibility. [Detailed reference-to-kernel and parity map](BONSAI-ADAPTATION.md), [Prism graph input transform](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/src/llama-graph.cpp#L1684), [PTQ pipelines](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/ggml/src/ggml-vulkan/ggml-vulkan.cpp#L2195).

## What the working baselines establish

| Baseline | Established contribution | What transfers |
|---|---|---|
| Garlic Qwen3.5-9B | REPORTED 31-39 generated tokens/s, up to 43 on code; inspected custom mixed-Q3/Q4 matrices, recurrent graph, prompt batching, low-bit KV and MTP | How to specialize an engine around real shapes and weight traffic; how to keep draft, main graph and state commits consistent |
| Garlic Parakeet TDT v3 | Inspected complete feature extraction, convolution/Conformer encoder and prediction/joint decoding, with about 338.9 MiB converted weights | Stage-by-stage audio reference, compact weight placement and temporal workspace reuse; not merely another text transformer |
| Fanom Maple 20B-A1B | REPORTED about 104 decode tokens/s initially, about 80 at 14K; roughly 200 prompt tokens/s initially | Ternary decode kernels, expert grouping, tile-interleaved layout, separate embedding-row I/O, output-head optimization and exact-prefix reuse |
| Prism Bonsai 2.5 PTQ1_0 | Inspected low-bit codec plus signed/normalized Hadamard and grouped-GDN graph in one current revision | Existing numerical implementation to port and optimize; it is not plain Maple TQ1_0 with different dimensions |
| Gufo and FastFlow | Inspected independent teachers, fixed gates, continuation contracts, scheduler/cache measurements | How to prove equivalence and service behavior without mistaking a working HTTP facade for correct inference |

The first three are console-engine evidence. They do not establish the speed of an unchanged Bonsai model on PS4 Linux. The later two are runtime/methodology donors, not executable Strix/NPU binaries for Jaguar/GCN. [Garlic source](https://github.com/leonardo-alegria/garlic-llm/tree/e8263d9cea086297d826092b668d5c86a89a793a), [Maple report](https://github.com/leonardo-alegria/garlic-llm/issues/17), [Gufo numerical record](https://github.com/gufo-org/lfm3-gufo-extension/blob/0b04aaccc581e2fae8688aa2e1c674c45edcdb86/docs/d1/QUALITY.md).

## First freeze what “the same model” means

Keep a small model record beside the implementation: checkpoint revision and SHA-256, exact artifact filenames, tokenizer/template identity, every tensor's name/shape/type/offset/byte count, numerical metadata, graph revision, and the intended precision of live state. This is ordinary evidence, not a new framework.

For Bonsai this record must include PTQ type 143, block 128 layout, all sign vectors, Hadamard transform/block/axis metadata, `prism.hadamard.gdn_v_grouped`, layer pattern, GQA dimensions, embedding/output tying and the complete output vocabulary. Inspect these values from the actual artifact rather than reconstructing them from the product name.

**SOURCE-DERIVED:** PTQ1_0 packs 128 weights into 28 bytes: 24 bytes of low trits, two high-trit bytes and an FP16 scale. The scale is last. Maple's TQ1_0 uses a different 256-weight/54-byte block. A decoder that assumes the other order can produce finite, plausible-looking numbers while reading the wrong model. [Current PTQ declaration](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/ggml/src/ggml-vulkan/vulkan-shaders/types.glsl#L214).

The reference should execute the **same packed weights**, dequantized into a clear CPU/FP32 implementation, before comparing a new GPU backend. Comparing against an original full-precision checkpoint mixes conversion error with runtime error. Keep a second original-model comparison only when evaluating the published quantization's quality. Gufo's independent d1 teacher follows this separation: original model classes and preprocessing, but exactly the served GGUF weights. [Independent teacher method](https://github.com/gufo-org/lfm3-gufo-extension/blob/0b04aaccc581e2fae8688aa2e1c674c45edcdb86/docs/d1/QUALITY.md#packed-sets-and-boxes).

## The actual Qwen mixed-precision conversion chain

The executable defaults matter more than the converter's opening docstring. At upstream `e8263d9`, the chain is:

1. `pc/modal_qwen35_9b.py` loads the original BF16 checkpoint, folds the model's RMS convention into `1 + weight`, stores `A = -exp(A_log)`, and rearranges/concatenates projection tensors into the engine's graph order.
2. That script writes every MLP gate/up pair as `q3i`, using `pc/q3.py`: three-bit codes plus one FP16 scale per 32 weights, or 3.5 stored bits/weight. Other large matrices, including the untied output head, use `q4i`. Input embeddings use the separate `q4row` region outside the GPU-resident prefix. This produces `qwen3.5-9b-mix.bin` and its tensor index.
3. `pc/convert_9b_q4s.py` defaults to `--q3=0-31` and `--gu3=q3s`. It therefore preserves the Q3 values of all 32 gate/up pairs, rearranging them into `q3s`/format 8 for SWAR. It rearranges Q4 matrices into `q4s`/format 6 without changing their nibbles or scales, reorders/pads output rows, preserves disk embedding rows and appends the token-ID map.
4. The optional `--q3=none` route re-fetches original BF16 gate/up matrices and quantizes those to Q4. The introductory docstring describes this all-Q4 variant, but it is not the current executable default. The checked-in model index contains 32 format 8 gate/up tensors, consistent with the mixed default.
5. `--mtp` separately converts the draft head and its 32,768-row embedding table. That is an additional artifact and execution policy, not another name for the main mixed-weight file.

[Initial conversion and numerical folding](https://github.com/leonardo-alegria/garlic-llm/blob/e8263d9cea086297d826092b668d5c86a89a793a/pc/modal_qwen35_9b.py#L74-L125), [actual second-stage defaults](https://github.com/leonardo-alegria/garlic-llm/blob/e8263d9cea086297d826092b668d5c86a89a793a/pc/convert_9b_q4s.py#L215-L263), [Q3 format](https://github.com/leonardo-alegria/garlic-llm/blob/e8263d9cea086297d826092b668d5c86a89a793a/pc/q3.py).

This cleanly separates the numerical conversion from subsequent layout optimization. For Bonsai 2.5, the published PTQ artifact already defines the numerical conversion; the appliance should preserve it and optimize its execution.

## Exactly how Garlic changed the Qwen output head

This audit matters because several source comments say “trimmed head”, while the shipped artifact does not discard most real vocabulary rows.

**SOURCE-DERIVED, static parsing:** `pc/vocab_order.npy` contains 248070 entries, each ID from 0 through 248069 exactly once. The tokenizer contains 248070 IDs. The checked-in model index declares valid output vocabulary 248070 and stores 248192 head rows, padded to a multiple of 128. The input embedding has 248320 rows. The default converter gathers all real IDs in frequency order, pads the head, and appends a row-to-token-ID table. The original 248320-row head versus 248192 stored rows saves just 294912 bytes in this layout, about 0.281 MiB. It is not a hundreds-of-megabytes vocabulary-pruning trick. [Default keep list and gather](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/pc/convert_9b_q4s.py#L215-L254), [row map](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/pc/convert_9b_q4s.py#L272-L290).

The earlier memory ledger's `maxrows=12416` is the maximum row count eligible for a split-K scratch optimization. It excludes larger matrices from that tuning choice. It is not the head's row count. [Scratch cutoff](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine.c#L532-L543).

**Distribution consequence:** Reordering all valid rows and inverting the mapping preserves the valid-token logits/distribution, subject to ordinary arithmetic differences. The 250 model slots beyond the actual tokenizer are excluded; equality to an unmasked 248320-way softmax is therefore not automatic if those unnamed slots carried nonzero probability. The reference contract must say whether those slots are invalid/masked. A custom shorter keep list would be real vocabulary restriction and change the distribution. It is not part of the unchanged Bonsai target.

**MTP is a different reduction.** The shipped MTP index uses 32768 frequency-first candidate rows. That smaller set proposes drafts; the verifier still computes the complete 248070-way target head. On rejection it samples the residual over the full target vocabulary, with zero draft probability outside the candidate subset, and maps accepted row indices back to actual token IDs. Restricting proposal vocabulary does not by itself restrict the target output vocabulary. It does alter acceptance rate and RNG consumption. Same-seed output equality is not the correct sole proof of stochastic speculative equivalence. [Draft subset](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine_spec.inc#L286-L296), [full verification](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine_spec.inc#L446-L453), [residual sampler](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/shaders/spec.h#L388-L423).

## Separate repacking, equivalent arithmetic and changed numerics

| Kind of change | Concrete example | Required proof |
|---|---|---|
| Pure representation change | Interleave 64 rows, pad unused lanes, split an embedding file, reorder rows with an inverse map | Decode old and new representations to identical quantized values and scale bits; verify all IDs/offsets and padding |
| Equivalent operation with new floating reduction | Fused PTQ decode/GEMV, wave64 reduction, signed-FWHT fusion, batched matmul | Fixed numerical gates on operator outputs, intermediate states and model logits; account for rounding without changing the mathematical graph |
| Numerical/model change | New weight/cache precision, F32 router cast to F16, omitted sign vector, different recurrent head order, truncated vocabulary | Identify it explicitly; it is not justified by a speedup and is excluded from the unchanged Bonsai baseline |
| Execution-policy change | Prefix restore, chunk size, concurrent slots, speculative draft | Prove state/frontier equivalence, isolation and cancellation, in addition to output quality |

**Important Maple correction:** Its ternary expert values are preserved when repacking, but the converter explicitly casts each F32 router to F16. Across 24 layers this saves 24 MiB. The raw GGUF-minus-embedding tensor subtotal is 4153.953 MiB; converted GPU weights are approximately 4129.953 MiB plus alignment. The README's broad “nothing re-quantized” wording must not be read as every tensor retaining its original precision. Router casting is an explicit numerical choice in that port. Do not copy it into Bonsai's fixed baseline. [Router cast](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/pc/maple/convert_maple.py#L140-L150).

## Build an exact operator inventory before choosing kernels

For Bonsai, the inventory is the existing Prism Qwen3.5 graph plus the artifact's basis transforms:

- Tokenization/template and embedding-row gather, including inverse transforms for a transformed embedding when metadata requires them.
- Per-layer RMS normalization and affine conventions; all projections consume the correct signed/rotated input.
- Sixteen full-attention layers: query/gate split, Q/K normalization, correct RoPE positions, GQA 24 queries/four KV heads, FP16 cache writes/reads, softmax, output gating and projection.
- Forty-eight recurrent layers: convolution history, gate/decay arithmetic, FP32 DeltaNet update, gated normalization and projection. The grouped-value permutation occurs before the corresponding Hadamard input transform.
- Dense gated FFN, residual connections, final norm and the entire untied output head; sampler policy is recorded separately.

The current graph already performs the grouped permutation, optional sign multiplication, normalized Hadamard and matmul in that order. The signs are not cosmetic. For folded weights, omitting the input transform computes a different function. [Transform ordering](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/src/llama-graph.cpp#L1684-L1721), [recurrent output normalization](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/src/models/qwen35.cpp#L599-L628).

Parakeet's list is different: WAV/PCM normalization, mel/STFT conventions, strided and depthwise convolutions, Conformer blocks, decoder/prediction state, duration/blank decisions and token reconstruction. Its reference script explicitly decomposes those stages and compares against a CPU implementation. Qwen ASR/TTS must likewise inventory their own encoder, codebooks/predictor and codec rather than inherit Parakeet's graph. [Parakeet reference](https://github.com/leonardo-alegria/garlic-llm/blob/e8263d9cea086297d826092b668d5c86a89a793a/pc/parakeet_ref.py).

## Design the Linux memory domains and lifetimes

Under NixOS, static VRAM, GTT-backed CPU-visible memory and ordinary Linux allocations share the same physical 8 GB GDDR5. Their reported capacities are not additive. A small GPU carveout, sufficient TTM backing-page limit and correct RADV shared-heap reporting are the source-supported route to exposing the capacity. Keep kernel/runtime reserves and maximum allocations explicit. The PS4 Linux source report gives the pinned loader/kernel/Mesa evidence; this method does not assume that merely setting an environment variable creates memory.

Use four lifetime classes in the actual allocation trace: immutable packed weights; per-session persistent KV/recurrent state; per-prefill or per-decode scratch; temporary loading/staging. Track physical backing, not just virtual sizes. Avoid a complete CPU checkpoint plus a separate complete GPU copy. Current Prism recognizes integrated GPUs, disables mmap there and uses bounded staging into backend buffers. Its host-pointer import helper exists but `buffer_from_host_ptr` is advertised false; zero-copy mmap is not an established capability. [Current device capabilities](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/ggml/src/ggml-vulkan/ggml-vulkan.cpp#L15638), [loader staging](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/src/llama-model-loader.cpp#L1590).

For the unchanged Bonsai baseline, one sequence at 16K requires about 6879.19 MiB for packed tensor payload, FP16 KV and FP32 recurrent/conv history before the OS and runtime scratch. That is a useful Linux target, not a native-Orbis target. At 32K that subtotal reaches 7903.19 MiB, making lifetime and input-embedding placement critical. Streaming only the unchanged input embedding saves 265.234 MiB; the untied output head is needed across its full vocabulary every decode step and is a different I/O cost. None of these measures changes precision.

Garlic's embedding-row loader is the useful donor: fetch only requested rows and overlap the next prompt batch's row reads with GPU work. A Linux version must preserve packed row boundaries and any required embedding inverse transform. It should keep a bounded row cache rather than let the 500 GB disk be mistaken for usable inference RAM. [Overlapped row fetch](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine.c#L1243-L1269).

## Minimal adaptation of Prism to Linux RADV/GFX7

The minimum candidate implementation is concrete:

1. Package the pinned PS4 loader/kernel/initramfs/Mesa integration in the existing NixOS fleet. Preserve Orbis components needed for kexec; boot NixOS into a display-free multi-user service environment. Kernel command-line settings must reach the externally loaded kernel, not merely a NixOS generation file.
2. Build Prism 43f31 with its Vulkan backend and an explicit Jaguar-compatible CPU target. Do not let a build on Strix choose its host's AVX2/FMA/AVX512 code paths. The GPU path uses packed storage and scalar FP32 compute on GFX7; FP16 storage is distinct from native FP16 arithmetic.
3. Verify Vulkan 1.2/16-bit-buffer-storage support and exact device/memory features under the service account. Keep scalar PTQ matvec/matmul and FP32 FWHT available; cooperative matrix and Strix WMMA instructions are not requirements for these paths.
4. Use the existing PTQ 143 loader, signs, grouped-GDN graph and FP16 KV/FP32 state. Use one sequence as the numerical control, a bounded prompt microbatch and no extra speculative backend or prefix-snapshot copies; qualify the existing two-branch shared-prefix path as the concurrency target.
5. Record backend placement for every inventory operation and peak allocation during loading, cold prefill and decode. A silent CPU fallback or full-tensor dequantization can defeat the performance or memory target even when the model loads.
6. Change backend code only for an observed unsupported operation, incorrect feature dispatch, device-limit allocation failure or measured bottleneck. A successful baseline may need no new model engine at all.

The source already has scalar PTQ pipelines and signed-FWHT fusion. A fresh source fetch confirmed the cited pin. [Feature requirements](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/ggml/src/ggml-vulkan/ggml-vulkan.cpp#L4724), [FP32 signed FWHT](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/ggml/src/ggml-vulkan/vulkan-shaders/fwht.comp), [signed fusion selection](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/ggml/src/ggml-vulkan/ggml-vulkan.cpp#L7326).

If that backend leaves a substantial measured gap, transplant Garlic's kernels behind an existing GGML backend boundary or a small Linux DRM implementation. Orbis `sceKernel*`, GNM submission and video APIs need replacement by Linux BO allocation, GPU VM, submission and fences. The numerical graph should remain the same tested reference. That is a fallback optimization route, not a requirement to invent an entire serving framework.

## What actual kernel optimization means

Profile the real graph first. Record GPU timestamp duration, CPU submission/wait time, bytes read/written, dispatch count, shader/register/LDS usage and occupancy indicators for the dominant shapes. Separate cold prompt, warm continuation and steady decode. An optimization proposal should name one cost and the mechanism that removes it.

| Measured cost | Concrete candidate | Numerical contract |
|---|---|---|
| PTQ unpacking and weight traffic dominate decode | Decode packed trits into registers while accumulating; tile output rows for coalesced wave64 loads; specialize the repeated 5120/17408 dimensions | Same trits/scales and FP32 result within fixed reduction tolerances; no large dequantized weight matrix |
| Multiple readers transform the same activation | Reuse a signed/Hadamard input for compatible projections; fuse sign and FWHT where existing backend permits | Same sign vector, permutation and normalized transform; no missing basis operation |
| Small-kernel dispatches dominate | Fuse norm/scale/gate or adjacent operations where dependencies permit; amortize submissions | Preserve operation ordering at stateful boundaries; check rounding effects |
| Prefill rereads weights per token | Tile several prompt rows per pass, reuse weights, reuse bounded workspaces | Same causal masks and recurrent order; chunk boundaries produce a valid continuation |
| GDN state traffic dominates | Keep state tiles in registers/LDS during a prompt chunk and commit once | FP32 state and all required history preserved; no truncated or lower-precision recurrence |
| Output projection is a large decode share | Optimize the full head GEMV and sampler; separate partial reductions efficiently | Preserve complete output domain; no candidate-only target head |
| Host/GPU memory traffic is poor | Select qualified caching/coherence attributes, eliminate copies, align and suballocate buffers | Correct synchronization and visibility; CPU/GPU addresses being accessible is insufficient proof |

Maple's converted active decode payload is about 363.453 MiB, and its full Q4_K head contributes about 45.9% of that traffic. Its nominal 1B-active parameter count therefore does not identify the main bandwidth cost. This is a concrete reason to profile the head rather than only expert matmuls. Garlic's SWAR and wave64 row layouts are similarly concrete donors, but its integer activation machinery is not automatically numerically identical to a FP32 activation Bonsai path. New activation approximation would need its own declared choice and qualification.

Use a measured roofline, not a promised token rate. For one ordinary decode pass, `time >= max(required_bytes / achieved_bandwidth, arithmetic_work / achieved_compute)` plus launches/synchronization. Required bytes include active weights, the output head, KV reads, recurrent state and scratch. MTP/batching changes work amortization, so “file size times tokens/s” is not a valid bandwidth measurement for the speculative Qwen result. The PS4's nominal 176 GB/s is a physical ceiling, not a measured Vulkan GTT throughput guarantee.

## Reproducible parity and acceptance artifacts

Use existing runtime tests and a small set of real-model fixtures; retain raw failures. Prism's test-backend-ops already includes Gated DeltaNet, recurrent cache fusion, Hadamard and rotated PTQ cases. Extend the cases to the actual Bonsai shapes and boundary sizes rather than constructing tests that only echo the new implementation. [Existing operator cases](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/tests/test-backend-ops.cpp#L5467), [Hadamard/PTQ cases](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/tests/test-backend-ops.cpp#L6020).

| Evidence kept with the change | Acceptance condition |
|---|---|
| Artifact/tensor/operator manifest | Every loaded tensor accounted for; no unknown format silently interpreted as another type; tokenizer/template and numerical metadata pinned |
| Codec/repacking comparison | Exact decoded trits or integer codes, exact scale bits, correct element order and reversible row map; padding excluded from outputs |
| Operator parity output | FP32 reference comparisons at real dimensions, ragged tails, signs, multiple heads and boundary positions; fixed gates chosen before optimization and not relaxed after failure |
| Whole-graph intermediates/logits | Embedding, selected layer outputs, recurrent state, attention output and final head agree with the same packed reference; include a long sequence to expose drift |
| Chunk/state restoration cases | One pass versus chunked prefill, append, reset, save/restore and cancelled continuation agree at a committed frontier; no state from another request survives |
| Memory trace | No duplicate pinned checkpoint or unexplained persistent buffer; fixed 16K FP16 KV/F32 state remains within measured physical budget at peak load and largest prefill |
| Performance record | Cold/warm TTFT, prompt tokens/s, decode-token intervals, completed requests/min, peak memory and I/O reported separately with exact fixtures and revisions |
| Audio fixtures | Same PCM preprocessing and staged encoder/decoder outputs; WER/CER, silence/long-utterance behavior and completion latency; TTS codec/termination/RTF when added |
| Appliance qualification | Cold boot and reboot, render-device permissions under systemd, Ethernet/API readiness, long context, cancellation, thermal steady state and failure logs on each actual host |

No universal tolerance is credible for every operation. Bitwise comparisons apply to representation changes; numerical reductions need predeclared absolute/relative/logit gates based on the reference and intended precision. Small greedy-text differences near a logit tie are not by themselves proof of a wrong graph, and readable text is not proof of a correct one. Gufo's published process is useful because it records exact fixtures, independent operators, fixed gates and an actual ordering bug rather than reporting only a final chat demo.

## Exact prefixes, fanout and concurrency use existing Prism mechanisms

One sequence is a diagnostic control, not a theoretical ceiling. The useful target preserves a 16K prompt and produces two independent continuations without duplicating that complete attention prefix. Both original PS4s can also serve requests independently; they do not form one 16 GB address space.

**SOURCE-DERIVED:** At Prism 43f31, unified KV stores source and destination sequence IDs on the same prefix cells; `seq_cp` adds the new sequence ID without copying K/V. The hybrid memory object delegates copying to both attention and recurrent stores. Recurrent copying initially shares a tail cell and creates a writable copy when a branch diverges. The recurrent tensors still reserve their configured branch rows, so the memory calculation includes two FP32 recurrent/convolution states. [Shared KV cells](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/src/llama-kv-cache.cpp#L504), [hybrid delegation](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/src/llama-memory-hybrid.cpp#L152), [writable recurrent branches](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/src/llama-memory-recurrent.cpp#L684).

An explicit unified global pool is not automatically two complete per-slot contexts. A candidate for a fully tokenized 16,384-token prompt and two 512-token continuations is `--parallel 2 --kv-unified --ctx-size 17408 --kv-unified-per-slot 16896`, using the existing `n_cmpl=2` parent/child path. Disable extra context checkpoints, speculative rollback and retained host snapshots for the initial memory experiment; check the effective allocation log. The server processes the parent prefix and copies its sequence state to its children. Two unrelated HTTP requests must not be assumed to take this path automatically. [Context accounting](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/src/llama-context.cpp#L403), [parent-to-child fanout](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/tools/server/server-context.cpp#L4780).

**INFERRED arithmetic:** Unchanged Bonsai payload 5705.561 MiB + shared 16K FP16 attention prefix 1024 MiB + two FP32 recurrent/convolution states 299.25 MiB + two 512-token FP16 suffixes 64 MiB = **7092.811 MiB**, before OS, scratch, logits, metadata, alignment and loading peaks. This is a source-supported memory layout to qualify, not a PS4 benchmark or a promised speed. Two independent 16K histories would need another 1024 MiB of attention storage and represent a different workload.

The branch qualification should prove shared physical prefix allocation, independent writable recurrent state, no cross-branch contamination, correct position/frontier, deterministic controls before sampling, seed independence, cancellation of one branch while the other continues, and successful full-context use. Count completed variants/minute as well as per-variant latency. Prefix sharing saves repeated prefill and bytes; batching can reuse weight work; the second console adds physical compute. Measure those effects separately.

Keep dsh/OpenWebUI and orchestration on the existing NixOS gateway. It should preserve session affinity, expose actual context/output limits, bound queues and report readiness/cancellation. A restored prefix binds model/tokenizer/template/artifact identity, precision/layout version, token frontier, recurrent history, KV rows and sampling frontier. Gufo's continuation contract and FastFlow's cache policy are useful references, but their multi-GiB snapshot defaults are not PS4 defaults. [Continuation contract](https://github.com/gufo-org/gufo/blob/9faf2a84717aeb80930f9305f675f3c0c8dd3f40/docs/internal/models/qwen3.8-27b/CONTINUATION-ADAPTER.md), [cache policy](https://github.com/FastFlowLM/FastFlowLM/blob/c0d6198c38d107b42ab5f2896979ea0e8497dac6/docs/docs/instructions/server/prefix_cache.md).

MTP remains optional separate machinery. It adds draft weights/cache, verification workspace and recurrent rollback/commit. Add it only when the unspeculated target fits and measured acceptance plus final output speed justify its bytes. The existing unified-KV/branch mechanism does not require MTP, another engine, additional quantization or a new scheduler.

## Community lessons to carry into the appliance

Garlic's important community forks separate working math, serving features and experiments. Fanom's source contains a Maple engine and on-console parity checks, while its older `check_converted.py` still assumes row-major layout rather than documented tile interleaving. A test filename does not establish coverage of the deployed format. DJTOMATO's unmerged PR24 combines several features and reports host tests; its pasted system-cache example has unchanged cold/new-session timing and skips model switching. DarkGarlic explicitly calls its layer cluster untested on hardware. NickLabs provides independent-console management without model sharding. [Maple conversion checker](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/pc/maple/check_converted.py#L52-L75), [PR24](https://github.com/leonardo-alegria/garlic-llm/pull/24), [cluster status](https://github.com/bemor187/garlic-llm/blob/bf23600b2e764c0a5f00a3dc551b4cfaec53eb16/docs/CLUSTER.md).

The transferable discipline is to pin the branch, name which capability was exercised, distinguish host tests from PS4 execution, and check numerical changes hidden inside conversion. Keep narrow fixes and measurements useful to the upstream maintainer. Do not wait for a single fork to become the entire appliance platform before reusing its proven mechanisms.

## Qualification of the Slim and both original consoles

Use the Slim to establish the image build, boot bridge, headless SSH, Vulkan feature probe, memory allocation and short reference comparison. Then repeat hardware-specific qualification on both originals: Aeolia Ethernet/kernel behavior, actual memory map, GPU driver features, stable bandwidth and thermal steady state. Region does not define the GPU backend, and success on a Slim does not prove an original's boot/network path.

Keep one common NixOS module and small per-host identity/storage/boot artifact settings in the existing fleet repository. Pin model/runtime/kernel/Mesa and preserve externally loaded kernel/initramfs rollback separately from NixOS generation rollback. The 500 GB storage holds model artifacts, fixtures and bounded logs; it does not remove working memory limits. Build on BUILD_HOST under the existing fleet rules. Any later runtime-sensitive experiment uses `runtime-test` on its target; this research executes none.

## Unknowns and proposed defaults

- Actual Linux GDDR5/GTT bandwidth, peak Prism scratch and operator placement on the consoles are unmeasured. Default: preserve 16K as the context floor, use one sequence as the parity control and qualify two shared-prefix branches as the concrete concurrency target.
- Baseline Bonsai weights, FP16 KV and FP32 recurrence are fixed. Default: seek gains from placement, lifetime, layout, scheduling and equivalent kernel work; do not reduce precision or the target vocabulary.
- Original Garlic/Qwen excluded 250 non-tokenizer model slots. Default: document that baseline contract and preserve Bonsai's full published output domain independently.
- Linux throughput remains unmeasured. Default: use the measured roofline and exact workload, not the older 104/43 tokens/s results, to estimate the new appliance performance.
- Slim prototype and both originals have different unqualified boot/driver paths. Default: qualify each actual host and keep all three identities distinct.
