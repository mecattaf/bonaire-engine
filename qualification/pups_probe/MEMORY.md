# Paired reclaim and huge page samples

[Experiment B](../../docs/PUPS-ENGINE-AUDIT.md) asks whether reserving more expert slots makes the machine evict useful filesystem pages. [memory.py](memory.py) reads Linux procfs. It emits JSON Lines on stdout and diagnostics on stderr. It opens no devices or model files and changes no kernel, process or governor settings.

Use this as a separate diagnostic. It cannot grant admission, verify a workload or replace [observe.py](../../docs/PUPS-PROBE.md), the [offline checker](../pups_check/README.md) or any [run card](../run-cards/original-2013-headless.md) requirement. The signed preview and its receipts remain separate.

## Isolated compute checks

From the checkout on the compute host, exercise the [synthetic parser tests](../../tests/test_loyal_memory_probe.py), then collect two samples one second apart. The second example includes the sampler's own process. It demonstrates what the kernel exposes for that process only.

```sh
runtime-test -- python3 -B -m unittest discover -s tests -p test_loyal_memory_probe.py -v
runtime-test -- python3 -I -B -S qualification/pups_probe/memory.py 1 self
```

For system counters alone use the first argument only. For example, 30 waits produce 31 rows. An interpreter can also read the script on stdin with bytecode generation disabled.

```sh
runtime-test -- python3 -I -B -S - 30 <qualification/pups_probe/memory.py
```

The range is 1–3,600 waits. Collection and output add time. Preserve the script digest, arguments, stdout, stderr and actual exit status separately for each private capture. Use different filenames from the network observer. Exit 0 requires all requested samples, 2 signals invalid usage and 1 signals incomplete collection. Check for empty stderr, contiguous sequence numbers, a single boot ID and full monotonic coverage. Preserve partial evidence on failure. Never repeat an admitted workload just to repair a gap. Keep boot and process identifiers private.

## Optional process attribution

The [runtime wrapper](../../tools/runtime-test) creates a fresh PID namespace and procfs for **every** invocation. Two wrappers can each show PID 2 for entirely different processes. From a separate wrapped management session collect **system counters only**. Never reuse an outer PID, look through another process's root, change permissions or weaken isolation to obtain a sample.

Process mode requires a trusted launcher that already runs both participants inside **one** isolated invocation. With that launcher, the syntax inside the shared namespace is

```sh
python3 -I -B -S qualification/pups_probe/memory.py 30 "$PID" "$START_TICKS" "$PIDNS_INODE"
```

The launcher must independently identify the live process leader and record its local PID, field 22 of its Linux proc stat record and the inode of its PID namespace. Resolve these inside that namespace, after the intended program has started. Field 2 can contain spaces, parentheses and newlines. Counting fields from the beginning with a whitespace split is unreliable. Do not select by name or guess numbers. The sampler starts no workload and performs no PID discovery. There is no shared launcher in the current attended procedure.

Each snapshot compares both namespace inodes with the supplied inode and brackets the rollup with two stat reads. A changed identity, unreadable stat or namespace, or exited target stops collection. A denied or absent rollup with stable stat records permits the other counters to continue. Identity checks cannot prove binary identity, exclude an exec at the same PID and start tick, or authenticate a brief PID reuse within a tick. A process sample can only cover the part of its lifetime observed while it exists. Keep the system-level capture independent for startup and shutdown.

## Interpreting pups-memory-v1

Sequence zero is an absolute baseline. Each interval covers the time between snapshot ends. Counters are **deltas on intervals**, gauges remain absolute, and signed gauge changes have their own fields. A missing counter or an unobserved endpoint gives JSON null. Missing data never becomes a zero or an inferred delta across a gap. A decrease in an observed cumulative counter stops the capture.

| Fields | Meaning |
|---|---|
| `monotonic_ns`, `collection_ns`, `elapsed_ns` | Snapshot end, time spent collecting and interval since previous end. Reads are sequential. Align with the workload and NFS captures by boot and monotonic time. Normalize rates over observed elapsed seconds. |
| `meminfo_kib`, `meminfo_change_kib` | System gauges and signed changes including MemAvailable, Cached, Dirty, Writeback and AnonHugePages. Cached can include unrelated files and shared memory. |
| `events` | System vmstat counters. Inspect scan and reclaimed page counts by direct reclaim and kswapd. The anon/file breakdown overlaps those paths. Never add the two breakdowns together. Keep allocation stalls by zone, throttles, page faults, refaults, compaction, swap and OOM separate. |
| `events.thp_*` | Transparent huge page allocation, fallback, collapse and split counters where exported. Some categories overlap. Event counts alone cannot determine backing page size, bytes saved or a particular process's mappings. |
| `process` | Null in system-only mode. Otherwise includes identity and absolute `rss_pages` and `vsize_bytes`. The stat RSS counter is approximate. Use `page_bytes` for base-page conversions. |
| `process.stat` | Minor and major faults and user and system CPU time for the observed process, excluding waited-for children. Convert CPU ticks with `ticks_per_second`. Major faults alone cannot count explicit file reads. |
| `process.smaps_rollup`, `rollup_kib`, `rollup_change_kib` | Status read, missing or denied, absolute gauges and signed changes. Compare observed Rss, Pss, Anonymous, AnonHugePages and Swap. The sampler discards mapping addresses and process names. |

## Comparing slot budgets

1. Measure idle and sampler overhead first. Reading a large process's rollup can itself walk many page tables. Keep scope identical in both arms. One-second samples cannot exclude transient pressure.
2. On independently approved hardware or isolated compute, hold model, input, rendered length, execution order, cache policy, network path and observer settings constant. Compare only supported slot budgets. The current hardware preview sizes its own cache. Use explicit overrides only in a lab build that supports them. Do not flush global caches or change huge page policy.
3. Compare output agreement, logical fills, exposed waits and elapsed times against overlapping system reclaim, refaults and the actual model mount's NFS READ volume. Record first-pass versus warm conditions and repeat order in the lab. Keep incomplete intervals and other system activity visible.
4. A smaller cache that increases logical fills yet reduces elapsed time, file refaults and NFS reads merits follow-up. Unchanged reclaim counters weaken that explanation. Even a high process AnonHugePages reading gives no per-buffer proof or causal speedup. The [kernel configuration](../../device/ps4-telemetry/live-kernel.config) records build preferences only.
