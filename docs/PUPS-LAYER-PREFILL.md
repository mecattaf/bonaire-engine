# Read each selected expert once during prefill

**On a 16,320-ID prompt, scheduling by layer reduced logical expert reads from 329.31 GB to 10.57 GB with both builds limited to 2,048 slots.** This includes 50 feedback positions. All 654,800 complete router rankings and all 51 output vocabulary hashes matched. The comparison ran with the real [LoyalAI v2 checkpoint](https://huggingface.co/LoyalAI/Pack-of-Pups/tree/0fd0bfd5114e9bb85a1423a2908c6eac22ccdc66) and synthetic admission on Strix. It does not measure PS4 speed, physical reads or long-context reasoning quality.

The [original preview](PUPS-NATIVE.md) remains the first attended path. A separate guarded CPU build implements the new schedule. Its source never changes weights, router choices or the precision of KV and recurrent state. A subsequent [grouped CPU comparison](PUPS-CPU-CROSSOVER.md) uses a separate guarded binary and manifest. Only the private lab allows varying the group width.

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

## Real C++ text without padding

The [source fixture](../engines/loyal/pups/layer_code.py) asks how many entries the protected queue starts with for mode 1 and 256 slots. This is a question about a constructor in a [specific revision](https://github.com/mecattaf/bonaire-engine/blob/6a6960e5dcb1b793ef0c052a0dc171349ddf695c/engines/loyal/pups/experts.h). Both inference paths actually used policy 2 and 2,048 cache slots. Each stopped after four predictions and answered `192` at all three lengths. The verifier regenerates the prompt from the pinned files, checks the complete ranking at every layer and position after reordering, and compares all vocabulary hashes.

| [Receipts](../qualification/evidence/2026-12-21/loyal/layer/code.json) | Prefill fills | Feedback fills | Total expert GB | Engram MB |
|---|---:|---:|---:|---:|
| 3,306 IDs, one file | 119,061 → 9,370 | 287 → 308 | 101.528 → 8.233 | 155.01 |
| 8,810 IDs, three files | 318,798 → 9,765 | 286 → 294 | 271.441 → 8.557 | 385.93 |
| 15,916 IDs, five files | 597,094 → 9,871 | 285 → 288 | 508.183 → 8.642 | 690.32 |

At the longest input all 636,760 router rankings agreed. Logical expert bytes fell 98.3%. The 690,315,264 Engram bytes were identical on both sides, nearly five times the 16,320-ID log fixture. Code locality and repeated log text exercise different parts of the system. Keep separate Engram counters as expert traffic falls. The question and relevant code were the same at every length. This verifies one lookup and arithmetic example. It cannot establish reliability on patches, a general context limit, or performance on a specific machine.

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

[Replay](../qualification/evidence/2026-12-21/loyal/layer/projection-counts.json) counts one weight decode for both projection stages per group of up to 64 uses of one expert. At 4,096 IDs, eight chunks have 48,641 group-distinct records, but require 57,811 passes after the cap. A full-prompt gather is a theoretical comparison and has no implementation here. The lab charges a conservative 12 MiB per grouped chunk plus 8 MiB beyond the layer reserve. Its memory allowance differs from the payload-only lower estimate in replay. The [subsequent preview](PUPS-CPU-CROSSOVER.md) fixes the width at the smaller of eight and the chunk count.

### Group execution and its price

The native [group verifier](../engines/loyal/pups/group_lab.py) found the same full router traces and full output hashes as the single-chunk reference. Its measured counts matched the separate replay. Each row below holds slot count fixed across widths. Each pair pays for the same number of logical fills and all 50 feedback positions. This experiment targets repeated decoding of cached weights.

| Input IDs | Slots | Passes for one chunk | Passes for eight | Saved | Feedback fills |
|---:|---:|---:|---:|---:|---:|
| [443](../qualification/evidence/2026-12-21/loyal/layer/checked-443.json) | 2,048 | 25,913 | 8,393 | 67.6% | 3,324 |
| [4,096](../qualification/evidence/2026-12-21/loyal/layer/checked-4096.json) | 2,048 | 225,649 | 57,811 | 74.4% | 3,062 |
| [16,320](../qualification/evidence/2026-12-21/loyal/layer/checked-16320.json) | 1,920 | 846,404 | 218,575 | 74.2% | 3,236 |

At 4,096, widths one, two, four and eight needed 225,649, 142,029, 89,221 and 57,811 passes. Their recorded MLP times were 184.23, 234.16, 135.50 and 162.42 seconds. At 16,320 the two grouped builds used 884.41 and 572.95 seconds in the MLP. These are single observations on a busy machine. The eight-chunk allowance is 104 MiB. The smaller long cache cost 156 additional feedback fills relative to the 2,048-slot ungrouped reference. Measure the complete task at comparable available memory before selecting a width.

### Reusing residual memory during generation

The [alternate cache](../engines/loyal/pups/experts.h) takes ownership of finished prompt states after the head calculation. Each complete 2 MiB chunk can hold two more 850,688-byte expert records. This changes neither prefill capacity nor the first result. The [four comparisons](../qualification/evidence/2026-12-21/loyal/layer/recycled.json) matched the reference traces and score hashes. Each counts 50 feedback steps.

| Input IDs | Slots before → after | Feedback fills before → after | Saved |
|---:|---:|---:|---:|
| 443 | 2,618 → 2,632 | 2,613 → 2,597 | 16 |
| 2,048 | 2,618 → 2,682 | 2,351 → 2,317 | 34 |
| 4,096 | 2,048 → 2,176 | 3,062 → 2,885 | 177 |
| 16,320 | 2,048 → 2,558 | 3,080 → 2,598 | 482 |

The long run saved 15.6% of feedback misses, about 410 MB. It held all 510 MiB of residual storage through generation. Just 413.75 MiB could hold records. Process peak increased from 4,967,448 to 5,034,844 KiB. A lifetime peak conceals the difference between prefill and generation residency. Compare phase-specific RSS, available memory and NFS counters before considering this for the console. The first build used type casts for FP16 loads from former float storage and compiled with strict aliasing disabled. The follow-up copies scale bits from byte offsets and rejects partial prefill widths before loading weights. It cannot be combined with the grouped build.

The [phase sampler](../engines/loyal/pups/recycle_phase.py) repeated three pairs on Strix with the corrected build. It compared all router rankings and all 51 vocabulary digests with the earlier layer references per pair. All matched. Partial widths were refused. It sampled process RSS asynchronously through smaps_rollup after outputs 1, 11, 26 and 41. The last sample shows the cost of retaining prefill storage during generation.

| Input IDs | Ordinary RSS in KiB | Recycled RSS in KiB | Added MiB |
|---|---:|---:|---:|
| 443 | 4,982,620 | 4,996,792 | 13.8 |
| 4,096 | 4,509,124 | 4,640,440 | 128.2 |
| 16,320 | [4,509,144](../qualification/evidence/2026-12-21/loyal/layer/layer-16320.json) | [5,032,436](../qualification/evidence/2026-12-21/loyal/layer/recycle-16320.json) | 511.0 |

This is a material cost. The longest pair used about 511 MiB more resident memory to save 410,031,616 requested bytes across 50 feedback steps. On a shared machine these samples exclude the separate cost of buffered file pages and cannot establish console capacity or elapsed time. Leave recycling out of the first comparison.

Three additional trials ended with status 143 on Strix. We kept the partial runs outside the comparison and restarted each from the beginning with separate records. The affected runs were width two at 4,096, width eight at 16,320 and recycling at 16,320. The results here use complete reruns. Interrupted work is a cost of the experiment.

## Guarded build and independent review

The [build script](../engines/loyal/pups/build.sh) with `PUPS_BUILD_LAYER=1` emits the separate guarded executable `pups-layer-trial`, two mock test links of the same object and isolated lab tools. `PUPS_BUILD_GROUP=1` additionally compiles the grouping experiment. Use the [Jaguar build environment](PUPS-NATIVE.md) and an empty build directory on compute. All positive experiments run inside the private runtime wrapper. Never transfer `test-*`, object files or mock telemetry to a console.

The [December 22 preview](https://github.com/mecattaf/bonaire-engine/releases/tag/pups-layer-linux-jaguar-preview-20261222) has a separate [archive manifest](../qualification/evidence/2026-12-21/loyal/layer/drop/SHA256SUMS) pinning one guarded executable, its [instruction audit](../qualification/evidence/2026-12-21/loyal/layer/drop/pups-layer-trial-audit.json), three ID inputs, the model checksum file and operating instructions. Archive SHA-256 `039f648199e075679a0c57e6d7f2715eb851875f7163309dc4ab0ea4b50bb3e9`. Verify the signed source commit and hashes independently. The release tag is a distribution pointer. No model or boot files are present. No console installation occurred.

The [original attended procedure](PUPS-ADMISSION.md) remains mandatory. Only after the original storage and CPU stages and a separate review, use an independent candidate directory. For each admitted stage capture one prediction, with a new observer and full begin/end coverage. Use [the same recording procedure](../qualification/pups_check/README.md#verify-the-recorded-time-window) with stage names `layer-one`, `layer-coding` and `layer-443`. Use an absolute verified lease. Preserve the actual exit status. Stop on any mismatch or refusal. Neither synthetic link nor any previous lease is usable for admission.

```sh
# Offline only. INPUT is one, coding or 443. CANDIDATE is the separate extracted directory.
python3 -B qualification/pups_check/layer.py "${INPUT:?}" "${RESULT:?}" \
  --trials "${CANDIDATE:?}" --intervals "${INTERVALS:?}"
```

The [separate checker](../qualification/pups_check/layer.py) requires time coverage unconditionally. It compares counters, printed logits and IDs for a single prediction only. The first 443-ID output is a tool marker, and no call may be executed. A scope header cannot establish provenance. In particular, the mock links use the same header as the guarded binary. Review binary identity and execution evidence independently. The checker grants no permission to proceed.

## Comparing exactly the same seven chunks

The two shared short fixtures each fit in one chunk. For the later seven-chunk comparison, both binaries can consume the candidate's identical `443.u32`. The [offline profile table](../qualification/pups_check/README.md#the-separate-seven-chunk-comparison) keeps their release checks, stage stamps and result identities separate. The original executable has a different number of cache slots depending on observed free memory. At 2,048 slots its first prediction used 14,054,216,448 logical expert bytes compared with 6,540,940,032 for the candidate. The earlier 443-ID table includes another 50 feedback steps at 2,618 slots.

We rebuilt [the original sources](https://github.com/mecattaf/bonaire-engine/tree/b7eb3d61520e1156c50cd2c50033b9183ab4aafb). Its guarded executable matched the December 21 release digest. Only its synthetic Strix link ran positive cases. [Four original runs](../qualification/evidence/2026-12-21/loyal/layer/control443.json) matched the new reference's entire first-prediction ranking trace, printed top five and [policy replay](../engines/loyal/pups/baseline443.py) at 256, 2,048, 2,618 and 2,701 slots. The 3,841-entry replay is a calculated reference across possible capacities. Four matched examples do not establish numerical identity everywhere. The offline checker stops on any discrepancy.

### Independent policy replay

The [metadata test](../engines/loyal/pups/test_policy443.cpp) compiled against the original December 21 `experts.h`. It replays the 443-position router rankings through the actual admission, hit, retirement and insertion methods. An isolated linker wrapper omits the copy of the placeholder payload. No cached value is consumed. [All 3,841 capacities](../qualification/evidence/2026-12-21/loyal/layer/metadata443.json) returned the same counts as the Python replay. These are policy decisions given a fixed trace. Only the four capacities above were checked by running the original model graph.

To repeat this on compute, use the December 21 build folder with its generated `layout.inc`, the original source include paths, musl C++17 and the Jaguar flags in that revision's build script. Compile the new standalone test file with `-fno-builtin-memcpy -Wl,--wrap=memcpy -static -s`. Never link that file into an engine. Feed the original one-prediction `PUPS_RANKS` stderr as binary stdin after verifying its SHA-256 against the metadata receipt. The program validates every permutation and the number of requests. The output has one decimal slot count and hit count per line. Its digest is also checked in the receipt tests.

## Reproducing the laboratory comparisons

All of these steps are compute-only with synthetic admission. Start from the [prepared native files](PUPS-NATIVE.md#reproduction-on-compute). Use the runtime wrapper on the compute target, the same source revision, compiler, Python dependencies and a fresh output directory per experiment. Keep `PYTHONPATH` pointed at the absolute repository root. Enable `PUPS_BUILD_LAYER=1`. Additional independent test links use `PUPS_BUILD_GROUP=1`, `PUPS_BUILD_RECYCLE=1` or `PUPS_BUILD_FIRST_TOUCH=1`. The [cold-loader study](PUPS-COLD-BUFFERS.md) has its own flags and checks.

1. Prepare `stripe/N.u32` by rendering the [window fixture](../references/loyal_memory/window.py) with the pinned tokenizer, template and source. Pass zero to fixture() for the 443-ID case. Use the actual target for the three padded prompts. Compare the bytes and ID count to [the prompt digests](../qualification/evidence/2026-12-21/loyal/effort/window.jsonl). Store signed or unsigned 32-bit IDs in little-endian order.
2. Within `stripe` every instrumented arm uses `PUPS_SCORES=1 PUPS_RANKS=1 PUPS_SLOTS=S` with the numeric value of S. Arguments after the executable are `../source .. mock N.u32 64`. Save stdout to `ARM-N.jsonl` and stderr to `ARM-N.ranks` in new files. Check status separately before reviewing any output. Use `test-pups` for `cold` with 2,618 slots at 443, 2,048 and 16,320 inputs, and 2,048 slots at 4,096 inputs. The 16,320 case adds a 2,048-slot `matched` run using the same binary. `test-layer` uses `PUPS_LAYER_CHUNKS` of 1 for `small`, 8 for `middle` and ceil(N/64) for `layer`. Use the actual arm lists and capacities recorded in `check-N.json`. Run `python3 -B -m engines.loyal.pups.layer_lab . PATH_TO_WINDOW_JSONL N check-N.json ARMS...`.
3. For `test-group` use the full layer width and `PUPS_GROUP` of 1, 2, 4 or 8 with slots as in the table. Give the files stems `group-N-WIDTH`. The [group verifier](../engines/loyal/pups/group_lab.py) expects `../group-build/test-group`. The original [recycling verifier](../engines/loyal/pups/recycle_lab.py) pins the earlier `../recycle-build/test-recycle` from [35bb26c](https://github.com/mecattaf/bonaire-engine/tree/35bb26c2a700b4fcf049241fbf68d2d7c8943416). That arm uses full width and the layer reference slots with stems `recycle-N-SLOTS`. Output JSON contains digests of the original receipts. Timings and raw JSON hashes vary between reruns.
4. For the C++ fixture, export the five files listed by [layer_code.py](../engines/loyal/pups/layer_code.py) at its pinned revision to `code-tests`. There run `python3 -B -m engines.loyal.pups.layer_code . ../source`. Use unit counts 1, 3 and 5 in place of N for filenames, the generated prompt lengths for calculating width, 16 predictions instead of 64, and 2,048 slots throughout. Capture `pups-N` and `layer-N` with both instruments enabled. Add `--report code.json` to the preparation command to verify, with the two test binaries in `../layer-build`. No tools run and no generated code executes.
