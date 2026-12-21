# Loyal on one original PS4

**Pack of Pups cannot reside in the console's RAM.** An unchanged model could run from storage with an expert cache if the machine can service the misses. The measured prompt traffic makes a network-backed deployment unattractive. The separate dense Loyal 27B is the better candidate for a first memory-placement test. Neither model is ready for PS4 inference.

## What fits

The [December Linux trial](operations/live-linux-9b.md) on a CUH-1003A reported 1,055,588,352 usable VRAM bytes and 3,623,415,808 usable GTT bytes. GTT consumes part of Linux's 7,260,979,200 bytes. Adding it to MemTotal double-counts RAM. Keep the 16K context floor, FP16 KV, FP32 state and one complete model per machine. No kernel changes, new memory limits, clock changes or fan changes are assumed.

| Model | Storage in decimal GB | Memory implications |
|---|---:|---|
| Qwen3.5-9B Q4S control | 4.64 | Only console decode result here, 24.78 tokens/s over 255 steps with MTP off |
| Bonsai 2.5 27B PTQ1_0 | 5.99 | [Separate baseline](../engines/bonsai27b/plan.py), full GPU residency fails |
| [Loyal 6GB](https://huggingface.co/LoyalAI/loyal-6gb) and [same-size CHiPS](https://huggingface.co/Kujirachan/Loyal-6GB-CHiPS-Abliterated-GGUF) | 6.16 each | Dense Qwen3.8-derived 27B. A split between GPU-addressable and host-only RAM would stage 2.58 GB per decode step |
| CHiPS Q8 edits | 6.37 | Six Q8_0 projections. The same policy stages 2.94 GB per step |
| [Pack of Pups v2](https://huggingface.co/LoyalAI/Pack-of-Pups/tree/0fd0bfd5114e9bb85a1423a2908c6eac22ccdc66) | 16.05 | Qwen4-35B-A3B. About 11.6 GB of weights plus 4.42 GB of Engram. Active parameters change each token |

The [dense header probe](../qualification/evidence/2026-12-21/loyal/dense.json) reads the first 16 MiB of each GGUF. The equal-size pair has identical headers and different published file digests. The 851 tensors include a Q2_K embedding and Q3_K head. The 65-block metadata declares one next-token prediction layer, but there are only 64 trunk layers in the tensor table. No MTP execution is assumed. The 400 listed projections use H1024 with signs **after** the transform. Reusing the Bonsai descriptor would silently reverse that order, so it now rejects this layout.

[Dense capacity arithmetic](../engines/loyal/dense.py) keeps the output head resident, reads input embeddings by row, reserves 64 MiB GTT headroom and uses two whole-projection staging buffers. Estimated physical margins after OS and runtime reserves are 572 MB and 210 MB respectively. Staging is a host RAM to GPU-buffer copy on the same machine. Transfer cost, address-space layout, allocation feasibility and actual runtime support remain unverified. No dense checkpoint was downloaded in full.

## Pack of Pups measurements

[Preparation](../engines/loyal/prepare.py) verified the pinned checksum manifest and all 149 entries. It copies raw expert trits, FP16 scales and two-bit ratio bytes into a separate, discardable read cache. Each slot contains both projections, with 256-byte alignment and duplicates of partial boundary bytes. Trit packing restarts at each 64-expert shard. Reconstructing all six streams per layer and shard gave an [exact round trip](../qualification/evidence/2026-12-21/loyal/prepare.json) across 10,240 slots. The original source remains intact. No additional quantization, pruning, skipped layers, modified router or compressed KV.

The [planner](../engines/loyal/plan.py) estimates up to 1,958 GPU slots and 3,625 exclusive host slots when embeddings are file-backed and the LM head is resident. These are optimistic ceilings. A completely cold token selects 320 slots, or 272,220,160 bytes. An ideal 1 Gbit/s link needs 2.18 seconds to deliver those experts. Matching the control's 24.78 tokens/s would need over 98.1% byte hits even before compute and other traffic.

The [short text reference](../references/loyal_trace.py) ran the actual checkpoint on the Strix CPU through all 40 layers and one final vocabulary scan. It follows [Transformers Qwen4 MoE](https://github.com/huggingface/transformers/blob/0012fdd57534259b2415c32ae0b7430bdf6bc4ea/src/transformers/models/qwen4_moe/modeling_qwen4_moe.py), using unpadded input below the 2,048-token indexing budget. It uses FP32 activations, FP16 KV, the published Engram rows and dense weights rounded through BF16. The traces describe this implementation. Independent end-to-end logit parity and benchmark quality remain open.

| Cold prompt | Expert requests | Serial GPU slot fills, simulated | Native layer-batched slot reads | Peak slots per layer | Ideal 1 Gbit/s floor |
|---|---:|---:|---:|---:|---:|
| [54 tokens of repetitive Python](../qualification/evidence/2026-12-21/loyal/coding-report.json) | 17,280 | 3,331 | [2,919](../qualification/evidence/2026-12-21/loyal/coding-prefill.json) | 97 | 19.87 s |
| [164 tokens of C review](../qualification/evidence/2026-12-21/loyal/review-report.json) | 52,480 | 12,283 | [6,014](../qualification/evidence/2026-12-21/loyal/review-prefill.json) | 202 | 40.93 s |

The C replay used the real bank on Strix with 256 slots and zero host cache. It verified each slot as it was read, touched hits first, loaded misses in physical order, and restored every token's routing order. The C prompt required 5,116,037,632 bytes. Compared with serial LRU using both larger pools, grouping cut GPU slot fills by 51% but file reads only from 6,066 to 6,014. The Python prompt predicted token 292 (a space and b) after the division operator. The review predicted the thinking marker. Neither prompt measures sustained generation. Filesystem cache hits may satisfy pread locally. The link bounds assume all requested expert bytes are remote and exclude Engram, embeddings, protocol overhead and compute.

## Kernels and remaining gates

[Six gfx704 entry points](../kernels/loyal/README.md) include [optional activation fusion](../kernels/loyal-fused/README.md). CLRX disassembly and reassembly passed for all three canonical bundles and their Linux VM variants. Clang 21.1.8 warns about local memory in generated non-kernel helpers for the two FWHT paths. Their descriptors allocate 4 KiB LDS each. The warnings and runtime behavior need device checks.

A gfx1151 sibling on Strix ran the six-stage routed branch with eight real layer-zero experts, external inputs and supplied route weights. [Final normalized MSE](../kernels/loyal/lab/receipt.json) was 5.94e-14 against the packed FP64 formula. [CPU emulation](../references/loyal_kernel/strix-cpu.json) across four shards and five trit phases found at most 4.15e-7 relative L2 error against the FP32 weight-side reference and 0.001756 against donor-style BF16 export. Moving H512 onto activations changes rounding. The [fused alternative](../kernels/loyal-fused/lab/receipt.json) also differs at FP32 rounding precision. Preserve the controls until full-model comparisons are available.

For a runnable Linux graph, connect the dense, Engram, attention, recurrence and routing operations to device bindings. Implement the long-context indexer and verify all stages against an independent donor. Before any slot reuse, retire GPU readers, verify the next payload and establish visibility. Check the actual map, storage misses, prompt and generated-token traces, temperature and governor admission on an attended console. The prior 4K trial stopped at 85 °C. No PS4 execution took place in this study. [Garlic and fork findings](GARLIC-UPDATE.md) cover further candidates.

## Reproduction on compute

Use the repository's pinned compiler environment, a verified local copy of the exact source revision and a fresh cache directory. Build the CMake test targets with BUILD_TESTING enabled. The native cache exercise reads model data and never opens a GPU. The dense header probe requires network access. The [kernel instructions](../kernels/loyal/README.md) describe the separate GPU lab.

```sh
export OPENBLAS_NUM_THREADS=2 BONAIRE_LOYAL_THREADS=6
export BONAIRE_LOYAL_CLANG=$(command -v clang)
ev=qualification/evidence/2026-12-21/loyal
runtime-test -- python3 -m engines.loyal.prepare "$DONOR" "$CACHE"
runtime-test -- python3 -m engines.loyal.dense
runtime-test -- python3 -m references.loyal_trace "$DONOR" "$CACHE" "$ev/review.json" "$OUT/review.jsonl"
runtime-test -- python3 -m engines.loyal.plan --metadata-dir "$DONOR" --trace "$OUT/review.jsonl"
runtime-test -- build/engines/loyal/loyal_bank_test "$CACHE"
runtime-test -- python3 -m engines.loyal.replay build/engines/loyal/loyal_prefill_test "$CACHE" "$ev/review.jsonl"
runtime-test -- python3 -m unittest discover -s tests -p 'test_loyal_*.py' -v
runtime-test -- python3 -m unittest discover -s tests -p test_linux_vm_bundle.py -v
```
