# Should the released prefill memory go to expert slots or file pages?

On the longest recorded input, **give priority to verified expert slots if
the growth gate passes**. Even when every spare page after the prompt
can retain expert file data, a fixed engine cache saves only 429 of
667,619 feedback page references. All hits are at record edges. Growing
the engine cache instead saves **135,006 additional 4 KiB page reads**
over the same 50 feedback positions in this replay. The first prediction
is already available before that phase.

This is an [offline calculation](../qualification/evidence/2026-12-21/loyal/residency/page-growth.json)
over three recorded routing streams. The inputs have similar tasks and one
continuation each. It evaluates a memory tradeoff within a single process.
No Linux cache behavior, physical I/O, PS4 performance or memory admission
was measured.

## One shared budget

The simulation charges the [three schedules](PUPS-GROWTH.md) to the same
synthetic 5,632 MiB available. The 3,440 MiB base includes the 432 MiB
system allowance throughout. Prompt processing also reserves 2 MiB per
64-position chunk, 4 MiB of margin, 12 MiB for each of up to eight
simultaneously grouped chunks and 8 MiB overhead. The first expert slab
stays allocated. Both slab payloads round up to whole 4 KiB pages
**separately**. No part of the 256-slot active-layer reserve gets counted
twice. Those slots belong to the first slab in all three policies.

After prefill, remove the extra workspace charge. Fixed leaves every
released page available to Linux. The middle arm grows to 2,623 slots
while leaving at least 64 MiB unassigned before file caching. Full grows
to 2,701 slots. The actual residual after slab rounding in this model
is 187 pages, only 765,952 bytes **beyond** the base reserve. This
rounding assumes page-aligned payloads and excludes allocator metadata.

| Prompt IDs | Initial slots | Prompt pages available | Feedback pages, fixed | Feedback pages, 2,623 slots | Feedback pages, 2,701 slots |
|---:|---:|---:|---:|---:|---:|
| 443 | 2,566 | 65 | 28,225 | 16,386 | 187 |
| 4,096 | 2,411 | 1 | 60,417 | 16,387 | 187 |
| 16,320 | 1,940 | 30 | 158,238 | 16,387 | 187 |

The file cache starts cold. Only the displayed spare pages can retain
expert bytes. The entire prompt LRU tail survives the transition here.
Since even the largest prompt capacity is shorter than one record, its
contents are exactly the last pages of the final read. Later capacity
gains cannot recover earlier evictions.

## Results with all spare pages available

The table counts **missing file pages**, including both unaligned edges.
The percentage compares full growth with fixed over prefill and feedback
combined. Each prompt is identical across arms.

| Prompt IDs | Prompt misses | Feedback fixed | Feedback 2,623 | Feedback 2,701 | Full growth saves, bytes | Whole request saved |
|---:|---:|---:|---:|---:|---:|---:|
| 443 | 1,598,695 | 556,728 | 546,531 | 526,528 | 123,699,200 | 1.40% |
| 4,096 | 1,880,299 | 546,663 | 513,179 | 502,362 | 181,456,896 | 1.83% |
| 16,320 | 1,943,285 | 667,190 | 541,128 | 532,184 | 552,984,576 | 5.17% |

On the longest trace, going from 1,940 to 2,623 slots captures **93.38%**
of the maximum modeled savings on this grid. The last 78 slots reduce
demand by just 36,634,624 more bytes, 0.36% of that middle arm's total.
The same middle arm captures only 33.76% on the shortest trace. Keep it
as a sensitivity point for memory pressure. A 64 MiB allowance has no
special safety status.

## Less free memory and lazy allocation

The following fractions apply to the **spare whole pages** in both phases.
Each value counts feedback misses on the 16,320-ID trace. Zero means no
file-page retention, with no change to the read path. At 100% the fixed
arm has 618.12 MiB of expert file cache. That second cache sees only
application misses, so popular records can stay invisible to it for long
periods while they reside in the engine.

| Share | Fixed | 2,623 slots | 2,701 slots |
|---:|---:|---:|---:|
| 0% | 667,619 | 541,168 | 532,199 |
| 25% | 667,508 | 541,152 | 532,184 |
| 50% | 667,402 | 541,149 | 532,184 |
| 75% | 667,300 | 541,137 | 532,184 |
| 100% | 667,190 | 541,128 | 532,184 |

The primary comparison charges the complete new slab immediately. The
[lab implementation](../engines/loyal/pups/experts.h) allocates it lazily.
A second calculation temporarily lends untouched supplemental pages to
the file LRU. Each feedback layer reads up to eight absent records as a
batch, then consumes old free slots before writing consecutive new slots.
Shrink the file LRU after that batch by the actual increase in charged
pages at the selected share. At 100% this saves just 42 more pages in
the middle arm and 50 more in full on the longest trace. In both models,
across all schedules and shares, **no entire feedback record hits** the
file cache. Every page hit occurs at a partially used edge.

A deliberately unbounded cold cache shows where the conclusion can fail.
All three schedules address the same 9,370 distinct records on the longest
trace, covering 1,946,747 pages or 7,973,875,712 bytes. Only 5,582 of those
pages are new after prefill. With unlimited retention, all schedules fetch
the same pages once. That footprint alone exceeds the entire fixture.
Warm processes and a server with its own cached files can also yield
very different behavior.

## Method and verification

The [replay](../engines/loyal/residency/page_growth.py) checks the pinned
[growth receipt](../qualification/evidence/2026-12-21/loyal/residency/growth.json),
input and raw rank hashes, decoded order, initial LRU, per-position fills
and ordered expert miss hashes. It verifies the complete union of requested
records against the recorded top eight in every layer. The grouped
prefill uses the [fixed-capacity page replay](PUPS-PAGE-LAB.md).
Feedback uses a literal page LRU with changing capacity.

Each logical record occupies 850,688 bytes at offset ID × 850,688 in
the expert bank. One request covers 208 or 209 pages. The replay visits
pages in ascending order, serializing records in submission order. In
the receipt, `spans_4k` counts missing pages and `spans_1m` counts
contiguous missing intervals inside each record. Even a wholly missing
record fits in one ideal 1 MiB request, irrespective of its starting
offset. At 16,320 IDs the ideal feedback spans at that larger size are
3,200 / 2,594 / 2,551. They are **not observed RPC counts**.

The [trial](../engines/loyal/pups/trial.cpp) selects buffered random access.
The [reader](../engines/loyal/storage/storage.c) requests
`POSIX_FADV_RANDOM`. Advice alone cannot establish readahead volume.
The simulation excludes read-ahead, interleaved completions, allocator
retention, competing files, Linux reclaim policy and transport overhead.
It supplies no positive lower bound on wire savings. Keep the memory
gate and current I/O settings. For an independently admitted comparison,
pair [process memory and reclaim](../qualification/pups_probe/MEMORY.md)
with [NFS root READ counts and bytes](PUPS-PROBE.md) and elapsed
time. Those counters include other root traffic and exclude any
separate mount. Include transition cost and verify output, rank and score parity
before comparing runs.

## Reproduction on compute

Use the three existing `layer-N.ranks` streams in `STRIPE` and the checked-in
receipts. No weights, inference, live mounts or devices are required.
The [tests](../tests/test_loyal_page_growth.py) include a list-based page
oracle across resizes, boundary hits, no retroactive reuse, digest
rejection and the optional full trace replay. All seven passed in the
isolated Strix session, including comparison with the saved receipt.

```sh
OPENBLAS_NUM_THREADS=1 python3 -B -m engines.loyal.residency.page_growth "${STRIPE:?}" \
  | cmp - qualification/evidence/2026-12-21/loyal/residency/page-growth.json
PUPS_GROWTH_STRIPE="${STRIPE:?}" OPENBLAS_NUM_THREADS=1 \
  python3 -B -m unittest discover -s tests -p test_loyal_page_growth.py -v
```
