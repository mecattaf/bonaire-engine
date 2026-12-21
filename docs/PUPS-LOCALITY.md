# Which Pack of Pups reads would suit the stock disk?

**Keep Engram on the NAS and reuse its verified rows in RAM.** In four actual role runs the engine requested 11,386 Engram pages. Zero were adjacent in logical request order. The prompt lets us schedule known IDs early. The expert bank has a stronger case for testing on a local disk if several consoles contend for the same uplink. The simplest first test would be the sequential startup files.

[Local storage remains unqualified](PUPS-LOCAL-DISK.md). This is an offline replay on Strix. It makes no disk changes, assumes no writable local capacity and measures no PS4 speed.

## Where the file cursor goes

The [replay](../references/loyal_locality.py) uses the [native four-role experiment](PUPS-NATIVE.md) with 596 prompt tokens across twelve chunks and 192 subsequent single-token steps. Each role starts cold in the application. We reconstruct sorted [expert misses](../engines/loyal/pups/experts.h) using the actual layer rankings, prompt admission and 2,701 slots, then global LRU during generation. For [Engram](PUPS-DIALECT.md) we compute the exact token addresses and replay the 8,192-entry row cache and batch page deduplication. Every cumulative byte counter for both files matched the native result at all 196 reported positions.

Each independent role, file and phase starts its own sequence. A run starts on the first request or anywhere the next record does not immediately follow its predecessor. The gap is the absolute distance from the end of one record to the next start. We count adjoining records across batch boundaries optimistically. The [full receipt](../qualification/evidence/2026-12-21/loyal/locality/study.json) includes distinct records, backward steps, summed gaps and sequence digests.

| File and phase | Reads | Payload MB | Adjacent | Runs | Median nonzero gap per role, MB |
|---|---:|---:|---:|---:|---:|
| Experts, prompt | 28,168 | 23,962.18 | 8,717 | 19,451 | 2.55 |
| Experts, generation | 9,280 | 7,894.38 | 54 | 9,226 | 96.98–111.87 |
| Engram, prompt | 8,828 | 36.16 | 0 | 8,828 | 3.83–3.86 |
| Engram, generation | 2,558 | 10.48 | 0 | 2,558 | 280.52–288.73 |

These are file offsets in decimal MB. Filesystem extents, interleaving across files, the device queue, concurrent readers, read-ahead and cache warmth can change actual head movement and hardware I/O. Logical runs can span separate requests. A hit in the kernel cache may eliminate media or wire traffic altogether.

## What one gigabit changes

An [external JUPI result](https://github.com/kamdog6414/jupi/blob/e76750add3f25514e75c0a045f67545fa6af9c35/benchmarks/RESULTS-20261107.md#L130-L141) reported **67.9 MB/s** in a 1 GiB sequential read, 1 MiB blocks, depth eight, on another PS4's internal drive image. Its reported random-read result was cached and is excluded. We use the sequential figure as a conditional input only. JUPI is MIT-licensed. No donor code was imported.

Compare a hypothetical uncached disk at that sequential rate plus average positioning overhead to an ideal 1 Gb/s link. For each nonempty prompt chunk or generation step, restart the cursor count and calculate the allowable mean extra milliseconds per run. Then take the median across those windows. The last column assumes four simultaneous readers getting equal shares of **one saturated NAS link**.

```text
allowance_ms = 1000 × payload_bytes × (readers / 125000000 − 1 / 67900000) / runs
```

| Stream | One reader | Four readers |
|---|---:|---:|
| Experts, prompt | −7.05 ms | 18.10 ms |
| Experts, generation | −5.72 ms | 14.69 ms |
| Engram, either phase | −0.02756 ms | 0.07075 ms |

A negative value means that even at zero positioning cost the hypothetical drive loses to the ideal wire. A positive value is a break-even budget. The drive would have to cost less per run on average to win that window. For 4 KiB pages even four-way contention leaves only about 71 microseconds per run. A single expert miss transfers 850,688 bytes, so more positioning overhead can be tolerated. None of these figures measures mechanical seek latency. Real NFS latency and throughput, access patterns, shared-link contention and overlap with computation decide the result.

## What to optimize first

1. **Stage the next known prompt chunk.** Of 8,828 prompt page reads, 4,864 (55.1%, 19,922,944 bytes) belong to chunks after the first and have exact addresses available in advance. The largest chunk requested 991 pages. [The input lane](../engines/loyal/pups/trial.cpp) can overlap the next chunk after the current lexical rows are consumed. This changes scheduling. It does not save those bytes or guarantee lower latency. Stop at a snapshot boundary or an unknown generated token. Future expert IDs require each layer's router.
2. **Do not build a whole-prompt disk cache for these traces.** Collecting each role's known pages into one sorted sweep would reduce summed logical gaps from 88.28 GB to 17.67 GB, but eliminate just seven reads out of 8,828. Only one adjacent transition appears across those four sweeps. Wider staging also needs memory or a way to retain only the necessary verified rows.
3. **If a safe local path is separately established, test startup before the bank.** The [cold loader](../engines/loyal/cold/cold.c) covers 2,382,040,616 bytes of shared tensors, small tensors and output head in consecutive 1 MiB chunks with a short tail per file. This is the best sequential case. Compare against the actual NAS baseline, especially if payload throughput drops below 67.9 MB/s. Include any initial copy and verification overhead when evaluating repeated cold starts. Then replay the same bank misses with the same cache, monitor actual NFS bytes and time spent waiting for reads, and compare complete attended cycles. Preserve the existing admission and cooling rules.

## Reproduce

The [native hashes](../qualification/evidence/2026-12-21/loyal/native/final.json) pin the Strix-only `{role}.ranks` and top-five predictions in `{role}.results`. Supply that directory for the first command. The reader rejects mismatched ranks, token IDs, geometry or counts. Sequence digests cover each window's little-endian uint32 length followed by its uint32 record IDs, including empty windows. The tests independently replay all Engram requests from checked-in IDs and metadata and check the expert totals and cache logic without private files. Both commands use NumPy on the compute host.

```sh
/home/tom/.local/bin/runtime-test -- python3 -B -m references.loyal_locality "$MATCHED"
/home/tom/.local/bin/runtime-test -- python3 -B -m unittest discover -s tests -p test_loyal_locality.py -v
```
