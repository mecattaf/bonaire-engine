# Pack of Pups on independent PS4 workers

Each original PS4 would run the full graph with the same unchanged weights, its own state and its own role. The NAS would assign prompts and collect outputs. Four workers can explore four answers concurrently. They still need to pass the same single-machine test individually. No console, boot setting, network export or service was changed.

## What the active count buys

[Loyal's v2 card](https://huggingface.co/LoyalAI/Pack-of-Pups/tree/0fd0bfd5114e9bb85a1423a2908c6eac22ccdc66) separates 8.71 GB of routed experts, 2.92 GB for shared weights and other files, and 4.42 GB of lookup data. [Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B) chooses eight of 256 experts per layer, plus a shared expert. Each of the 40 layers has distinct weights. The 320 routed selections contain about 1.01 billion matrix entries. Shared computation accounts for much of the remaining active count. The 20.48 billion Engram entries are a separate indexed table. The advertised watch RAM figure lacks a reproducible procedure on the model card, which documents a BF16 export.

The [capacity estimate](../engines/loyal/plan.py) for the recorded CUH-1003A map with input rows on disk spends 2,896,990,208 bytes on fixed GPU allocations, including the head, 16K FP16 KV, index state, FP32 recurrence and scratch. All 320 selected slots add 272,220,160 bytes. **3.17 GB** is a plausible working set before additional cache, OS, host reserves, allocator overhead and file cache. Each layer’s exact choices become known only after its router runs. With two layers of slots in flight the minimum staging need is even smaller. Most spare space should retain useful experts between tokens. The optimistic ceiling is 1,958 GPU plus 3,625 exclusive host slots. Count GTT once, inside Linux memory.

## Two changes checked on the actual checkpoint

* [Engram pages](../engines/loyal/engram.py) keep 148 rows of the published trit stream and their original FP16 scales in one 4 KiB page. A boundary byte may be duplicated. Each shard restarts the packing phase. [All 128 shards](../qualification/evidence/2026-12-21/loyal/roles/engram.json) round-tripped, with 8,704 random and boundary probes and 12,561,792 extra disk bytes. The table stays file-backed. The current and previous two token IDs select eight bigram and eight trigram rows once at the second block. At most 64 KiB of logical page reads suffice per token, before readahead and filesystem effects. Jaguar can submit them before the first block. The gate and dilated convolution still need hidden state.
* [Batched prefill](../engines/loyal/cache.c) now optionally reads runs of up to four adjacent missing slots within a layer. Scratch rises from 850,688 to 3,402,752 bytes inside the staging reserve. [The bank](../engines/loyal/bank.c) verifies every digest before admission. A failed run admits none of its members. Existing callers retain the one-slot path. Strix replay verified the destination slots again and restored router order. For [Python](../qualification/evidence/2026-12-21/loyal/coding-prefill.json) this changed 2,919 calls to 2,117 and for [C review](../qualification/evidence/2026-12-21/loyal/review-prefill.json) 6,014 to 2,783. Bytes stayed at 2.48 and 5.12 GB respectively. Counts describe pread calls. OS page cache, device requests and wall time can differ.

## Four roles on one input

The [Strix CPU reference](../references/loyal_roles.py) evaluated a 126-token common prefix once and copied its state before adding four different instructions. Each branch then fed back 48 actual greedy tokens, one at a time, with thinking disabled. This models role variation on a small C example. It was a sequential lab run with no tools or coordination. The test stops early and uses a different sampling policy from [Loyal's recommendations](https://huggingface.co/LoyalAI/Pack-of-Pups#quick-start). It cannot rank agents or establish sustained performance.

[Cache replay](../qualification/evidence/2026-12-21/loyal/roles/replay.json) charged each worker the entire prompt, including the common prefix. It assumed 5,583 independent cache slots per worker, one layer-batched prefill and no sharing. The second policy protects repeated prompt experts by frequency, caps the protected group at 75% of slots and promotes new experts on their second resident access. Every selection still executes. Both columns give estimated file traffic for routed experts alone, in decimal MB per generated position.

| Role | Prompt slots | LRU | Protected | First uses during generation |
|---|---:|---:|---:|---:|
| Implement | 5,743 | 23.75 | 18.33 | 833 |
| Review | 5,877 | 21.04 | 16.85 | 726 |
| Test | 5,771 | 19.85 | 15.38 | 698 |
| Design | 5,817 | 20.04 | 16.41 | 715 |

Across 61,440 requests, misses fell from 4,778 to 3,779 (20.9%). Of those remaining, 2,972 were first uses since cold start. Reducing the original LRU budget by 512 slots raised misses to 6,097. This is a simulation of admission and replacement. The native cache still uses LRU. The prompt itself needs 19.74 GB of expert reads across four cold workers. Afterward, at five tokens/s each, the protected simulation implies **335 MB/s aggregate** or about 77–92 MB/s per worker. About 14 of 40 layers per token still incur misses. Sustained bandwidth alone cannot hide those serial waits.

[Cross-checks](../qualification/evidence/2026-12-21/loyal/roles/crosscheck.json) found identical Engram lookup bits, router IDs and final top-five tokens for the original two prompts with the new page format. Logical pages fell from 910 to 456 and 5,017 to 2,526. For the 196-position implementation example, teacher forcing in one batch and incremental execution gave the same final top five but different expert sets in **31 of 7,840 layer positions**. Rounding near ties is one possible explanation. The cause remains open. Route traces apply to this CPU reference only, with up to 2,048 positions before the sparse indexer is needed.

## Native dispatch work

[Jaguar reader pool](../engines/loyal/readers.c) accepts 1, 2 or 4 participants including the caller. It only retrieves missing experts and drains every outstanding callback on failure. The owning thread changes the cache after successful verification. Batched decoding uses nine slots of scratch for eight simultaneous misses and one host swap. The [live kernel configuration](../device/ps4-telemetry/live-kernel.config#L262-L264) enables AIO and advice syscalls, with io_uring disabled. This path requires no kernel changes.

[Real-bank replay](../qualification/evidence/2026-12-21/loyal/roles/read-test.jsonl) used the first four generated positions of the implementation role, starting with 256 empty GPU slots and 512 empty host slots. Each run verified all 1,280 destinations and issued 816 reads. The Jaguar-targeted build on Strix took 1.919, 1.075 and 0.759 seconds for one, two and four participants respectively. This single ordered series measures cache routing including pread, SHA-256 and copies. It excludes the second destination verification pass. The OS cache was uncontrolled. Real storage, contention with model compute and PS4 speed need separate tests.

The [new GPU router stage](../kernels/loyal-router/) takes 256 computed scores and selects eight experts with normalized weights. On Strix the gfx1151 build selected the same 320 ordered IDs as the stable reference on the final token of the Python prompt across all layers. Maximum absolute probability error was 4.11e-8 or less. Both [canonical](../qualification/evidence/2026-12-21/loyal/router-audit/receipt.json) and [Linux VM](../qualification/evidence/2026-12-21/loyal/router-vm-audit/receipt.json) gfx704 builds passed CLRX round trips. Test the compiler's local-memory helper warning on device. Score projection, fence waits and connecting these components into the full graph are outstanding. Compare CPU selection against GPU selection including readback on hardware.

## A practical team

[Loyal Research](https://loyal.ai/lab), formerly Conway Research, published [Automaton v0.2.0](https://github.com/Conway-Research/automaton/releases/tag/v0.2.0). Its [planner](https://github.com/Conway-Research/automaton/blob/d8f816881fd24b6f5e3d616e59edec387a447667/src/orchestration/planner.ts#L263-L282) assigns roles and separates independent tasks. Its [tests](https://github.com/Conway-Research/automaton/blob/d8f816881fd24b6f5e3d616e59edec387a447667/src/__tests__/integration/multi-agent-coordination.test.ts#L58-L166) cover parallel work and result collection. This establishes a precedent from the lab. How the current Loyal app schedules workers is unconfirmed. Pups itself combines neural activations. It does not create independent conversations.

For an engine patch, the NAS can hand out one revision and acceptance criteria. Give the implementer sole responsibility for the patch, a tester responsibility for boundary fixtures, a reviewer the failure cases, and a fourth worker a competing design or benchmark. First collect work independently. Then let the reviewer see the patch and failed checks. Keep replies compact and route follow-ups back to the same worker. Have the NAS dispatch builds and tests to compute. Only accept claims supported by results. In this example the review continuation correctly questioned arithmetic but gave an incorrect product. The exact bank length is 10,240 × 850,688 = 8,711,045,120 bytes.

[Anthropic's parallel research system](https://www.anthropic.com/research/multi-agent-research-system) and [compiler experiment](https://www.anthropic.com/research/building-c-compiler) show why explicit tasks and tests matter. Compare a team with one worker on the same held-out tasks and total token budget. Record passing patches, wall time, failures, bytes read and work duplicated. Avoid giving four workers simultaneous write access to one checkout.

## GitHub implementation targets

These are design references. The experiments here use original implementations and the pinned Loyal source format. No donor runtime dependency or donor throughput is assumed.

| Pinned source and license | Transfer to Bonaire | Boundary |
|---|---|---|
| [balrog4arc Pups](https://github.com/balrogbob/balrog4arc/blob/f308c34e669ad6b7f98ce19618f29bab31bcc737/src/ngram.hpp#L29-L45), Apache-2.0 | Submit a bounded group of indexed reads, restore original order, drain on failure. [Separate live and parked state](https://github.com/balrogbob/balrog4arc/blob/f308c34e669ad6b7f98ce19618f29bab31bcc737/src/engine.hpp#L515-L531). | [Arc results](https://github.com/balrogbob/balrog4arc/blob/f308c34e669ad6b7f98ce19618f29bab31bcc737/results-pups-a770m.txt) use resident experts, a different repack and cache precision. Leave out foreign MTP. |
| [vLLM Qwen4Exp](https://github.com/vllm-project/vllm/blob/563128bbcd65b283dbf71c8ae3aaa7f307ee4746/vllm/models/qwen4_exp/nvidia/ngram_embedding.py#L150-L195), Apache-2.0 | Deduplicate prompt row IDs, fetch together and scatter to original positions. | Compute IDs on Jaguar using known tokens. Measure readahead amplification. |
| [streamlx Qwen4](https://github.com/srcterm/streamlx/blob/354923b3e26c80c9b6aa0590f4cf7be96a072c56/streamlx/qwen4_exp.py#L99-L131), MIT | Start Engram early. Compare [eviction by recent router ranks](https://github.com/srcterm/streamlx/blob/354923b3e26c80c9b6aa0590f4cf7be96a072c56/streamlx/pool.py#L410-L442) with the simpler policy above. | Ranking needs scores for non-selected experts. Top-eight traces alone cannot evaluate it. |
| [llama.cpp per-layer fork](https://github.com/alexschiltmans/llama.cpp-per-layer-experts/blob/a66501a998a307b432eb69080f7efee427a1da04/src/llama-moe-cache-io.h#L159-L211), MIT | Merge neighboring requested slots. Bound work per read. | Implemented for prefill. Keep the decode path simple until measured. |
| [llama.cpp expert cache](https://github.com/ggml-org/llama.cpp/blob/3432cc9afa7624e8ce6bf6d6da65f7cf05a40f41/src/llama-moe-cache.cpp#L196-L240), MIT and [PagedMoE](https://github.com/noahclark556/paged-moe/blob/8f4fffc0556d2f02c2dbe6dc09d7d59f7cfff568/pagedmoe/cache.py#L460-L461), AGPL-3.0 | Protect repeated requests and separate prompt admission from decode eviction. | Our two-segment simulation is independent. No AGPL code imported. Keep H512 and the ratio plane. |
| [BigMoeOnEdge](https://github.com/Helldez/BigMoeOnEdge/blob/56c9fbb112c8a5d8894e4106025572e647928ac3/core/src/moe/expert_cache.cpp#L38-L96), Apache-2.0 | Shrink the live cache under memory pressure and drain in-flight reads before eviction. | Also retire GPU readers, preserve full 16K capacity, and retain the governor. |
| [1bit-MONSTER](https://github.com/1bit-MONSTER/engine/blob/8486b8518cbc43aaacf1830a1f8d50bd4e371341/moe/expert_cache.cpp#L25-L53), Apache-2.0 | Use aligned scratch for direct reads. Count the extra bytes. | 850,688 bytes is not 4 KiB aligned. A disk-only stride of 851,968 adds 12.5 MiB across the bank. Verify the actual filesystem first. |
| [Palm-Infra](https://github.com/TencentYoutuResearch/Palm-Infra/blob/f49b5f819908395b617be3cbe00a764a976c7f0b/storage/moe_expert_cache/io.cpp#L402-L468), Apache-2.0 | Give verified demand reads priority over speculative work. | Reject any predictor that substitutes an expert. Count wasted bytes and layer stalls. |
| [llama.cpp hybrid checkpoints](https://github.com/ggml-org/llama.cpp/blob/3432cc9afa7624e8ce6bf6d6da65f7cf05a40f41/src/llama-memory-hybrid-idx.cpp#L261-L314), MIT and [Garlic checkpoints](GARLIC-UPDATE.md) | Match exact tokens and recover attention, recurrence, convolution history, index state and the last two lexical IDs as one unit. | Invalidate on model, template or execution mismatch, stale buffers or partial restore. |
| [vLLM Router](https://github.com/vllm-project/router/blob/9376b606809c6a789052fdbd7d8f3bfc91d48b65/src/policies/sticky_least_loaded.rs#L203-L282), Apache-2.0 | Assign follow-ups to the live worker holding a matching prefix. Use load to place new jobs. | Admission and temperature take precedence. No new service required for the first trial. |

## Physical deployment hypothesis

The [TL-SG108S](https://www.tp-link.com/uk/business-networking/unmanaged-switch/tl-sg108s/) has eight gigabit ports. With one uplink shared by all clients, ordinary NAS reads have at most 125 MB/s combined before overhead, or 31.25 MB/s each at equal four-way saturation. Even a NAS RAM hit still consumes link bandwidth. A local USB SSD for each worker lets the NAS distribute a verified model once, then exchange jobs and results. The known Linux boot disables internal ATA. Its baseline configuration includes USB storage and UAS and omits io_uring. Device recognition, sustained throughput and random-read latency are untested. Keep writable roots, leases and session state separate per console.

Validate one attended console first. Time recorded requests by layer at queue depths 1, 2 and 4 using bounded pread workers. Log bytes, short reads, verification cost, waits at the router, p50/p95 step latency, GPU work, memory and temperatures separately. Check buffered reads before aligned direct reads. Never skip a miss. The full graph, long-context indexer, independent logits, 16K recall, thermal admission and device qualification are still open. The previous Q4S control reached its cutoff. Do not change clocks, fan settings or the governor to bypass it.

## Reproduction on Strix

Use the [Loyal build prerequisites](LOYAL.md#reproduction-on-compute) and the original verified source and prepared bank. The optional tokenizer for role generation is tokenizers 0.22.2. The CPU reference expands shared tensors on Strix. Its RAM use is unrelated to the proposed PS4 allocation.

```sh
runtime-test -- python3 -m engines.loyal.engram "$DONOR" "$PAGES"
runtime-test -- python3 -m references.loyal_roles "$DONOR" "$CACHE" "$RUNS"
runtime-test -- python3 -m references.loyal_check "$DONOR" "$CACHE" "$PAGES/engram.bin" "$RUNS"
runtime-test -- python3 -m engines.loyal.replicas "$RUNS"
tail -48 "$RUNS/implement.jsonl" | head -4 > "$OUT/four.jsonl"
runtime-test -- python3 -m engines.loyal.replay build/engines/loyal/loyal_decode_test "$CACHE" "$OUT/four.jsonl"
runtime-test -- python3 -m unittest discover -s tests -p 'test_loyal_*.py'
```
