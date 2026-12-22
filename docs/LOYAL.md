# Loyal on one original PS4

**Pack of Pups v2 ran on the original CUH-1003A.** On the same 54-token coding prompt, six Jaguar cores measured 0.69 tokens/s and the revised GPU runner measured 1.86 tokens/s over seven decode steps. The identical GPU repeat measured 1.24 tokens/s with governor holds. [Trial details](PUPS-GPU-TRIAL.md) separate setup, first prediction and decode. Sustained performance and 16K recall remain open.

[CHiPS](https://huggingface.co/Kujirachan/Loyal-6GB-CHiPS-Abliterated-GGUF) edits the dense Loyal 6GB checkpoint. [Pack of Pups](https://huggingface.co/LoyalAI/Pack-of-Pups) uses routed experts. Garlic's 27B port targets [Ternary Bonsai 2.5](../engines/bonsai27b/README.md). Neither dense 27B model has a complete Linux GPU result here.

## What transfers from Garlic 1.23

Garlic [reports up to 17 tokens/s on base or Slim and about 20 on Pro](https://github.com/leonardo-alegria/garlic-llm/blob/6b7dee70698a2dd21d0e9509316a23bff6e1557c/README.md#L17-L31). Its [27B converter](https://github.com/leonardo-alegria/garlic-llm/blob/6b7dee70698a2dd21d0e9509316a23bff6e1557c/README.md#L169-L186) expects a matching PTQ1_0 Bonsai GGUF. The [matrix kernels](https://github.com/leonardo-alegria/garlic-llm/blob/6b7dee70698a2dd21d0e9509316a23bff6e1557c/chat/engine_t27.inc#L1-L8) apply signs before the Hadamard transform. Loyal 6GB and CHiPS use TQ1_0 projections with signs applied **after** it.

The [checked-in 27B index](https://github.com/leonardo-alegria/garlic-llm/blob/6b7dee70698a2dd21d0e9509316a23bff6e1557c/chat/assets_27b/model.idx), decoded with the [PMT5 writer](https://github.com/leonardo-alegria/garlic-llm/blob/6b7dee70698a2dd21d0e9509316a23bff6e1557c/pc/convert_27b.py#L622-L651), specifies 3-bit keys and values, INT8 DeltaNet state and 2,048-position windows on eight attention layers. Of 656 core records, 253 use [format 20 with 4-bit scales](https://github.com/leonardo-alegria/garlic-llm/blob/6b7dee70698a2dd21d0e9509316a23bff6e1557c/chat/engine_t27.inc#L31-L34). The [extension](https://github.com/leonardo-alegria/garlic-llm/blob/6b7dee70698a2dd21d0e9509316a23bff6e1557c/chat/engine_view.inc#L1-L15) restores layer 14 to the 63-layer core and supplies the full configured head. The index establishes defaults only. Benchmark overrides are unknown.

Reuse the scheduling and input-row approach. Verify each kernel against the source codec. The Linux target keeps all layers, published scale bits, FP16 KV and FP32 recurrent state. The [27B capacity plan](../engines/bonsai27b/README.md) exceeds the measured GPU map under these constraints.

## What fits

The [December Linux trial](operations/live-linux-9b.md) on a CUH-1003A reported 1,055,588,352 usable VRAM bytes and 3,623,415,808 usable GTT bytes. GTT consumes part of Linux's 7,260,979,200 bytes. Adding it to MemTotal double-counts RAM. Keep the 16K context floor, FP16 KV, FP32 state and one complete model per machine. No kernel changes, new memory limits, clock changes or fan changes are assumed.

| Model | Storage in decimal GB | Memory implications |
|---|---:|---|
| Bonsai 2.5 27B PTQ1_0 | 5.99 | [Separate baseline](../engines/bonsai27b/plan.py), full GPU residency fails |
| [Loyal 6GB](https://huggingface.co/LoyalAI/loyal-6gb) and [same-size CHiPS](https://huggingface.co/Kujirachan/Loyal-6GB-CHiPS-Abliterated-GGUF) | 6.16 each | Dense Qwen3.8-derived 27B. A split between GPU-addressable and host-only RAM would stage 2.58 GB per decode step |
| CHiPS Q8 edits | 6.37 | Six Q8_0 projections. The same policy stages 2.94 GB per step |
| [Pack of Pups v2](https://huggingface.co/LoyalAI/Pack-of-Pups/tree/0fd0bfd5114e9bb85a1423a2908c6eac22ccdc66) | 16.05 | Qwen4-35B-A3B. About 11.6 GB of weights plus 4.42 GB of Engram. Active parameters change each token |

The [dense header probe](../qualification/evidence/2026-12-21/loyal/dense.json) reads the first 16 MiB of each GGUF. The equal-size pair has identical headers and different published file digests. The 851 tensors include a Q2_K embedding and Q3_K head. The 65-block metadata declares one next-token prediction layer, but there are only 64 trunk layers in the tensor table. No MTP execution is assumed. The Bonsai descriptor rejects the 400 explicit-post H1024 projections to prevent a silent change to the transform order.

[Dense capacity arithmetic](../engines/loyal/dense.py) keeps the output head resident, reads input embeddings by row, reserves 64 MiB GTT headroom and uses two whole-projection staging buffers. Estimated physical margins after OS and runtime reserves are 572 MB and 210 MB respectively. Staging is a host RAM to GPU-buffer copy on the same machine. Transfer cost, address-space layout, allocation feasibility and actual runtime support remain unverified. Both same-size files were subsequently verified in full.

## Original Loyal 6GB on one machine

CHiPS derives from the [original Apache-2.0 LoyalAI 27B checkpoint](https://huggingface.co/LoyalAI/loyal-6gb/tree/5a1e0aadca6e25468146e0ef18e1f191102de693). The entire 6,163,839,520-byte GGUF passed SHA-256 verification. The Qwen3.8-derived graph has 64 trunk layers. Keep every layer, the original scale bits and all 248,320 vocabulary entries. The [same-size CHiPS replay](../qualification/evidence/2026-12-21/loyal/chips-stage.json) verified the entire GGUF and tested the [native scheduler](../engines/loyal/STAGE.md). The Q8 edit has header evidence only. A shared header says nothing about coding quality.

### What executed

The [guarded Jaguar CPU trial](../engines/loyal/jaguar/README.md) covers both same-size checkpoints. Their [Q3_K GPU output heads](../kernels/loyal-head/README.md) matched the ordered top ten on Strix.

* The [publisher's patched llama.cpp CPU path](../references/loyal_dense/README.md) generated text twice per prompt on Strix. Both repeats matched down to the top five logits. It produced `return x * x` correctly and answered `10` for `sum(i*i for i in range(5))`, whose correct result is 30. These short no-thinking greedy cases give reproducible reference outputs. They cannot rank the models. The 16K context was allocated, with 1 GiB of FP16 KV and 149.625 MiB of FP32 recurrent state including convolution.
* A [static Jaguar CPU build](../references/loyal_dense/jaguar/) of that two-prompt probe passed the instruction audit. Running it on Strix reproduced the emitted token IDs with differences in logits. This is a lab reference only. It has no console admission or thermal controls.
* [Two gfx704 kernels](../kernels/loyal-dense/README.md) take native TQ1_0 blocks and FP32 inputs. Both canonical and Linux VM binaries passed CLRX round trips. Strix ran a gfx1151 build on a real matrix of each shape with synthetic inputs. Across 57,344 rows the maximum normalized MSE was 1.88e-14 against an FP64 dot-product reference. Rotations agreed bit for bit with the FP32 reference. The 400 projections have 256 candidate shared rotations per token. Confirm identical inputs, grouped value order and sign vectors before reusing a result. Upstream CPU activation rounding differs.
* The [native C vocabulary test](../references/loyal_dense_io/README.md) compared 2,542,796,800 decoded entries against independent upstream C functions. Every FP32 bit agreed. A synthetic final hidden vector gave the same ordered top ten. The vocabulary matrices skip the transform.

### Memory and transfer cost

The first choice for speed would be to keep all decode weights GPU-addressable. With the 896 MiB VRAM prefix, a file-backed input embedding, the complete 16K buffers, workspace and reserves, this needs **6,165,069,824 bytes of usable GTT** including 64 MiB free. The console reported 3,623,415,808. The [pinned kernel inspection](../qualification/evidence/2026-12-05/native-gtt-policy/source-inspection.json) identifies an initialization-time TTM page limit. A hypothetical 6 GiB usable map clears the arithmetic threshold, leaving 609 MB of modeled physical margin. Whether the hardware and driver can provide that map remains open. No boot or kernel setting changed.

The [host replay](../engines/loyal/dense_replay.py) uses the **recorded map**. It places 586 weights in the simulated GPU range and 264 in a separate host bank. The Q2_K input is read by row at inference. The memory estimate allows 68 MiB for workspace and runtime, two 18,800,640-byte staging slots, 432 MiB for the OS, 64 MiB for host staging and 32 MiB for metadata. It leaves 572 MB of physical margin. The Python replay verifies weight bytes and models other allocations. Its own process footprint and llama.cpp's CPU scratch allocation are separate from the proposed Bonaire runtime.

Each of the 32 K or V buffers can temporarily hold four whole projections at its unused end. Populate those copies once at load for an extra 990,904,320 local bytes. As the context grows, retire each copy before the first conflicting write. The last safe position counts are 1,264, 4,504, 9,904 and 13,144. The host bank remains authoritative. The [five-pass test](../qualification/evidence/2026-12-21/loyal/dense-replay.json) overwrote every newly claimed KV byte and checked the 850 non-embedding weights against their source digests each time.

| Positions in use | Projections served from unused KV | Local staging per sweep | Reduction from full staging |
|---:|---:|---:|---:|
| 1,024 | 128 | 1.589 GB | 38.4% |
| 4,096 | 96 | 1.802 GB | 30.2% |
| 8,192 | 64 | 2.155 GB | 16.5% |
| 12,288 | 32 | 2.368 GB | 8.2% |
| 16,384 | 0 | 2.580 GB | 0% |

A sweep consumes each weight once, as in one decode step. These counts exclude GPU reads, prompt computation and synchronization. Replaying a smaller context after eviction must never reactivate a copy until it is explicitly refilled. Device integration must check the actual K/V strides, alignment, padding and write high-water mark including pending tokens, wait for the last reader's fence, and establish visibility on slot reuse. Disable reuse if these conditions are unavailable.

Remaining work includes integrating the 64-layer attention, recurrence and FFN dispatches with memory admission and fences, checking full-graph logits, and verifying 16K recall with thermal supervision. The prior 4K run stopped at 85 °C on the smaller control. The dense replay ran on Strix.

Reproduce the memory pass on Strix with `runtime-test -- python3 -m engines.loyal.dense_replay "$GGUF"`. The GGUF must be the pinned original. All generated weight copies are anonymous and discarded on exit.

## Pack of Pups measurements

See the [independent worker study](PUPS-REPLICAS.md) for generated continuations, the Engram layout, coalesced reads and pinned implementation references.

[Preparation](../engines/loyal/prepare.py) verified the pinned checksum manifest and all 149 entries. It copies raw expert trits, FP16 scales and two-bit ratio bytes into a separate, discardable read cache. Each slot contains both projections, with 256-byte alignment and duplicates of partial boundary bytes. Trit packing restarts at each 64-expert shard. Reconstructing all six streams per layer and shard gave an [exact round trip](../qualification/evidence/2026-12-21/loyal/prepare.json) across 10,240 slots. The original source remains intact. No additional quantization, pruning, skipped layers, modified router or compressed KV.

The [planner](../engines/loyal/plan.py) estimates up to 1,958 GPU slots and 3,625 exclusive host slots when embeddings are file-backed and the LM head is resident. These are optimistic ceilings. A completely cold token selects 320 slots, or 272,220,160 bytes. An ideal 1 Gbit/s link needs 2.18 seconds to deliver those experts. The [measured GPU run](../qualification/evidence/2026-12-22/loyal/ps4-gpu.json) admitted 1,958 GPU slots including eight temporary slots and 2,048 host slots. Its seven initial decode steps fetched 104 expert records (88.47 MB) and 0.33 MB of Engram pages. These are logical reads. Actual wire traffic depends on the filesystem cache.

The [short text reference](../references/loyal_trace.py) ran the actual checkpoint on the Strix CPU through all 40 layers and one final vocabulary scan. It follows [Transformers Qwen4 MoE](https://github.com/huggingface/transformers/blob/0012fdd57534259b2415c32ae0b7430bdf6bc4ea/src/transformers/models/qwen4_moe/modeling_qwen4_moe.py), using unpadded input below the 2,048-token indexing budget. It uses FP32 activations, FP16 KV, the published Engram rows and dense weights rounded through BF16. The traces describe this implementation. Independent end-to-end logit parity and benchmark quality remain open.

| Cold prompt | Expert requests | Serial GPU slot fills, simulated | Native layer-batched slot reads | Peak slots per layer | Ideal 1 Gbit/s floor |
|---|---:|---:|---:|---:|---:|
| [54 tokens of repetitive Python](../qualification/evidence/2026-12-21/loyal/coding-report.json) | 17,280 | 3,331 | [2,919](../qualification/evidence/2026-12-21/loyal/coding-prefill.json) | 97 | 19.87 s |
| [164 tokens of C review](../qualification/evidence/2026-12-21/loyal/review-report.json) | 52,480 | 12,283 | [6,014](../qualification/evidence/2026-12-21/loyal/review-prefill.json) | 202 | 40.93 s |

The C replay used the real bank on Strix with 256 slots and zero host cache. It verified each slot as it was read, touched hits first, loaded misses in physical order, and restored every token's routing order. The C prompt required 5,116,037,632 bytes. Compared with serial LRU using both larger pools, grouping cut GPU slot fills by 51% but file reads only from 6,066 to 6,014. The Python prompt predicted token 292 (a space and b) after the division operator. The review predicted the thinking marker. Neither prompt measures sustained generation. Filesystem cache hits may satisfy pread locally. The link bounds assume all requested expert bytes are remote and exclude Engram, embeddings, protocol overhead and compute.

## Kernels and remaining gates

[Six gfx704 entry points](../kernels/loyal/README.md) include [optional activation fusion](../kernels/loyal-fused/README.md). CLRX disassembly and reassembly passed for all three canonical bundles and their Linux VM variants. Clang 21.1.8 warns about local memory in generated non-kernel helpers for the two FWHT paths. Their descriptors allocate 4 KiB LDS each. The short PS4 run exercised these paths. Longer device checks remain open.

A gfx1151 sibling on Strix ran the six-stage routed branch with eight real layer-zero experts, external inputs and supplied route weights. [Final normalized MSE](../kernels/loyal/lab/receipt.json) was 5.94e-14 against the packed FP64 formula. [CPU emulation](../references/loyal_kernel/strix-cpu.json) across four shards and five trit phases found at most 4.15e-7 relative L2 error against the FP32 weight-side reference and 0.001756 against donor-style BF16 export. Moving H512 onto activations changes rounding. The [fused alternative](../kernels/loyal-fused/lab/receipt.json) also differs at FP32 rounding precision. Preserve the controls until full-model comparisons are available.

The [GPU trial](PUPS-GPU-TRIAL.md) matched all eight ordered top fives and all 320 first-position expert choices. The [executor](PUPS-EXECUTOR.md) still needs long-context device validation, independent donor comparisons and sustained thermal qualification. [Garlic and fork findings](GARLIC-UPDATE.md) cover further candidates.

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
