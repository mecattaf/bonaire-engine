# Four independent requests on one model

**A promising place to use four-way parallelism is inside one worker.** On the three development panels, a shared prefix, combined suffix processing, full cache retention and [verified syntax](PUPS-VERIFY.md) reduced logical expert bytes from 132.89 GB to 98.03 GB. That is 26.23% with all 1,084 output score digests and accepted router rankings unchanged. These 40 presentations include 12 requests tested at two effort levels. No PS4 or network timing follows from this result.

## What was measured

[The six release runs](../qualification/evidence/2026-12-21/loyal/morning/release.json) returned 256 slots to scored retention once no further layer-wide hold was possible. The [independent replay](PUPS-RESIDENCY.md) predicted every one of the 166 prefix, suffix and feedback phase counts. Measured counts matched all 166. A total of 154 improved, the rest tied. The 2,048-slot allocation did not grow.

The [file order study](PUPS-SEEK.md) then predicted which requests could share expert reads. The table shows actual application requests for 850,688-byte expert records, including the prefix once per process. All runs used the original Loyal v2 files and real model computations on Strix with synthetic telemetry.

| Panel | Original serial | Serial with slots returned | Tags with slots returned | Four suffixes and tags | Reduction from preceding column |
|---|---:|---:|---:|---:|---:|
| [Thinking off](../qualification/evidence/2026-12-21/loyal/morning/wave-off-1.json) | 44,811 | 41,083 | 40,235 | 33,281 | 17.28% |
| [Low effort](../qualification/evidence/2026-12-21/loyal/morning/wave-low-1.json) | 58,597 | 53,251 | 52,253 | 46,571 | 10.87% |
| [Specialist](../qualification/evidence/2026-12-21/loyal/morning/wave-specialist-1.json) | 52,805 | 48,508 | 47,619 | 35,381 | 25.70% |
| All | 156,213 | 142,842 | 140,107 | 115,233 | 17.75% |

For each group, [the checker](../engines/loyal/pups/wave_lab.py) verifies the prefix, combined suffix and individual decode counters. The C++ submission path hashes the ordered expert IDs, including reads for discarded proposals. All three native tag sequences match the independently predicted hashes. The program also compares each job's accepted router sequence and full vocabulary hashes to the original serial run. Hashes of speculative ranking files need not match between schedules because row order and discarded work differ.

The no-proposal counterpart was also run for all three panels.
[Off](../qualification/evidence/2026-12-21/loyal/morning/wave-off-0.json),
[low](../qualification/evidence/2026-12-21/loyal/morning/wave-low-0.json) and
[specialist](../qualification/evidence/2026-12-21/loyal/morning/wave-specialist-0.json)
requested 34,147, 47,559 and 36,407 records respectively. All three
reproduced the separate miss-order predictions. With the released slots,
grouping alone saved 24,729 of 142,842 reads. The tags then removed
another 2,880 of 118,113. The two optimizations interact.

### Sparse transition and partial groups

A separate [edge case](../qualification/evidence/2026-12-21/loyal/morning/wave-seam.json)
starts from 2,049 common IDs. Five tails have lengths 1, 2, 63, 64 and 1.
The fifth repeats the first after the other states, exercising a group
of four followed by a single active lane. Compare serial, a forced failed
proposal per job, and grouped execution with the same failures. All
accepted router ranks and full score digests agree for eight predictions
per job across the transition into sparse history. The shortened cap also
applies to discarded guesses. This fixture checks state separation and
rollback, with no task grade.

[Five refusals](../qualification/evidence/2026-12-21/loyal/morning/wave-negative.json)
cover an oversized tail, insufficient memory and admission withdrawal in `test-wave`.
The other two use `test-nested`, which requires a group of four and a suitable
common token prefix. Project identity is outside that test. The ordinary wave
also accepts partial groups. All five failures stopped before
a prediction. Reproduce in the private test directory with
`python3 -B -m engines.loyal.pups.wave_seam --run` and separately
`python3 -B -m engines.loyal.pups.wave_seam --negative`.

## Why this works

The same worker holds four related requests. It has already seen their complete input tokens. It computes the 374-ID shared prefix once, then processes the remaining inputs in groups of four. Each tail is at most 64 IDs. At each layer, the four actual routers choose independently. The [routed projection](../engines/loyal/pups/suffix_wave.h) combines uses of a given expert, splitting arithmetic into at most 64 token uses. A selected record that several jobs require is read once if absent. A shared file record is safe because it is immutable. No prompt or hidden-state values are averaged. There is no need to know a future generated token.

The ten ordinary attention layers share exact prefix KV. Each job saves its own additional FP16 rows, newly completed four-token index keys and partial index group. This matters because 374 ends midway through a group of four. Each job also preserves the Engram lookup history and convolution ring, and its own FP32 state for all 30 recurrent layers. The first job uses the original recurrent allocation. Later jobs keep private copies, installed by exchange. Each sequence generates to completion before the next starts. This avoids four simultaneous speculative rewind states. A different root prefix, a long suffix or dependent actions require a different schedule. Never run through a dependency on an earlier tool result.

## The memory limit is real

For a 374-ID prefix the experiment charges 3,440 MiB for the original runtime and system allowance, 16 MiB for six layer chunks, 80 MiB for grouped work, 68 MiB for the root branch point, 84 MiB for verification, 228 MiB for the extra job states and 1,661.5 MiB for 2,048 records. The total is **5,577.5 MiB**. A synthetic 5.5 GiB allowance leaves **54.5 MiB** beyond those charges. The largest observed process peak among the tag runs was 4,852,236 KiB. RSS is not total system use. The [page-cache analysis](PUPS-PAGE-LAB.md) examines a separate source of pressure.

A 16,300-ID shared prefix with 20 additional tokens and 64 reply tokens fits the sequence counter exactly. It does **not** admit this 2,048-slot grouped configuration under the same allowance. The conservative formula gives at most 1,471 slots there. That is an arithmetic bound, not a successful long shared-prefix trial. Keep the 16K context guard on every individual job. Count the template, history, tools and stop. The advertised active model size cannot guarantee space for another job.

The [verifier](../engines/loyal/pups/verify.cpp) is a private test program, with no route to a live agent or an attended build. It requires known files and validates every prefix ID. The three comparisons establish equivalence for these scheduler fixtures. Throughput, first answer latency, fairness, interactive cancellations and the value of waiting for a fourth independent request are separate questions. For a single waiting user, start the available job.

## Reproduce

Follow the [CPU crossover setup](PUPS-CPU-CROSSOVER.md) and supply the pinned source, bank and page metadata. From an empty results directory with the corresponding private `test-wave` link, run inside isolated compute

```sh
for panel in off low specialist
do
  python3 -B -m engines.loyal.pups.wave_lab "$panel" 1 --run
done
```

Mode 0 uses serial generation after the combined suffixes. The full verification driver also has a `--release` arm, which returns slots after shared prefill, and a `--joint` arm adding grouped prefix projections and four-row tiles. Use `python3 -B -m engines.loyal.pups.release_check` with the six `release-PANEL-MODE` result stems and matching serial and tag data. Keep inputs local and private. Receipts record counters and digests, with no generated reasoning or executable proposals.
