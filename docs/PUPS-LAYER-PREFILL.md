# Read each selected expert once during prefill

**On a 16,320-ID prompt, scheduling by layer reduced logical expert reads from 329.31 GB to 10.57 GB with both builds limited to 2,048 slots.** This includes 50 feedback positions. All 654,800 complete router rankings and all 51 output vocabulary hashes matched. The comparison ran with the real [LoyalAI v2 checkpoint](https://huggingface.co/LoyalAI/Pack-of-Pups/tree/0fd0bfd5114e9bb85a1423a2908c6eac22ccdc66) and synthetic admission on Strix. It does not measure PS4 speed, physical reads or long-context reasoning quality.

The [original preview](PUPS-NATIVE.md) remains the first attended path. A separate guarded CPU build implements the new schedule. Its source never changes weights, router choices or the precision of KV and recurrent state. Only the private lab build can experiment with grouping multiple chunks inside one projection.

## What changes in memory

The original CPU path finishes all 40 layers for a 64-token chunk before starting the next. The new [prefill function](../engines/loyal/pups/layer_prefill.h) saves the input states, finishes layer zero for every chunk in order, and repeats for each successive layer. Each dense operation, recurrent step, attention update and lexical lookup still sees a chronological sequence of at most 64 positions. No step can see a future key. Feedback uses the existing append function.

At a layer, all possible choices fit in **256 records**. Retain the ones the router actually selects. Count all 256 against the [expert cache](../engines/loyal/pups/experts.h) even when fewer are needed. At the final chunk, trim that layer to its share of the remaining slots using the existing scores. Complete hit computations before retirement, and verify misses before first use. On feedback the cache moves to global LRU with all slots available. For a cold complete prompt the number of application reads reaches the number of distinct selected layer/expert pairs. That is a lower bound for this record layout and empty initial application cache.

A 64-position residual holds 64 × 8,192 FP32 numbers, or 2 MiB. The [fixed build](../engines/loyal/pups/trial.cpp) charges every chunk, including the first, plus 4 MiB. It starts with the smaller initial available-memory reading, retains 432 MiB for the system and charges another 3,008 MiB for the unchanged runtime, state and workspace. Its slot count is

```text
chunks = ceil(prompt / 64)
extra  = (2 × chunks + 4) MiB
slots  = min(4096, floor((available − 3440 MiB − extra) / 850688 bytes))
```

Below 512 slots it refuses. The 256 temporary slots are within that number. Keep the **entire rendered prompt plus the requested reply within 16,384 IDs**, including system, templates, history, tools and stop. A 64-ID reserve leaves 16,320. The low-level binary only feeds back the first 63 of 64 predictions. The host contract reserves the final ID too.

## Matched trials

Each row uses the same slot limit on both sides. One [tool-history fixture](../references/loyal_memory/window.py) changes the length of a synthetic distractor log. Greedy generation produced a correctly formed request for the earlier result in 51 IDs, including stop. These are four lengths of a single problem. No tools were executed.

| Prompt | Slots | Normal → new prefill fills | Feedback fills | Total expert GB | Extra reserve |
|---:|---:|---:|---:|---:|---:|
| [443](../qualification/evidence/2026-12-21/loyal/layer/check-443.json) | 2,618 | 14,559 → 7,689 | 2,592 → 2,613 | 14.590 → 8.764 | 18 MiB |
| [2,048](../qualification/evidence/2026-12-21/loyal/layer/check-2048.json) | 2,618 | 50,570 → 8,838 | 2,351 → 2,351 | 45.019 → 9.518 | 68 MiB |
| [4,096](../qualification/evidence/2026-12-21/loyal/layer/check-4096.json) | 2,048 | 111,428 → 9,041 | 3,044 → 3,062 | 97.380 → 10.296 | 132 MiB |
| [16,320](../qualification/evidence/2026-12-21/loyal/layer/check-16320.json) | 2,048 | 384,046 → 9,343 | 3,059 → 3,080 | 329.306 → 10.568 | 514 MiB |

GB is decimal. Every fill is 850,688 bytes. The table excludes fixed model loading, input embeddings, Engram and filesystem overhead. At 16,320, both paths requested 139,096,064 Engram bytes. With an unchanged read schedule a bigger expert cache can help greatly. The ordinary **2,618-slot** control used 251.54 GB there and 77.15 GB at 4,096. Against that original long control the new schedule still saved 95.8% despite surrendering 570 slots, and paid for 631 additional feedback misses. An unrelated improvement in network traffic cannot be added to this figure.

The negative controls matter. At 4,096, moving only one chunk per layer and charging the 256-slot reserve increased total volume to 107.26 GB. Eight chunks per layer used 33.41 GB. Processing all 64 reached 10.30 GB. At 16,320 the one-chunk variant rose to 368.82 GB. **Do not deploy the reserve alone.** Short jobs fitting one chunk cannot show a cross-chunk reduction. For repeated small requests, [reuse of an exact shared prefix](PUPS-DECISIONS.md#reuse-the-common-instructions-once) did most of the work.

[The verifier](../engines/loyal/pups/layer_lab.py) validates 256-way permutations, restores chronological order including partial tails, recomputes counts from top-eight selections and checks each normalized trace hash and the sequence of full output hashes. This covers the 2,051 sparse index transition, a partial chunk, and output feedback. Equality at observed positions leaves untested prompts and other backends open. Timings on shared Strix CPUs are retained as diagnostics. For example, the long layer run still spent 1,219.91 seconds in prefill despite just 6.55 seconds of exposed expert wait. Data movement alone cannot predict throughput.

## What a smaller memory budget changes

The [same compiled fixed object](../qualification/evidence/2026-12-21/loyal/layer/candidate.json) linked to private fake lease and sensor functions reproduced every printed top-five ID and score at 1, 54, 443 and 16,320 inputs. At a synthetic 5,905,580,032 bytes available it selected 2,694, 2,694, 2,679 and 2,068 slots respectively. The long trial used 10.549 GB of expert reads. Full router and vocabulary tracing is available only in the instrumented build above.

A second [private test link](../engines/loyal/pups/layer_memory.py) injected available-memory values into that object. The [cut-point checks](../qualification/evidence/2026-12-21/loyal/layer/boundaries.json) rejected one byte below the floor at 1, 54, 443 and 16,320 positions, checked the exact 512 to 513 slot transition and the 4,096 ceiling, and ran the three shorter fixtures at 512 slots. The 16,320 floor is **4,369.375 MiB**, with no measurement of a full run at that floor. This tests arithmetic. The Strix host had more physical memory and no artificial cgroup limit.

[Three 443-ID runs](../qualification/evidence/2026-12-21/loyal/layer/residency.jsonl) used the same private fixed object and the [paired Linux sampler](../qualification/pups_probe/MEMORY.md). Every printed top five matched across 51 predictions.

| Slots | Peak KiB | Prefill fills | Feedback fills | Total expert GB |
|---:|---:|---:|---:|---:|
| 512 | 3,235,376 | 7,689 | 10,494 | 15.468 |
| 2,048 | 4,511,112 | 7,689 | 3,324 | 9.369 |
| 2,679 | 5,035,888 | 7,689 | 2,514 | 8.680 |

The small cache made feedback over four times as expensive in requests as the largest. It also kept peak process RSS low. This is the practical tension behind the advertised active-set figure. The 512-slot result even exceeds the ordinary 2,618-slot control's total volume. [One-second sampling](../engines/loyal/pups/layer_residency.py) found no swap or anonymous huge pages for these processes, and no direct reclaim in the sampled global intervals. Other jobs were running. Collection itself took an aggregate 9.6–10.3 seconds per run. Use the inexpensive global diagnostic first, and treat rollups as intrusive. No evidence here justifies forcing huge pages or evicting OS cache.

## A second computation experiment

Holding the packed record avoids a read. Executing a new chunk still decodes its ternary weights. The optional [grouped lab](../engines/loyal/pups/experts.h) keeps chronologically computed routed inputs and probabilities for up to eight chunks. It batches positions by actual selected expert, splits more than 64 uses into consecutive sub-batches, and scatters each output back to the original token and top-eight slot before summation. The shared path and router still use their original chunk shapes. No speculation, pruning or extra quantization is involved.

[Replay](../qualification/evidence/2026-12-21/loyal/layer/projection-counts.json) counts one weight decode for both projection stages per group of up to 64 uses of one expert. At 4,096 IDs, eight chunks have 48,641 group-distinct records, but require 57,811 passes after the cap. A full-prompt gather is a theoretical comparison and has no implementation here. The lab charges a conservative 12 MiB per grouped chunk plus 8 MiB beyond the layer reserve. Its memory allowance differs from the payload-only lower estimate in replay. No grouped binary is distributed.

## Guarded build and independent review

The [build script](../engines/loyal/pups/build.sh) with `PUPS_BUILD_LAYER=1` emits the separate guarded executable `pups-layer-trial`, two mock test links of the same object and isolated lab tools. `PUPS_BUILD_GROUP=1` additionally compiles the grouping experiment. Use the [Jaguar build environment](PUPS-NATIVE.md) and an empty build directory on compute. All positive experiments run inside the private runtime wrapper. Never transfer `test-*`, object files or mock telemetry to a console.

The [archive manifest](../qualification/evidence/2026-12-21/loyal/layer/drop/SHA256SUMS) pins one guarded executable, its [instruction audit](../qualification/evidence/2026-12-21/loyal/layer/drop/pups-layer-trial-audit.json), three ID inputs, the model checksum file and operating instructions. Archive SHA-256 `039f648199e075679a0c57e6d7f2715eb851875f7163309dc4ab0ea4b50bb3e9`. Verify the signed source commit and hashes independently. The release tag is a distribution pointer. No model or boot files are present. No console installation occurred.

The [original attended procedure](PUPS-ADMISSION.md) remains mandatory. Only after the original storage and CPU stages and a separate review, use an independent candidate directory. For each admitted stage capture one prediction, with a new observer and full begin/end coverage. Use [the same recording procedure](../qualification/pups_check/README.md#verify-the-recorded-time-window) with stage names `layer-one`, `layer-coding` and `layer-443`. Use an absolute verified lease. Preserve the actual exit status. Stop on any mismatch or refusal. Neither synthetic link nor any previous lease is usable for admission.

```sh
# Offline only. INPUT is one, coding or 443. CANDIDATE is the separate extracted directory.
python3 -B qualification/pups_check/layer.py "${INPUT:?}" "${RESULT:?}" \
  --trials "${CANDIDATE:?}" --intervals "${INTERVALS:?}"
```

The [separate checker](../qualification/pups_check/layer.py) requires time coverage unconditionally. It compares counters, printed logits and IDs for a single prediction only. The first 443-ID output is a tool marker, and no call may be executed. A scope header cannot establish provenance. In particular, the mock links use the same header as the guarded binary. Review binary identity and execution evidence independently. The checker grants no permission to proceed.
