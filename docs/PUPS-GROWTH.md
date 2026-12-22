# Expert cache growth after prefill

On a 16,320-ID prompt, restoring the prefill allowance to the feedback cache
saved **649 expert record reads over 50 feedback positions** in a private Strix run.
That saves 552,096,512 logical bytes, 20.28% of feedback and 5.17% of the
whole request. A single-prediction run gains nothing. The
[trace predictions](../qualification/evidence/2026-12-21/loyal/residency/growth.json)
matched the original and expanded cache counts at all three lengths.
Elapsed PS4 time, disk and network traffic and device admission remain
unknown. The operator binaries are unchanged.

## Comparison

The [replay](../engines/loyal/residency/growth.py) uses the synthetic
5.5 GiB budget, 850,688 bytes per slot and the same 3,440 MiB base including
the system allowance. With N prompt IDs and C equal to ceil(N/64), the
[fixed group policy](../engines/loyal/pups/fixed_group.py) adds
2C + 4 MiB for residuals and 12 × min(C, 8) + 8 MiB for grouped work.
The remaining bytes determine the initial slot count. All variants start
with the same cache, scores and order for each prompt.

| Prompt IDs | Initial slots | Prompt fills | Fixed feedback fills | Full growth feedback fills | Saved across both phases |
|---:|---:|---:|---:|---:|---:|
| 443 | 2,566 | 7,689 | 2,669 | 2,524 | 1.40% |
| 4,096 | 2,411 | 9,041 | 2,621 | 2,408 | 1.83% |
| 16,320 | 1,940 | 9,343 | 3,200 | 2,551 | 5.17% |

Only after prefill returns, and only if there is another input, let
the global least-recently-used queue grow to 2,701 slots. The original
records stay put. Extra space fills on demand. The 256 slots set aside
for the active layer were already available at feedback in the fixed run.
Counting them again would overstate the benefit.

| Prompt IDs | New slots | New payload bytes | First feedback position with different fills | Cumulative saved fills after 8 / 16 / 32 / 50 |
|---:|---:|---:|---:|---:|
| 443 | 135 | 114,842,880 | 7 | 4 / 34 / 84 / 145 |
| 4,096 | 290 | 246,699,520 | 6 | 6 / 39 / 105 / 213 |
| 16,320 | 761 | 647,373,568 | 5 | 16 / 71 / 338 / 649 |

**Interpretation.** Savings depend on later reuse. At eight feedback
positions even the longest prompt saves only 16 fills. The 50-position
case gives a stronger reason to test growth, especially under constrained
I/O. The three lengths use the same style of task, each with a single
greedy continuation. They cannot establish a typical workload or which
length merits enabling growth in production.

## Check on the complete graph

The [instrumented trial](../engines/loyal/pups/reclaim_lab.py) used a second byte
allocation after all prompt-only work left scope. It retains each original
slot address, tracks the two allocations separately and issues no downloads
during the transition. A guard checks the lowest sampled available memory
before allocation and again before publishing the slots. The second check
still charges the entire new slab because its pages can be lazy. The guard
can refuse a previous dip even if memory later recovers.

| Input | Original fixed build | Instrumented growth | Peak before growth, KiB | Process peak, KiB |
|---:|---|---|---:|---:|
| 443 | [2,669](../qualification/evidence/2026-12-21/loyal/morning/fixed-group-443.json) | [2,524](../qualification/evidence/2026-12-21/loyal/morning/reclaim-443.json) | 4,780,516 | 5,053,748 |
| 4,096 | [2,621](../qualification/evidence/2026-12-21/loyal/morning/fixed-group-4096.json) | [2,408](../qualification/evidence/2026-12-21/loyal/morning/reclaim-4096.json) | 4,907,224 | 5,053,584 |
| 16,320 | [3,200](../qualification/evidence/2026-12-21/loyal/morning/fixed-group-16320.json) | [2,551](../qualification/evidence/2026-12-21/loyal/morning/reclaim-16320.json) | 4,923,132 | 5,053,900 |

The fixed object used private telemetry links. Its printed top-five rows
and byte counters matched the expected control. The instrumented trials
matched the complete 51-score digest and router rankings for each length
against the locked graph. The 16,320 trace alone covers 654,800 layer
rankings. Both used the same Engram byte volume. The aggregate
feedback fill counts agree with the trace replay. Time inside the
transition occurs before the feedback step timer. Only process wall time
includes the entire transition and the trials were not paired for speed.

[Negative controls](../qualification/evidence/2026-12-21/loyal/morning/reclaim-0.json)
include both one-ID overruns of the shared 16,384 input-plus-output limit,
a slot override, incompatible width, thermal withdrawal and one byte short
after allocation. Both transition refusals exit 40 after the initial
prediction, before reporting capacity or consuming another token. The
overrun and post-allocation tests were added after code review. All three
lengths were repeated on the stricter binary.

See the [shared file-page calculation](PUPS-PAGE-GROWTH.md) before choosing
a real memory split. In particular leaving 64 MiB more unassigned is worth
testing on the long case before attempting full growth.

## What else could use the released space?

* Leaving 64 MiB more unassigned as a sensitivity check gives 2,623
  slots and 2,620 / 2,460 / 2,594 feedback fills. On the longest trace
  that retains 606 of 649 avoided reads. This is an illustrative budget,
  with no safety threshold implied.
* [Earlier recycling](../engines/loyal/pups/recycle_lab.py) stores records
  in whole slots inside retired FP32 chunks. At the grouped starting
  capacities the same packing rule adds 14 / 128 / 510 slots and gives
  2,655 / 2,520 / 2,700 fills. This is a hypothetical packing comparison.
  The actual recycle binary used ungrouped prefill, initial capacities
  2,618 / 2,048 / 2,048 and ended at 2,632 / 2,176 / 2,558.
  [Those measurements](../qualification/evidence/2026-12-21/loyal/layer/recycled.json)
  saved 16 / 177 / 482 reads against their own controls. Mixing starting
  capacities would change score decay, the trim and the LRU handoff.

Full growth leaves 770,304 bytes unassigned outside the base and slot
budget. A new contiguous byte allocation can fail. Freed buffers can
remain resident, and an allocation can succeed before first touch.
Check the independent gate, process high-water mark, available memory,
reclaim, swap and errors while filling slots. Account for transition time,
including memory checks, in any timing comparison. A minimum maintained
across the entire prefill can conservatively reject growth even when a
later sample has recovered. Never bypass that refusal.

## Reproduction and limits

The [tests](../tests/test_loyal_growth.py) check the existing fixed
[443](../qualification/evidence/2026-12-21/loyal/morning/fixed-group-443.json)
and [4,096](../qualification/evidence/2026-12-21/loyal/morning/fixed-group-4096.json)
summaries. The optional private trace test regenerates the predictions
and verifies every one of 300 feedback deltas against earlier layer and
recycle runs. All five tests passed in the isolated Strix session.

For a full repeat use the [CPU setup](PUPS-CPU-CROSSOVER.md) and its
private `test-reclaim` binary in a new directory. Invoke
`python3 -B -m engines.loyal.pups.reclaim_lab N --run` for N equal to
0 (refusals), 443, 4096 and 16320. These are simulated admissions only.

The only private inputs needed for the prediction are the three
`layer-N.ranks` streams in `STRIPE`. The optional test also uses
`layer-N.jsonl` and `recycle-N-SLOTS.jsonl`. No model weights or execution
are required.

```sh
python3 -B -m engines.loyal.residency.growth "${STRIPE:?}"
PUPS_GROWTH_STRIPE="${STRIPE:?}" python3 -B -m unittest discover -s tests -p test_loyal_growth.py -v
```

The pinned receipts bind raw and reordered rank hashes. Every 256-way
rank row must be a permutation. Only the leading eight IDs participate.
Each layer sees all its chunks before the final trim. Scores decay and
accumulate in 64-position order. Ties use ascending expert ID. Feedback
touches all hits for each layer before inserting misses in ascending
order. Queue and miss digests use packed little-endian 32-bit global
expert IDs. The replay assumes unchanged routing, including feedback,
and never uses future IDs to choose a resident. Any native comparison
must independently check rank and score equality, the stop position,
all fill counts and peak memory.
