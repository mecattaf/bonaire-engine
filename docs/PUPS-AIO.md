# Linux native AIO for Pack of Pups

**Overlapping SHA-256 checks with direct reads cut median expert replay time by 3.8% in one Strix comparison.** The same approach gave no measurable advantage on the small Engram reads. Keep POSIX as the production default. Compare `aio-overlap direct 4` with `posix direct 4` in a separately authorized attended PS4 storage trial. No kernel changes, new hardware or model transformations are needed for this comparison.

## What was measured

Both experiments used the [same ID-only implementation trace](../qualification/evidence/2026-12-21/loyal/storage/workload.json) and verified the real original payload of each miss. Across 48 generated positions there were 1,340 expert reads in 765 layers with misses. Each replay submitted 1,145,053,184 bytes including alignment padding. The page trace issued 768 reads of 4 KiB each with the application row cache bypassed. All 48 passes recorded the expected payload and one mount READ per requested record. The mount counters are shared. They cannot isolate the process if other reads occur.

The [Strix setup](PUPS-STORAGE.md) used the existing NAS share via NFSv4.2 with a 1 MiB negotiated read size, Linux 7.4.0-rc6, GCC 16.2 targeting Jaguar, synthetic telemetry and liburing 2.14 for the optional comparison. There was no PS4 contact. All reads used `O_DIRECT`. Server cache and concurrent machine load were uncontrolled. Each depth-four comparison used three passes per backend in rotating order. Medians are computed independently for each column. The last column includes opening the reader and digest tables, replay and teardown.

### Comparing the submission APIs

[30 direct passes](../qualification/evidence/2026-12-21/loyal/storage/direct-crossover.jsonl) cover depths 1, 2 and 4. The table shows depth 4 in milliseconds.

| Workload and backend | Fetch | Verify and copy | Replay | p95 position | Close | Open + replay + close |
|---|---:|---:|---:|---:|---:|---:|
| Experts, POSIX | 4,499.39 | 2,916.57 | 7,421.58 | 302.22 | 0.39 | 7,424.83 |
| Experts, native AIO | 4,489.11 | 2,665.27 | 7,150.02 | 294.73 | 22.84 | 7,184.48 |
| Experts, io_uring | 4,473.30 | 3,044.79 | 7,522.36 | 312.38 | 0.33 | 7,525.70 |
| Pages, POSIX | 68.31 | 4.57 | 73.12 | 1.66 | 3.38 | 181.12 |
| Pages, native AIO | 71.86 | 4.80 | 77.23 | 1.84 | 26.35 | 209.00 |
| Pages, io_uring | 71.56 | 4.48 | 76.04 | 1.76 | 3.82 | 186.49 |

The expert fetch medians differ by less than 1%. Verification time varied considerably. The single depth-one POSIX expert pass ran first and spent 12.44 seconds fetching. Later depth-one passes spent about 4.73 seconds. Cache warming makes the first pass unsuitable for ranking those backends.

### Overlapping checks with later completions

[18 further passes](../qualification/evidence/2026-12-21/loyal/storage/overlap-crossover.jsonl) kept depth 4 and rotated the two native modes against POSIX. The first experiment ran separately. Compare timings within each table.

| Workload and backend | Wait outside checks | Verify and copy | Replay | p95 position | Close | Open + replay + close |
|---|---:|---:|---:|---:|---:|---:|
| Experts, POSIX | 4,419.62 | 2,210.54 | 6,627.04 | 273.93 | 0.21 | 6,629.87 |
| Experts, native AIO | 4,419.29 | 2,222.73 | 6,645.42 | 274.59 | 15.36 | 6,659.33 |
| Experts, AIO overlap | 3,116.33 | 3,253.56 | 6,375.48 | 263.81 | 21.60 | 6,398.70 |
| Pages, POSIX | 68.45 | 5.10 | 73.50 | 1.69 | 1.82 | 186.04 |
| Pages, native AIO | 67.72 | 5.51 | 73.53 | 1.70 | 26.04 | 205.63 |
| Pages, AIO overlap | 64.64 | 9.95 | 73.96 | 1.71 | 22.37 | 206.30 |

With overlap, `fetch_ns` measures submission and waiting outside verification. Some transport continues during the checks. The reduction in this column cannot be interpreted as higher network bandwidth. Earlier checks also reduce CPU parallelism when completions arrive singly. Wall time including setup and close improved by 3.5% for experts. All three overlap passes beat all three POSIX passes on this trace. The sample is small and the improvement is specific to this workload. Nothing here predicts PS4 inference speed.

## Why this path can run with the recorded kernel

The [console config](../device/ps4-telemetry/live-kernel.config#L262-L264) enables `CONFIG_AIO` and disables `CONFIG_IO_URING`. [The pinned NFS file reader](https://github.com/feeRnt/ps4-linux-12xx/blob/d70956c5002f1872343eaffd3276ba11b0a229cb/fs/nfs/file.c#L158-L171) dispatches direct reads to [the asynchronous request path](https://github.com/feeRnt/ps4-linux-12xx/blob/d70956c5002f1872343eaffd3276ba11b0a229cb/fs/nfs/direct.c#L468-L497). There a non-synchronous request retains its control block. [The wait and completion functions](https://github.com/feeRnt/ps4-linux-12xx/blob/d70956c5002f1872343eaffd3276ba11b0a229cb/fs/nfs/direct.c#L231-L270) permit queued completion. Actual runtime permissions and filesystem behavior still require a test.

The [NFS direct scheduler](https://github.com/feeRnt/ps4-linux-12xx/blob/d70956c5002f1872343eaffd3276ba11b0a229cb/fs/nfs/direct.c#L333-L363) still divides requests using the negotiated read size. The recorded NFSv3 root had 4 KiB reads. Native AIO does not lift that limit or the gigabit link ceiling. See [the mount comparison](PUPS-STORAGE.md#three-storage-paths) before extrapolating these measurements.

## Ownership and failure handling

The [private native backend](../engines/loyal/storage/native_aio.h) uses the [Linux UAPI](https://github.com/feeRnt/ps4-linux-12xx/blob/d70956c5002f1872343eaffd3276ba11b0a229cb/include/uapi/linux/aio_abi.h#L60-L108) on x86-64 and has no libaio dependency. It refuses unsupported builds and buffered modes. Each reader owns a context, fixed control blocks and aligned private scratch. One owner submits up to four reads at a time for a batch of at most eight IDs. It never writes to the model files.

1. [io_setup](https://man7.org/linux/man-pages/man2/io_setup.2.html) receives a zero context. [io_submit](https://man7.org/linux/man-pages/man2/io_submit.2.html) must accept the entire group. A short positive return leaves a submitted prefix. The reader tears down that context without retrying any request.
2. [io_getevents](https://man7.org/linux/man-pages/man2/io_getevents.2.html) checks the batch tag, slot, control-block address, uniqueness and exact length of each completion. A 100 ms timeout or interrupted wait returns control to the admission check. The owner never publishes unverified output.
3. In `aio` mode the owner waits for all reads before verifying the group. In `aio-overlap` mode [each newly completed subset](../engines/loyal/storage/storage.c) can be verified and copied immediately. The remaining scratch stays kernel-owned. Router order is preserved and failed output is cleared.
4. On failure [io_destroy](https://man7.org/linux/man-pages/man2/io_destroy.2.html) attempts cancellation and [waits for all remaining I/O](https://github.com/feeRnt/ps4-linux-12xx/blob/d70956c5002f1872343eaffd3276ba11b0a229cb/fs/aio.c#L1451-L1479). This barrier can block, especially on a hard NFS mount. The 100 ms poll interval is no upper bound on submission, verification or shutdown. If teardown itself fails the checked close leaves kernel-visible memory allocated and the trial exits 10. Stop the process. Never reuse that handle.

## Verification and reproduction

[The syscall test](../engines/loyal/storage/test_aio.c) covers short submission, out-of-order completions, duplicate and stale events, wrong objects and lengths, interrupted waits, a denied teardown, governor refusal and a hash failure while another read is pending. [The real-file test](../engines/loyal/storage/test_storage.c) compares against ordinary pread and deliberately refuses admission immediately after a four-read submission. On Strix the static musl test passed with local files and with the NAS share. Dynamic AddressSanitizer and UndefinedBehaviorSanitizer checks passed locally. Restricted QEMU ran the synthetic syscall contract and guarded missing-lease refusal. [The trial receipt](../qualification/evidence/2026-12-21/loyal/storage/checks.json) records static binary identity and negative cases.

Use the [isolated compute instructions](PUPS-STORAGE.md#reproduce-on-compute) first. On Strix the commands below run the comparisons using only the test-linked binary. The two matrices submit about 27.6 GB of reads, excluding side tables.

```sh
python3 "$s/bench.py" --direct-crossover "$OUT/test-lab" "$OUT/traces" "$NAS_DATA" "$OUT/workload.json" /mnt/nas > "$OUT/direct-crossover.jsonl"
python3 "$s/bench.py" --overlap-crossover "$OUT/test-lab" "$OUT/traces" "$NAS_DATA" "$OUT/workload.json" /mnt/nas > "$OUT/overlap-crossover.jsonl"
```

For a separately authorized console trial use the [guarded static binary and existing lease](PUPS-STORAGE.md#code-and-safety-boundaries). Only compare successful passes with the same trace digest, mount profile, negotiated read size and queue depth. Each invocation is a single attended pass. No automatic retry or fallback is installed.
