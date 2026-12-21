# Pack of Pups on the original PS4, fork audit of 21 December 2026

**The largest measured change in data movement came from expert placement.** In replay, making GPU admissions selective avoided 25.31 GB of CPU reads from write-combined memory across four cold jobs. It cost 18.54 GB of extra writes. Two other transfers reached the lab. Maple's input-row cache removed 338 of 788 logical reads, and a GitHub mirror outside the Garlic fork network suggested reusing each query across multiple selected keys.

All results below preserve the checkpoint, 16K context budget, FP16 KV, FP32 recurrence and all eight routed experts. The evidence covers recorded routes and isolated Strix HIP kernels. The original console, factory disk, Linux driver and full inference path still need joint measurement. No new hardware is assumed.

## What changed in the fork network

GitHub still reported 61 public forks of [Garlic 1.23](https://github.com/leonardo-alegria/garlic-llm/tree/6b7dee70698a2dd21d0e9509316a23bff6e1557c). The [refreshed inventory](../qualification/evidence/2026-12-21/loyal/fork-audit/forks.json) lists 59 direct forks and two children of spinzar. All 61 branch lists yielded 96 heads and 52 distinct commits. Comparing with the [earlier snapshot](../qualification/evidence/2026-12-21/loyal/forks.md), 95 repository, branch and SHA triples stayed fixed. The newcomer [abz9554](https://github.com/abz9554/garlic-llm/tree/6b7dee70698a2dd21d0e9509316a23bff6e1557c) points at upstream. The three robcqm-bot heads disappeared from the public listing and its branches API returned 404. The previous snapshot preserves those SHAs.

For the unchanged tips the earlier merge bases and changed paths still apply. The new head is upstream itself. Of 96 heads, 44 on 20 forks have commits outside main. Only ten default branches do. Comparing the shader tree, `chat/engine*` and `chat/api_run.inc` with each branch's merge base found 27 changed branches across 12 forks. The second comparison fetched Git trees for all 52 tips and compared those paths directly against the 43 upstream blobs. An older version can differ from 1.23 even with no fork-specific edits. The [earlier review](GARLIC-UPDATE.md) covers PhilippRaab, kthxbyte, Igevorse and the other original leads.

Two further searches covered [14 pull request heads](../qualification/evidence/2026-12-21/loyal/fork-audit/pulls.json), including four distinct commits outside the live branch set, and [38 branch heads from 28 other repositories](../qualification/evidence/2026-12-21/loyal/fork-audit/neighbors.json). The latter is a targeted sample from GitHub repository searches for PS4 inference, Garlic, DarkGarlic, Vampyre and related forks. This was a file and history screen followed by selected source review. No external runtime was executed.

| Source | Finding for one PS4 |
|---|---|
| [DarkGarlic sync](https://github.com/bemor187/garlic-llm/tree/b604e185c25e0851021f405a3e138153cbb2ae08), GPL-3.0 | All 43 upstream paths match exactly. The six cluster and cluster-sync branch changes include engine orchestration. Keep local placement independent of the network. |
| [Bullsai7 Vampyre](https://github.com/Bullsai7/vampyre/blob/6960e37fc64207ba3e2786a16bc6a2e8c4910364/chat/engine.c#L1699-L1748) and [shahrooz1397 Vampyre](https://github.com/shahrooz1397/vampyre/blob/a05a3d7b9c9d969866f4decbfe416ff4e7f9426b/chat/engine.c#L1725-L1736), GPL-3.0 | 28 and 30 matching upstream paths respectively. Both expose the difference between submission wall time and GPU time. Bullsai7 also shows alternating input staging while the preceding prompt batch runs and drains the submission on failure. Only already-known input IDs are safe to fetch ahead. GitHub returned 404 for parent botopy-dev/vampyre. |
| [DJTOMATO pull 24](https://github.com/leonardo-alegria/garlic-llm/blob/3da1c3998a29fb5d85f096fd8fef918061444709/chat/engine_maple.inc#L670-L708) and [Fanom2813 Maple](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine_maple.inc#L670-L708), GPL-3.0 | Same Maple shader blob. Their engine include differs only by an unload function. Both sort unique missing embedding rows, check full tags on direct-map hits and recover from collisions. See replay below. |
| [Garlic Inference](https://github.com/NikolayBlagoev/garlic-inference/blob/5b937261e1772e7e162a156b6616aee3ef92c8a7/src/moe-managers/lru-cache.h#L49-L99), MIT | This independent CUDA engine records readiness after upload and waits before use. Preserve the same ownership boundary for host slots. Bonaire's existing fence controls when a slot may be recycled. |
| [GarlicDiffusion](https://github.com/DJTOMATO/GarlicDiffusion/blob/ed59408fa53bb1d3947b284f00d64f819d842255/shaders/sdxl.cl#L651-L725), GPL-3.0 | Holds a query vector in registers across 16-key tiles. Its 64-dimensional diffusion attention uses a different reduction. The score probe below keeps the Pups 256-dimensional reduction intact. |
| [PS4 LLM Studio](https://github.com/farham39/gguf_ps4-2/blob/f2a19f50df6867c5d2f1666ba023ce2b3d5b15a6/src/gpu_infer.c#L1-L22), no declared license | Uses CPU attention and KV with GPU projections. Extra synchronization and Jaguar traffic need evidence before considering that split. No code imported. |
| [NewbsterCode](https://github.com/NewbsterCode/ps4-pro-llm-benchmarks/blob/da7ac4435f24cfc300037c07621041e7f32890b6/README.md#L22-L30), MIT | Four to eight CPU threads improved generation 1.64× on a Pro with a small dense Q4 model. Include reader contention in original-console tests. This figure cannot predict Jaguar plus GPU MoE scaling. |

## Keep the hot experts on the GPU

The [native arena](../engines/loyal/bonaire/arena.c) puts expert slots in USWC GTT. The [exclusive LRU](../engines/loyal/cache.c) copies a full 850,688-byte victim back to host RAM on each promotion once GPU slots fill. [Scottcjn's Linux Pro measurements](https://github.com/Scottcjn/ps4-rocm/blob/eef5bccce2b0bf3a0027bae0b51518ecb77cf570/docs/FINDINGS.md#L204-L219) report GPU reads at 18 GB/s for CPU-cached GTT and 167–176 GB/s for write-combined GTT. Those figures describe the GPU side of a different machine. The cost of Jaguar reading back a write-combined slot remains unknown.

The [replay](../qualification/evidence/2026-12-21/loyal/fork-audit/readback.py) gives each [role](../qualification/evidence/2026-12-21/loyal/roles/replay.json) its own cold cache. The four jobs contain 596 prompt positions and 192 generated positions in total. The first comparison uses one-token calls throughout, 1,958 GPU slots and 3,400 host slots. Counts include both prompt and generation. Each file fill means a logical verified slot request. Filesystem caches, seek distance, fences and CPU copies within ordinary RAM are outside the counts.

| Placement | File fills | CPU reads from USWC | CPU writes to USWC | Sum of USWC transfers |
|---|---:|---:|---:|---:|
| Exclusive LRU | 27,433 | 47,706 | 55,538 | 103,244 |
| Pin permanently after four requests on a host hit | 27,242 | 0 | 112,204 | 112,204 |
| Replace after 24 positions | 27,241 | 24,467 | 70,695 | 95,162 |
| Replace after 32 positions | 27,238 | 17,959 | 77,330 | 95,289 |
| Replace after 48 positions | 27,261 | 10,222 | 86,470 | 96,692 |

For the 32-position candidate, keep eight GPU slots transient. Serve GPU hits first, then host hits, then verified misses. A host hit enters a free permanent GPU slot or replaces the least recently used resident only if its age reaches 1,280 layer steps. On replacement the victim takes the released host slot. Other host hits stay in RAM and use transient GPU slots for the current route. Reused host entries and demoted victims enter a protected LRU capped at 2,062 entries. Overflow returns to the recent end of the cold LRU. File fills enter cold and use transient slots. Keep every slot live through the consuming fence.

This threshold reduces readbacks by 62.4% and increases writes by 39.2%. The combined reduction is 6.77 GB. The 24-position candidate moved slightly fewer total bytes. The 32-position candidate avoids 6,508 more reads at the cost of 6,635 writes. With the larger 3,625-slot host ceiling, the 32-position candidate changes file fills from 26,964 to 26,921. The [full results](../qualification/evidence/2026-12-21/loyal/fork-audit/readback.json) include two independent prompts. On 54 coding positions the total USWC count rose from 4,702 to 5,104. On 164 review positions it fell from 22,594 to 19,648. Retain LRU as the control. Measure wall time and the cost of each transfer direction before choosing a default.

**Full-layer prefill is a separate case.** With 3,625 host slots, pinning the 43 highest-count prompt experts per layer leaves at least 256 slots to stage the last layer. Count ties use lower physical IDs. Fill spare permanent slots on host hits in decode. With a protected host segment this eliminates 15,376 prefill and 14,869 decode readbacks. Decode file fills fall from 4,774 to 3,892 and USWC writes rise from 14,869 to 28,409. Both policies load 23,208 prompt slots. The earlier sequential simulation reported 4,778 decode misses. The batched reader touches host hits before installing misses and restores GPU order afterward, accounting for the difference.

## Cache input rows separately from Engram

The [Maple transfer replay](../qualification/evidence/2026-12-21/loyal/fork-audit/embedding.py) keeps a full token tag and the original 2,080 input bytes. A 384-entry direct map costs 800,256 bytes for rows and tags, less than one expert slot. [Across the four jobs](../qualification/evidence/2026-12-21/loyal/fork-audit/embedding.json), logical row reads drop from 788 to 450, a 42.9% reduction. The sum of distinct token counts is 443. A 256-entry map needs 474 reads. These are small, potentially scattered reads. Benefits depend on page cache and storage behavior. The [native reader](../engines/loyal/input_rows.h) adds an eight-byte counter to the map and authenticates hits as well as fills. Both the [CPU path](../engines/loyal/pups/weights.h) and [Bonaire host](../engines/loyal/bonaire/host.c) keep it per handle. A [native replay](../qualification/evidence/2026-12-21/loyal/fork-audit/input_test.c) using the saved token IDs and synthetic tagged rows reproduced 115, 103, 114 and 118 reads respectively. Every row matched. The [collision and corruption tests](../engines/loyal/test_input_rows.c) also passed on Strix. [Engram](PUPS-DONORS-IO.md) has different row indices, packet size and history.


## Sharing a query across selected keys

A [coding-ready mirror](https://github.com/imannajjari/garlic-llm-coding/blob/14904bec5c61a837c261e837614b204c6a35efa9/shaders/attn_long_body.h#L48-L63) (GPL-3.0) caches the query in local data share once per wave. Its [compiler notes](https://github.com/imannajjari/garlic-llm-coding/blob/14904bec5c61a837c261e837614b204c6a35efa9/shaders/attn_long.h#L43-L52) warn of register pressure. Its optional [noflush experiment](https://github.com/imannajjari/garlic-llm-coding/blob/14904bec5c61a837c261e837614b204c6a35efa9/chat/engine_attn.inc#L181-L190) can expose stale partial results. The lab retains the synchronization contract.

In the Pups [score probe](../kernels/loyal-graph-index/lab/query_reuse/reuse.cl) a lane owns the same four query dimensions for the whole tile, so it can retain them in registers. A wave scores up to eight query heads against up to four selected keys. Each output preserves the original 64-lane sum and FP32 score layout. The generic version reads each selected ID. The `group4` variant can derive neighbors only when the [indexer](PUPS-INDEX.md) returns contiguous groups of four with at most one unfinished tail. It brought little extra benefit. For 2,048 selected positions, four-position reuse changes logical query loads from 32 to 8 MiB per attention layer. Actual DRAM savings depend on cache hits.

[Two](../kernels/loyal-graph-index/lab/query_reuse/receipt.json) [trials](../kernels/loyal-graph-index/lab/query_reuse/repeat.json) compared the pinned score, the [earlier grouped kernels](PUPS-DONORS-GPU.md) and ten new variants on the Strix Radeon 8060S using synthetic FP32 queries, FP16 keys and legal selected groups. Every output byte matched at 16 lengths from 1 to 16,384, including all three partial tails. Sentinel values beyond the score output stayed intact. The [offline Bonaire compile](../kernels/loyal-graph-index/lab/query_reuse/pressure.json) found zero scratch and zero forbidden instructions in all ten kernels. No new kernel entered a pinned package.

| Variant | First trial 16K, µs | Repeat 16K, µs | Repeat 512, µs | Repeat 64, µs | Bonaire VGPRs |
|---|---:|---:|---:|---:|---:|
| Original | 41.42 | 22.50 | 5.71 | 2.52 | 9 |
| One head × four positions | 35.81 | 19.70 | 5.38 | 3.14 | 10 |
| Eight heads × one position | 15.88 | 9.82 | 4.01 | 2.59 | 21 |
| Eight heads × two positions | 15.42 | 9.62 | 4.37 | 3.32 | 44 |
| Eight heads × four positions | 16.03 | 9.16 | 5.89 | 5.09 | 44 |
| Eight heads × four contiguous positions | 16.24 | 9.22 | 5.92 | 5.08 | 44 |

HIP events surround 48 launches per variant. One warmup round precedes nine timed rounds with shuffled variant order. The table shows medians on a shared machine with different load levels. Four-position tiling improved the repeat by 0.66 µs over eight-head grouping at 16K but regressed by 0.15 µs in the first trial and increased VGPR demand. Favor the simpler eight-head grouped probe for an initial long-context comparison and keep the original score for short contexts. A full graph also spends time in the selector, value gather, merge and 40 expert stages.

## Reproduce

Run from the checkout root on compute with a C compiler and a fresh scratch `LAB` directory. The [native age test](../qualification/evidence/2026-12-21/loyal/fork-audit/tags.py) compiles [a metadata test](../qualification/evidence/2026-12-21/loyal/fork-audit/tags.c) separately. It preserves real slot spacing, copies four-byte identity tags in place of payloads and checks each returned offset. [All 504,320 selected IDs](../qualification/evidence/2026-12-21/loyal/fork-audit/tags.json) across both capacities matched on Strix. Native counters agreed with the simulation over 63,040 layer calls. This only tests placement. It skips storage, digest verification, payload copy time and GPU access.

~~~bash
E=qualification/evidence/2026-12-21/loyal
A="$E/fork-audit"
PYTHONPATH=. python3 "$A/readback.py" "$E/roles"
cc -std=c11 -O2 -Wall -Wextra -Werror -Icommon -Iengines/loyal common/hash.c "$A/input_test.c" -o "$LAB/input_test"
python3 "$A/embedding.py" "$E/roles" --native "$LAB/input_test"
python3 "$A/tags.py"
~~~

Use the [isolated Strix lab](../kernels/loyal-graph/README.md#reproduce-on-strix) with its pinned compiler, linker and HIP library. The offline check never exports a package.

~~~bash
for pair in loyal-graph-index/index loyal-graph-index/lab/grouped loyal-graph-index/lab/query_reuse/reuse
do
    python3 tools/compile/compile_lab.py "kernels/$pair.cl" --out "$LAB/${pair%/*}"
done
python3 -m references.loyal_gpu.query_reuse "$LAB" --offline
python3 -m references.loyal_gpu.query_reuse "$LAB"
~~~

The GitHub inventory used the repository forks API recursively, the branches endpoint for every public fork and recursive Git tree queries by SHA. The branch lists all fit one 100-entry page each. The same upstream tip and the same set of fork names, push dates and child counts were observed on a second pass. Branch names are snapshots. Use the recorded SHA for each source comparison.

## Integrated native checks

The [optional C placement policy](../engines/loyal/cache.c) and [input-row cache](../engines/loyal/input_rows.h) are implemented. The original LRU remains the GPU control. In the [full native schedule comparison](../qualification/evidence/2026-12-21/loyal/native/transfer-native.json) both policies produced byte-identical route arrays and all 54,133,760 logit values over the two independent prompts on Strix. The review pass used 6,094 file fills, 3,442 GPU reads and 16,203 writes with age-based replacement. The three-write difference from replay reflects rerouting in the native graph relative to the saved reference. No output changed between placements within that graph. Use [the comparison harness](../references/loyal_gpu/cache_compare.py) with the verified v2 source, derived cache, HIP module directory and evidence directory containing coding.json and review.json. Warmth and run order affect elapsed time.
