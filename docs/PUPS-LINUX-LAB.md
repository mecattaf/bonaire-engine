# Verified staging for Linux expert reads

**Use one private stage per outstanding batch.** On Strix the whole-record reader reduced median wall time from 39.693 to 35.421 ms for four full prefill batches at depth four. All eight paired rounds favored the new reader. For small feedback batches only five of eight favored it. This is a warm local reader test on the existing bank. PS4 speed, cooling, end-to-end inference and NFS behavior remain unmeasured here.

## What changed

[The existing POSIX reader](../engines/loyal/storage/storage.c) splits each batch into groups of at most the pool depth. Each group waits for reads into internal scratch and then dispatches SHA-256 verification and a copy to caller scratch. Its fused mode does that inside one callback per record while retaining both buffers.

[The new lab reader](../engines/loyal/linux_lab/reader.c) gives the [same worker pool](../engines/loyal/readers.c) the entire batch of one to eight distinct misses. Depth one, two or four includes the submitting thread. Each worker reads straight into the caller's **unpublished CPU staging**, verifies the original bytes with [the pinned v2 verifier](../engines/loyal/bank.c) and can take another record without an intermediate group barrier. The original slot stride is 850,688 bytes. This removes a 3,402,752-byte internal payload allocation at depth four and one payload copy per successful read. The caller still needs both staging banks, the digest table, reader threads and cache. The kernel still copies buffered data to userspace. There is no reduction in expert file bytes requested.

[The interface](../engines/loyal/linux_lab/reader.h) accepts contiguous staging with `loyal_stage_read_many` or separately owned destinations with `loyal_stage_readv`. The latter scatters to memory using ordinary per-record `pread` calls. It does not merge file offsets. The owner can separately swap an admitted slot's pointer with the verified buffer to remove the subsequent cache copy. This crossover times only contiguous staging, without cache admission or swaps.

- One owner controls each handle. Pass disjoint, fully writable, appropriately sized buffers. There is no way for the reader to infer their true allocation extents or whether another consumer retains a pointer. Never supply an occupied slot for speculative replacement. Keep the handle, callback context, metadata and staging alive until the call drains.
- The cancellation callback must be thread-safe, sticky and nonblocking. Each worker checks before every read and around verification. The owner checks around dispatch. On a read error, short result, interrupted call, digest failure or observed cancellation, the first failure sticks. Wait for in-flight siblings, clear **all** submitted payloads and refuse subsequent reads on the handle. Invalid arguments are rejected before dispatch and leave memory untouched. Count bytes only for complete successful batches.
- Require fresh admission after completion. No consumer may observe a partial batch. Check after the last use of previous pointers before recycling their addresses. A cancellation can race a syscall, a digest or a success return. Nothing here interrupts an in-flight `hard` NFS wait. Opening the digest table also involves synchronous I/O.
- Cut sizes 64, 128 and 256 KiB offer more cancellation checkpoints, with intermediate ends aligned to 4 KiB without outward reads. At 128 KiB one record takes seven calls. In the depth-one forced stop after the first read of slot 5, requested bytes fell from 850,688 to 129,280. This is one controlled byte count, with no bound on elapsed time. At depth four, four calls may already be in progress. Use whole records first for throughput trials.

## What the real trace can save

[Replay](../engines/loyal/linux_lab/replay.py) checks the selected layer binary, hashes of raw ranks and trial logs against the [layer receipts](../qualification/evidence/2026-12-21/loyal/layer/), and compares cumulative expert bytes at prefill and each of 50 feedback positions. It reproduces 64-position chronological chunks within each layer, final score trim with 256 reserved slots, then global LRU with hits touched before inserts. The requests are reconstructed. Aggregate byte checks alone cannot prove every selected ID against a separate native miss log.

| Prompt IDs | Slots | Prefill records | Feedback records | Depth-four groups → stage dispatches | Payload bytes of one eliminated copy |
|---:|---:|---:|---:|---:|---:|
| 443 | 2,618 | 7,689 | 2,613 | 3,474 → 2,500 | 8,763,787,776 |
| 4,096 | 2,048 | 9,041 | 3,062 | 4,323 → 3,245 | 10,295,876,864 |
| 16,320 | 2,048 | 9,343 | 3,080 | 4,646 → 3,571 | 10,568,097,024 |

For the longest run the change is 3,062 → 2,064 groups at prefill and 1,584 → 1,507 in feedback. Each stock group has two pool dispatches in the unfused path, one in fused mode. Each new stage batch has one dispatch. These counts do not measure actual memory bus transactions.

## Why merging expert reads alone has little leverage on a 4 KiB mount

The [archived original PS4 boot](../qualification/evidence/2026-12-21/loyal/storage/console-boot.json) saw NFSv3 TCP, `hard,rsize=4096` and gigabit Ethernet. Only a fresh capture can establish current options. In the [PS4 Linux source at d70956c5](https://github.com/feeRnt/ps4-linux-12xx/blob/d70956c5002f1872343eaffd3276ba11b0a229cb/fs/nfs/read.c#L59-L71), NFS read setup passes the server's read size to page I/O. [Page coalescing](https://github.com/feeRnt/ps4-linux-12xx/blob/d70956c5002f1872343eaffd3276ba11b0a229cb/fs/nfs/pagelist.c#L570-L590) limits each combination by remaining capacity and page array size. [Random-access readahead](https://github.com/feeRnt/ps4-linux-12xx/blob/d70956c5002f1872343eaffd3276ba11b0a229cb/mm/readahead.c#L521-L546) can still issue reads for requested pages, with smaller requests under congestion. These are GPL-2.0 Linux references for reasoning. No kernel changes or donor code were needed.

The 16,320 trace touches 1,946,747 distinct 4 KiB file pages. Counting each record independently, including shared edge pages, gives the following **idealized** units. Round the file span outward to pages, divide by the stated payload cap, round up, then sum. The second row combines only increasing consecutive IDs inside each actual batch. No speculative records, cross-batch waits or gaps.

| Hypothesis | User read calls | 4 KiB units | 128 KiB units | 1 MiB units |
|---|---:|---:|---:|---:|
| One whole read per record | 12,423 | 2,591,759 | 86,961 | 12,423 |
| One vectored read per adjacent run | 11,092 | 2,590,510 | 86,109 | 12,418 |

A pure adjacency optimization saves just 1,249 of the 4 KiB units and could grow an individual call to 5,954,816 bytes. The larger potential difference is the negotiated payload cap. The [Linux NFS manual](https://man7.org/linux/man-pages/man5/nfs.5.html) documents negotiation and its 1 MiB ceiling. None of these units are observed RPCs. Partial cache hits, read windows, retransmissions, concurrent requests, page sharing and server limits can change counts. Larger reads also leave the physical link limit in place.

## Crossover on Strix

[Raw rounds, counters, hashes and ranges](../qualification/evidence/2026-12-21/loyal/linux_lab/replay.json) use a static Jaguar-targeted build on [Strix CPUs 0–5](../qualification/evidence/2026-12-21/loyal/linux_lab/environment.txt), buffered random reads of the local prepared bank, no page cache eviction and a synthetic always-open gate. [The harness](../engines/loyal/linux_lab/bench.c) uses the first four full prefill batches of the 443 trace and the first 24 feedback batches fitting a 40-record limit. Fourteen feedback batches have one record. Sampling these prefixes favors large prefill batches and misses sparse later chunks. Warm every arm and buffer first, rotate the four arms over four orders and reverse them for four more. Check each timed result byte-for-byte against stock outside timing. Two extra untimed scatter passes check separate allocations with boundary canaries against the same stock bytes at each depth and phase.

Median elapsed ms for the complete selected batches, including dispatch and verification.

| Phase | Records | Depth | Stock | Fused | Stage whole | Stage cut 128 KiB | Whole wins vs stock |
|---|---:|---:|---:|---:|---:|---:|---:|
| Prefill | 32 | 1 | 87.501 | 86.669 | 85.421 | 85.155 | 4/8 |
| Prefill | 32 | 4 | 39.693 | 36.206 | 35.421 | 36.073 | 8/8 |
| Feedback | 39 | 1 | 109.406 | 108.960 | 109.243 | 109.005 | 5/8 |
| Feedback | 39 | 4 | 78.771 | 82.432 | 76.366 | 75.843 | 5/8 |

The depth-four prefill stock range was 35.032–61.018 ms and stage 27.187–39.399 ms. Only a small timing difference separates fused and stage medians. Several things change at once, including instrumentation overhead in the existing reader. No isolated claim about the cost of a single copy follows from these trials. Feedback overlaps substantially, with 14 of 24 batches unable to exploit parallel reads. The [previous Strix NFSv4.2 trial](PUPS-STORAGE.md) used another filesystem, kernel path and workload.

## Reproduce and qualify

Use a fresh private Strix scratch copy under `/tmp` with [these inputs](../qualification/evidence/2026-12-21/loyal/linux_lab/inputs.sha256), the three layer check receipts and both GCC and musl target tools on PATH. The existing read-only `PUPS` directory must contain `bank/{experts.bin,slots.sha256}` and `stripe/layer-{443,4096,16320}.{ranks,jsonl}`. Inside the isolated compute runtime, with `PUPS` exported, run

```sh
taskset -c 0-5 bash engines/loyal/linux_lab/run.sh
```

[The script](../engines/loyal/linux_lab/run.sh) creates an exclusive results directory. Only the small reports belong in evidence. [Five tests](../qualification/evidence/2026-12-21/loyal/linux_lab/tests.txt) cover replay, controls and native fixtures. [Static musl](../qualification/evidence/2026-12-21/loyal/linux_lab/fixture.json) and [ASan/UBSan](../qualification/evidence/2026-12-21/loyal/linux_lab/sanitized.json) exercised both APIs with injected failures, including a sibling deliberately writing after the first failure. The [ISA scan](../qualification/evidence/2026-12-21/loyal/linux_lab/audit.json) checks for forbidden instruction families. It establishes no PS4 runtime result.

Before any promotion compare matching full runs, selected experts, score hashes, failure behavior, peak memory and exposed wait. For a separately authorized attended pass, capture negotiated options, mount READ deltas, retransmits, CPU and receive backlog with [the observer](PUPS-PROBE.md), plus [reclaim deltas](../qualification/pups_probe/MEMORY.md). Compare first and repeat passes separately at fixed depth. Keep the existing lease, thermal and memory gates and stop on refusal. A dedicated read-only model filesystem remains a separate [storage admission decision](PUPS-STORAGE.md). No console, firmware, fan, kernel setting, export, disk or model was changed in this study.
