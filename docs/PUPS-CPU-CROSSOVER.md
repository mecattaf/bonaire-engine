# Which changes survive a full Pups run?

**Start with the original guarded preview. Keep the grouped build for a later matched comparison.** On Strix the switch from chronological 64-ID chunks to grouped layer-major processing reduced the median paired prompt time by 35.79% on the 443-ID fixture. It moved the cost of feedback in the other direction. The result belongs to this CPU test with local verified files, a shared machine and synthetic admission. It is not a Jaguar clock estimate, an HDD result or evidence of GPU execution.

## What was measured

Every row below compares 6 matched rounds. Each round visits three binaries in a different order. Across six rounds every permutation occurs once, so each binary appears twice in each position. The process is fresh, the expert cache starts empty and the OS file cache is uncontrolled. CPUs 8–15 were selected on the same compute host. Concurrent experiments can change core contention, boost and memory bandwidth. Do **not** multiply percentages across studies.

The [driver](../engines/loyal/pups/crossover.py) pins each binary and the original prompt, asks for 64 predictions and stops at 51 including the end marker. Each run checks all 51 complete vocabulary hashes as one ordered digest, every raw router ranking against the reference order, positions, expert accounting and Engram bytes. All 54 observations use 2,048 expert slots, FP16 KV, FP32 recurrent state, the original packed weights and no sampling. Extra workspace is charged separately. This isolates computation at fixed cache capacity. Real admission adjusts the cache size instead.

| Study and change | Prompt reduction | Feedback reduction | Prompt + feedback reduction | With load | Faster combined rounds |
|---|---:|---:|---:|---:|---:|
| [Order](../qualification/evidence/2026-12-21/loyal/morning/order.json) · original → layer | 25.63% | −3.15% | 17.11% | 15.95% | 6/6 |
| Layer → grouped | 14.06% | 0.83% | 9.09% | 8.29% | 6/6 |
| Original → grouped | 35.79% | −1.38% | 24.49% | 22.68% | 6/6 |
| [Linux reads](../qualification/evidence/2026-12-21/loyal/morning/stage.json) · layer → private staging | 0.86% | 1.56% | 1.07% | 1.04% | 5/6 |
| Layer → private staging + pointer exchange | 2.02% | 1.01% | 1.73% | 1.62% | 5/6 |
| [Projection](../qualification/evidence/2026-12-21/loyal/morning/optimized.json) · grouped → four rows | 5.85% | −3.26% | 5.64% | 5.43% | 4/6 |
| Grouped → four rows + staging + exchange | 10.31% | 7.99% | 12.25% | 11.64% | 6/6 |
| Four rows → four rows + staging + exchange | 2.41% | 11.54% | 6.50% | 5.52% | 5/6 |

For each round take one minus new elapsed divided by old elapsed for the same set of phases. Report the median of those ratios. Negative means slower. Prompt time includes the first score vector and feedback includes 50 subsequent steps. These internal timers exclude process startup, final teardown and some checks outside the timed regions. Control prompt medians for the same grouped build were 14.12 and 27.77 seconds in different studies. That is a warning against comparing separate records as if paired. Six rounds on one prompt do not support a population claim.

## What the CPU actually does

1. **Read fewer records.** The [layer plan](PUPS-LAYER-PREFILL.md) retains the current pack through the entire prompt. It requests 7,689 expert records to process 443 positions. Grouping additionally combines use of the same expert across subchunks. It reduces distinct computational requests from 25,913 to 7,689 with identical prefill file bytes. The arithmetic still splits long groups into at most 64 uses, leading to 8,393 projection batches. Counting a cached expert once does not make all its arithmetic free.
2. **Reuse activation loads.** The [four-row projection](../engines/loyal/pups/simd/tile.h) shares an input vector across four output rows and preserves the original two accumulator chains per row. A singleton falls through to the existing implementation. The largest tile is 32 KiB of private FP32 scratch. The [microbench](../engines/loyal/pups/simd/test_tile.inc) checks trit phases, tail rows, misalignment and actual records. [Recorded trials](../qualification/evidence/2026-12-21/loyal/morning/tiles.jsonl) cover 16 samples, widths 512 and 2,048, seven batch sizes and eight rounds. At batch 64 the four-row ratios over the earlier kernel were 1.56× and 1.84×. Two rows won some smaller comparisons. The full-job effect was much smaller. Check Jaguar cache pressure before making this a default.
3. **Avoid two memory copies.** [Private staging](PUPS-LINUX-LAB.md) authenticates directly into unpublished destinations. The owner can swap a verified pointer into the cache and give its previous allocation to the next reader. The two allocations stay owned through shutdown. There is still a kernel-to-userspace copy, and neither change reduces bytes requested from storage. This code stays in private test links. Simplicity and limited standalone gain favor measuring the grouped order first.

## The guarded comparison

The [seven-file manifest](../qualification/evidence/2026-12-21/loyal/morning/drop/SHA256SUMS) pins a separate [grouped CPU preview](https://github.com/mecattaf/bonaire-engine/releases/tag/pups-group-linux-jaguar-preview-20261222). Archive SHA-256 is `4fdb14f7e76df102ed7215c9d6731aa8b0b1cac9e9ddc25851e6cd57453def90`. The archive has no weights. Its only program uses a fixed group width of `min(8, ceil(prompt / 64))` with four-row projections and ordinary verified buffered reads. It neither links the mock sensor functions nor exposes lab slot overrides. It refuses a non-absolute lease path and any extra option. Reply space includes the last ID. The original and layer previews remain unchanged.

On the synthetic 5.5 GiB budget, a [443-ID private test](../qualification/evidence/2026-12-21/loyal/morning/fixed-group-443.json) charged 3,550 MiB before expert slots. That left 2,566 slots versus 2,679 in the earlier [layer test](../qualification/evidence/2026-12-21/loyal/layer/candidate.json). Both requested 7,689 prefill records. The group test needed 2,669 subsequent fills versus 2,514. The 155 additional records cost 131,856,640 logical bytes. A slower connection or repeated generation can erase a compute win.

The [memory tests](../qualification/evidence/2026-12-21/loyal/morning/fixed-group-limits.json) check one byte below the admission threshold, exact slot boundaries and the 4,096 cap. A [private test link](../engines/loyal/pups/test_group_trip.c) held the third real eight-record batch until the monitor observed a simulated hot sensor. It [exited 40 without a prediction](../qualification/evidence/2026-12-21/loyal/morning/fixed-group-trip.json). The [static audit](../qualification/evidence/2026-12-21/loyal/morning/drop/pups-group-trial-audit.json) inspected 88,085 host instructions. Neither a static scan nor the private telemetry link establishes device readiness.

Follow [admission](PUPS-ADMISSION.md), the [drop instructions](../qualification/evidence/2026-12-21/loyal/morning/drop/README.md) and [receipt checker](../qualification/pups_check/README.md). Use one prediction per reviewed stage. The first 443 prediction is expected to have **zero** cache hits in the grouped build. Seeing 18,224 hits would identify the earlier layer-only schedule. Both make the same number of logical cold reads. Preserve the observed NFS read size, server bytes, peak memory, faults and thermal coverage. Compare matched request order, admission and ever-warm versus first access separately. Stop on any refusal or missing observation.

## Longer fixtures

The same [fixed object](../qualification/evidence/2026-12-21/loyal/morning/fixed-group-16320.json)
completed the maximum 16,320 input IDs with a reserved 64-ID reply and the expected 51 predictions on synthetic telemetry. It admitted 1,940 expert slots, used 9,343 prompt fills and 3,200 feedback fills. The printed top-five rows matched the earlier reference. A separate [instrumented four-row run](../qualification/evidence/2026-12-21/loyal/morning/long-16320-T.json) matched all 654,800 raw layer rankings and the full score digests with 1,920 slots.

At 4,096 IDs the [grouped control](../qualification/evidence/2026-12-21/loyal/morning/long-4096-C.json), [four rows](../qualification/evidence/2026-12-21/loyal/morning/long-4096-T.json) and [four rows plus staged exchange](../qualification/evidence/2026-12-21/loyal/morning/long-4096-Z.json) preserved all scores, ranks and expert counters. There is only one measurement of each, interleaved with other heavy work. In particular the combined variant took **more** prompt time than the grouped control in this observation, 403.50 versus 400.85 seconds. Keep the six-round result confined to its own prompt. [Growth](PUPS-GROWTH.md) and [Engram](PUPS-SWEEP.md) have their own memory and traffic studies.

## Reproduce in a separate compute workspace

Use the [Jaguar build environment](PUPS-NATIVE.md), verified Loyal v2 files and [layer fixtures](PUPS-LAYER-PREFILL.md). The [script](../engines/loyal/pups/build.sh) accepts `PUPS_BUILD_LAYER=1 PUPS_BUILD_GROUP=1 PUPS_BUILD_EXPERIMENTS=1 PUPS_BUILD_FIXED_GROUP=1`. Build in an empty directory inside the isolated runtime, outside the source tree. Use GCC 16.2 targeting static musl, `-march=btver2` and the script's exact flags. Only `pups-group-trial` belongs in the candidate drop. Never deploy a test link.

With the checkout on `PYTHONPATH` use sibling directories `source`, `bank`, `emb`, `pages`, `stripe` and `all-rows`. The last contains the pinned A, B and C baselines. The current directory holds the new test links and unique result stems. In the isolated compute runtime run

```sh
for design in order stage optimized
do
  python3 -B -m engines.loyal.pups.crossover "$design" --run
done
for key in one coding limits trip 443 4096 16320
do
  python3 -B -m engines.loyal.pups.fixed_group "$key" --run
done
```

The second loop also needs the fixed object and test links, the guarded binary for refusals only, and the original `one.u32` and `coding.u32` in the working directory. Fixed-object verification checks every printed top five, counters and bounded peak. Full rank and score equivalence uses the separate instrumented links. For a fresh long projection check use `python3 -B -m engines.loyal.pups.long_group 4096 T --run` with the earlier grouped raw traces available. Repeating changes wall times, instruction-placement counters and log hashes.
