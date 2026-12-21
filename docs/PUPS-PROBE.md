# Read-only PS4 network and memory observer

Use the [observer](../qualification/pups_probe/observe.py) to compare an idle H0 window with one independently admitted workload. A high interrupt rate during real Ethernet traffic has a different interpretation from the same rate with the link nearly idle. [Prior console evidence](PUPS-SKY2.md) lacked simultaneous interface, IRQ and per-core counters. This probe records them together with the negotiated NFS read size and the actual NFSv3 root READ traffic.

## Attended capture

Follow the [original PS4 run card](../qualification/run-cards/original-2013-headless.md). Check the unit, boot ID, wired interface name, known SSH host key and installed runtime wrapper first. Use the existing second management session path. The Python interpreter is the exact [H2 image runtime](../qualification/evidence/2026-12-04/h2-fixtures/h2-fixtures.sh). Check that path on the current boot. No Python installation or PATH change is needed on the prepared image.

From the verified source checkout on NAS, set `PS4_HOST` to the already pinned SSH alias and `RESULT` to a new private run directory. Keep stdout, stderr and the SSH status there. Run this as a separate command, with the original operator present.

```sh
(
  set -euC
  umask 077
  script=qualification/pups_probe/observe.py
  sha256sum "$script" >"${RESULT:?}/observer.sha256"
  rc=0
  ssh -T -o BatchMode=yes -o StrictHostKeyChecking=yes "${PS4_HOST:?}" \
    '/home/tom/.local/bin/runtime-test -- /nix/store/rgnappqqc5vbq60gza5fflyk84sylwl6-python3-3.14.6/bin/python3 -I -B -S - eth0 30' \
    <"$script" >"$RESULT/observer.jsonl" 2>"$RESULT/observer.stderr" || rc=$?
  printf '%s\n' "$rc" >"$RESULT/observer.status"
  exit "$rc"
)
```

The two arguments select the exact interface and 1–3,600 one-second waits. The script runs from standard input with bytecode writes disabled. Its only outputs are stdout and stderr. It opens procfs files for reading and never touches devices or the governor. SSH, Python import and the existing runtime wrapper can contribute traffic and memory pressure. Keep the same capture setup in both windows. The stream includes the private boot ID. Keep raw logs private.

* Start with no model or desktop active. Inspect the complete idle trace for an [Aeolia storm](PUPS-SKY2.md). An unexplained idle storm keeps compute blocked. A result from this script cannot admit a workload.
* For a separately admitted [storage](PUPS-STORAGE.md) or [model](PUPS-NATIVE.md) trial, record a new trace in a separate result directory. Start sampling before the workload. Keep one serial workload, measure its start and end on the same console monotonic clock and check window coverage afterward. Mark incomplete overlap explicitly. A longer capture changes the interval count argument only.
* Check SSH status 0, empty stderr, one baseline, every requested interval in order and the matching boot ID. A broken connection, missing data or failed parser keeps the evidence incomplete. Preserve the partial trace. Never retry a workload to fill a gap. Review independent thermal, fan, lease, memory, kernel log and hardware stop conditions throughout.

## Reading the JSON Lines

Each row uses `schema=pups-probe-v1`. Sequence zero is a `baseline` with absolute counter values. Subsequent `interval` rows contain counter deltas. Only sum intervals. Time, memory, identifiers and read size remain absolute in every row. The count of samples for the command above is 31.

| Fields | Interpretation |
|---|---|
| `monotonic_ns`, `collection_ns`, `elapsed_ns` | End of snapshot, collection duration, and time since prior end. Reads are sequential. The first row has no elapsed time. Divide counter changes by actual elapsed seconds. |
| `interface`, `irq`, `irq_count`, `rx_*`, `tx_*` | Exact interface label on a single IRQ line, IRQ number and count, interface bytes, packets, errors and drops. Shared IRQs, offload, SSH and unrelated traffic complicate attribution. |
| `cpus` | Per-CPU IRQ count, NET_RX softirq executions, [softnet](https://github.com/torvalds/linux/blob/v6.15/net/core/net-procfs.c#L140-L153) processed, dropped and time_squeeze counters, total and softirq ticks. Keys use physical Linux CPU numbers from the headers and softnet field 13. |
| `softirq_pct` | Interval share of [CPU time](https://docs.kernel.org/filesystems/proc.html) in **all** softirqs. The first eight tick columns exclude duplicate guest accounting. Unusable denominators give null. I/O wait accounting can drift. |
| `mem_available_kib`, `pgmajfault`, `pswpin`, `pswpout`, `oom_kill` | Available memory estimate in KiB and machine-wide counters. Review any new swapout or OOM kill immediately under the run card. One-second samples cannot exclude transient pressure. |
| `nfs_mount_id`, `nfs_rsize` | Root mount ID inside this wrapper namespace and negotiated read size in bytes. Compare IDs only within this trace. The observer targets the NFSv3 hard TCP root. It never substitutes another mount. |
| `nfs_calls`, `nfs_read_ops`, `nfs_server_read_bytes` | Sum of all 22 [NFSv3 procedure](https://github.com/torvalds/linux/blob/v6.15/fs/nfs/nfs3xdr.c#L2324-L2346) counts, READ completions alone and [server read payload](https://github.com/torvalds/linux/blob/v6.15/fs/nfs/super.c) on the shared root. These include ordinary root traffic. |
| `nfs_read_*` | [RPC fields](https://github.com/torvalds/linux/blob/v6.15/net/sunrpc/stats.c#L215-L228) include extra transmissions beyond one per operation, timeouts, reply bytes, queue, RTT and execution sums in milliseconds, and error completions. Timing sums can overlap and exceed wall time. |

A large IRQ delta and sustained softirq share on one core with little RX/TX merits investigation even if interface drops stay at zero. Compare the same counters during storage work. Sum server read bytes divided by summed READ operations for a rough payload per completed READ when the denominator is nonzero. Application cache hits, kernel caching, readahead and adjacent metadata reads all affect this comparison. Cross-check [the storage trial's mount deltas](../engines/loyal/storage/nfs.c) and the model's logical bytes separately. No speedup can be inferred from request size alone.

## Verification

[Offline tests](../tests/test_loyal_probe.py) exercise synthetic Linux 6.15-style NFSv3, reordered CPU IDs, ambiguous and truncated inputs, identity changes, counter regressions and partial failures. Run from the isolated compute checkout.

```sh
/home/tom/.local/bin/runtime-test -- python3 -B -m unittest discover -s tests -p test_loyal_probe.py -v
```

A Strix check used real local procfs network and memory counters with synthetic root mount files. The Strix root is tmpfs. No PS4 session or real NFSv3 root test has taken place.
