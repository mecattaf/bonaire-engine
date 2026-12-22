# Expert file order on a hypothetical HDD

**Group known prompt suffixes before decoding independent jobs.** Four short suffixes sharing one prefix, followed by ordinary serial tag verification, reduced projected expert reads by 10.87–25.70% against the scored 2,048-slot release policy. Preserving identical expert records and all routing decisions matters here. There is no physical disk benchmark or console speed claim. The [factory drive](PUPS-LOCAL-DISK.md) remains outside the test.

## What this adds

The [older cache](PUPS-REPLICAS.md) already joins runs of up to four adjacent expert records. [Locality](PUPS-LOCALITY.md) measured the original four-role traces, and [the Linux reader](PUPS-LINUX-LAB.md) examined adjacency inside existing eight-record batches. [Grouped prefill](PUPS-LAYER-PREFILL.md) gathers chronological chunks of one request. The [new replay](../engines/loyal/seek_lab/replay.py) tests what else can be combined **after** real routers expose their selected records, including independent requests in the same layer.

The input is the [six serial and tag-mode traces](PUPS-RESIDENCY.md). Both schedules start with the one-way release of the 256-slot reserve after layer-major prefill. Each has one cold 374-ID shared prefix, 2,048 total expert slots, identical job order within each panel, and no prior learned profile. Rejected proposals and replays still count. Emitted IDs include each first output from prefill and any emitted stop ID. No new routes were inferred. Conditional on the original ranking and output traces, the [report](../qualification/evidence/2026-12-21/loyal/seek_lab/replay.json) predicts logical demand and file offsets.

## First isolate the single-job schedules

For the shared prefix, each layer first has six separate chronological lists of misses. While the active-layer reserve is in use, records seen in an earlier chunk stay available until final trim. The six miss lists never duplicate a record within their layer. Holding six sets of known router outputs allows one ascending file-order list. The [existing grouped code](../engines/loyal/pups/layer_prefill.h) charges 80 MiB for six chunks. The near-run control instead chooses rising or falling order of complete contiguous runs in the current chunk, whichever minimizes movement from the last end. It needs only offsets and a cursor.

| Off or specialist shared prefix | Reads | Four-record calls | Gap sum GB | Breaks | Mean extent MB |
|---|---:|---:|---:|---:|---:|
| Original sorted chunk lists | 6,943 | 5,712 | 79.926 | 5,511 | 1.072 |
| Near-run order, no gather | 6,943 | 5,715 | 55.970 | 5,506 | 1.073 |
| Six chunks together | 6,943 | 3,103 | 2.805 | 2,145 | 2.752 |

Low has a different prefix. Its 6,851 reads stay fixed while gathering reduces breaks from 5,450 to 2,176. The largest displacement improvement comes from avoiding repeated sweeps through the same layer. Single-job serial feedback is already processed in increasing layer and expert order. No reorder can use the next unknown router decision early. Tag verification legally sees more positions in one execution. The off panel's post-prefix gap sum falls from 5.092 TB in serial mode to 2.167 TB with tags. Breaks per emitted ID change much less, from 104.25 to 100.50.

A separate control retains records selected for a multi-position proposal but absent from the layer's final resident set. Only an immediate rewind may reuse them. With 64 spare records (54,444,032 bytes), all observed discarded sets fit. This would require 119, 147 and 264 captures for off, low and specialist respectively. **It saves zero reads** across these tag traces. Even 256 extra slots do not help. The few actual rewind requests already hit the cache.

## Four known suffixes, then serial feedback

The first, second, third and fourth jobs run their own attention, recurrent state, Engram and router paths from the common branch. Each suffix fits one 64-position chunk. At a given layer gather only their independent routed inputs. For the existing grouped policy concatenate the routed IDs in job order, update scores in blocks of at most 64 positions, and trim once. Evaluate every use of a given expert from one verified record and scatter back to the original request, position and top-eight index before reducing. Finish the layer for all four jobs before beginning the next layer. Emit independent first readouts, then generate each job to completion before advancing to the next four.

A cross-check applies four separate logical admission updates and trims per layer. For an incoming resident set S and union of requested IDs U, evaluate all uses of S before retirement. The only required physical reads are U minus S. Commit the final selected addresses after verification. An ID initially resident can serve later requests even if the virtual order evicted it meanwhile. An initially absent weak arrival can serve several requests from private staging even if every virtual access would bypass it. These savings require grouping the work before retirement. They cannot be applied retroactively to sequentially computed output.

An expert trimmed at an intermediate step stays behind at least the retained winners while all scores decay by the same positive factor and other IDs receive nonnegative increments. To re-enter it must be requested again. Floating-point update boundaries still matter. The two variants produced identical **ordered** miss digests on all six observed panels. This supports the existing grouped implementation for the next comparison.

The table covers each entire panel, including the cold prefix. The baseline uses natural six-list prefill followed by one complete job at a time. The four-suffix schedule uses one list per prefix layer, then four known suffixes and serial feedback. Payloads are decimal GB. The last three columns use the four-suffix schedule.

| Panel | Emitted IDs | Records, baseline → four | Four payload GB | Breaks per emitted ID, baseline → four | Mean extent MB | Gap sum TB | Four-record calls |
|---|---:|---:|---:|---:|---:|---:|---:|
| Off serial | 302 | 41,083 → 34,147 | 29.048 | 122.50 → 87.24 | 1.103 | 4.939 | 27,694 |
| Low serial | 494 | 53,251 → 47,559 | 40.458 | 98.87 → 80.68 | 1.015 | 8.200 | 41,202 |
| Specialist serial | 288 | 48,508 → 36,407 | 30.971 | 149.98 → 97.94 | 1.098 | 4.627 | 29,593 |
| Off tags | 302 | 40,235 → 33,281 | 28.312 | 118.75 → 83.41 | 1.124 | 2.022 | 26,570 |
| Low tags | 494 | 52,253 → 46,571 | 39.617 | 96.16 → 77.94 | 1.029 | 4.772 | 39,885 |
| Specialist tags | 288 | 47,619 → 35,381 | 30.098 | 145.80 → 93.17 | 1.122 | 1.827 | 28,247 |

The fourth column counts each 850,688-byte expert exactly once per file request. No bytes between selected records are read. A break occurs wherever the next record does not immediately follow the last one. Every stream begins at the first requested record with no initial seek charged. Mean extent is payload divided by one plus breaks. Gap sum accumulates the absolute distance from each last end to the next start. It can span many bank lengths. Four-record calls are a **hypothesis** merging forward-adjacent misses in runs of up to four inside an eight-record submission. Current per-record readers still issue one read per record. Real media operations depend on the filesystem's extents, warm pages, concurrent readers, read-ahead, block queue and drive firmware. No seek latency or transport throughput follows directly from any column.

## Costs of interleaving

A second schedule keeps two or four requests active through every feedback block, with finished jobs dropping out and no length-based sorting. At each round, execute one actual block of each remaining job and wait at every layer. This shifts scored residency and can increase total demand. For low tags, two active jobs produce 50,116 virtual post-prefix reads. Fusing repeated misses and using initially resident hits reduces that to 46,324. Ordinary serial execution still requires fewer at 45,402. Four active jobs reduce it to 41,127 but need 2,720 shared layer barriers. Grouping only known suffixes needs 39,720 reads and 120 shared layer barriers. Off and specialist use 120 and 160 suffix barriers respectively. Even a reduction in reads may delay the first answer or add expensive synchronization.

The simpler four-suffix path also changes feedback demand. On low tags, post-prefix suffix reads fall from 17,553 to 9,011 while feedback rises from 27,849 to 30,709. Thus even the winning schedule cannot claim a blanket decode improvement. Cross-job batching is appropriate only for independent requests that may share a verified immutable bank and are ready together. It does not merge KV, generated context, tool results or conversation histories.

## Memory is the gate

The [verifier](../engines/loyal/pups/verify.cpp) uses a synthetic 5.5 GiB available fixture. At 2,048 slots its initial 374-ID control charges 3,440 MiB plus 168 MiB and 1,661.5 MiB of records, leaving 362.5 MiB. A full extra [KV allocation](../engines/loyal/pups/graph.h) alone costs 320 MiB, plus 20 MiB of [index keys](../engines/loyal/index.h) and recurrent state. One additional full branch already exceeds that margin.

For a 64-token suffix, the changed KV rows span 1,310,720 bytes across ten attention layers. The 374-ID prefix has a two-row partial group. A further 64 rows complete 16 four-token groups, requiring another 81,920 bytes of index keys. Preserve the pending index tails, cursors, convolution and lexical history and all 30 recurrent states. The replay's preliminary compact envelope charges 68 MiB for recurrent and ancillary state, 2 MiB for those changed rows and keys per additional job, and 56 MiB of grouped workspace. This leaves 96.5 MiB for four suffixes before charging a separate prefix gather. For four simultaneous tag decoders, allowing 127 changed rows and another 84 MiB of proposal state per extra job instead yields a **158.5 MiB deficit**.

The [native suffix experiment](../engines/loyal/pups/suffix_wave.h) uses its own more conservative allowance for the short case, with 228 MiB extra and a shared 80 MiB grouped workspace, leaving **54.5 MiB** at 2,048 slots. Use its actual admission arithmetic. All these estimates retain the full primary 16K context allocation. Longer prefixes substantially raise the transient prefill cost. These fixtures do not establish free RAM, sustained memory pressure, swap behavior or thermal stability on the console.

## Reproduction and validation

Use the same pinned [residency inputs](PUPS-RESIDENCY.md) on isolated Strix compute with a fresh output path. The Python tests use only the small checked-in receipts and synthetic cases.

```sh
taskset -c 0-5 python3 -B -m engines.loyal.seek_lab.replay "$PUPS/morning" "$OUT/replay.json"
taskset -c 0-5 python3 -B -m unittest discover -s tests -p test_loyal_seek_lab.py -v
```

[Seven tests](../qualification/evidence/2026-12-21/loyal/seek_lab/tests.txt) cover cursor geometry, request boundaries, prior-hit eviction, grouped score updates, cohort and rewind order, memory and conservation of reads. In the report, `four_suffixes.u32_misses_sha256` hashes every missed global ID as a little-endian uint32 in submission order, including the grouped prefix. Require the native run to reproduce that digest, per-cohort suffix counts, per-job feedback reads, accepted rank permutations, scores and termination. Measure overhead, peak memory, exposure to cold I/O and first-answer latency independently. No drive purchases, new model files, kernel changes or console operations are needed for this replay.
