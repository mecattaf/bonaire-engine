# Four Pups workers behind one NAS port

**Keep four related requests together for the first pilot. Test two workers before waking four.** In a replay of 16 specialist requests, one grouped worker asked for 30.10 GB of expert records. Two private workers asked for 36.06 GB total and four asked for 48.02 GB. Four reduced the largest individual assignment to 13.04 GB. The decision depends on whether the shared NAS port or the individual client limits delivery.

These are a [Strix trace replay](../qualification/evidence/2026-12-21/loyal/swarm/uplink.json) and a conditional network calculation. The native one-process runs used local files. The split runs were simulated. No network, disk, PS4 throughput or hardware readiness was measured.

## Which traffic shares the port?

[TP-Link's TL-SG108S v3 datasheet, page 3](https://static.tp-link.com/upload/product-overview/2023/202302/20230216/TL-SG105S_v3.0_TL-SG108S_v3.0_Datasheet.pdf#page=3) lists eight gigabit ports and 16 Gb/s of switching capacity. Assume the NAS reaches this switch through **one** link negotiated at 1 Gb/s. Its outbound ceiling is then 125 decimal MB/s before overhead. Four equally served, saturated clients would each receive at most 31.25 MB/s while all four remain active. A warm NAS file cache can spare backend reads. It still sends each unicast response over that link.

There are two distinct deployment questions.

* **Remote expert bank.** Each console requests its own missing records over the network. The analysis below models this direction alone. The same bottleneck exists if the NAS sits behind another shared gigabit link.
* **Entire bank already local.** No expert-record traffic crosses that link. For scale, the 16 specialist prompts and all 288 predictions would use just 26,716 bytes at four bytes per ID, with complete prompts sent separately. Framing, authentication and any other remotely backed files are additional. A local copy would need safe persistent storage and initial placement. The [factory HDD](PUPS-LOCAL-DISK.md) has no qualified Linux model directory on this machine. This comparison assumes no purchase and authorizes no storage change.

## Keep the job count fixed

Each worker runs an independent copy of the unchanged checkpoint. A wave is [four known prompt suffixes](../engines/loyal/pups/suffix_wave.h) on **one** worker, with separate attention, recurrent and lexical state. Shared expert records can serve several suffixes in one layer. The worker then finishes each answer in sequence. Both native paths use the same [greedy tag verifier](PUPS-VERIFY.md), 374 shared prefix IDs and 2,048 scored expert slots. Serial means one complete suffix and its answer at a time.

The [serial control](../qualification/evidence/2026-12-21/loyal/morning/release.json) and native waves below agree per job on prompt, accepted router rankings, score digests, prediction count, executed feedback positions and stop. A correct decline counts as an exact response. No tool ran. Off and low present the same requests, so these rows cover 28 distinct jobs. They are development evidence.

| Native panel | Requests | Predictions | Correct proposals | Correct declines | Serial GB | Grouped GB |
|---|---:|---:|---:|---:|---:|---:|
| [Off](../qualification/evidence/2026-12-21/loyal/morning/wave-off-1.json) | 12 | 302 | 5 | 4 | 34.227 | 28.312 |
| [Low](../qualification/evidence/2026-12-21/loyal/morning/wave-low-1.json) | 12 | 494 | 6 | 4 | 44.451 | 39.617 |
| [Specialist](../qualification/evidence/2026-12-21/loyal/morning/wave-specialist-1.json) | 16 | 288 | 3 | 8 | 40.509 | 30.098 |

One logical fill is 850,688 bytes. GB is decimal. All counts include failed answers, discarded proposals and rewind work. Expert traffic excludes loading, shared weights, embedding and Engram reads, root filesystem traffic, copies and protocol overhead. For the specialist row the 288 predictions include 16 initial predictions from prefill. The remaining 272 accepted inputs took 278 executed feedback positions.

The [simulation](../references/loyal_swarm/uplink.py) assigns contiguous equal blocks in recorded order. It reads no answer text, uses no grades to route jobs and never chooses assignments by future miss counts. Each block gets a new private prefix and empty expert cache. The [online replay](../engines/loyal/page_lab/replay.py) recalculates every fill against that worker's history. Each worker sees the original routed IDs for its own jobs, including speculative work. Thus all split comparisons assume the same numerical results and proposal sequence survive the different schedule. They establish no new answers.

| Fixed work | Assignment | Aggregate GB | Largest client GB |
|---|---|---:|---:|
| First four off | One grouped | 15.779 | 15.779 |
| Same four | Four independent singletons | 36.348 | 9.913 |
| First four low | One grouped | 17.032 | 17.032 |
| Same four | Four independent singletons | 36.803 | 9.854 |
| First four specialist | One grouped | 10.045 | 10.045 |
| Same four | Four independent singletons | 30.999 | 8.599 |
| All 12 off | Three groups of four, one per worker | 40.339 | 15.779 |
| Same 12 | Four serial queues of three | 53.238 | 15.105 |
| All 12 low | Three groups of four, one per worker | 51.425 | 17.743 |
| Same 12 | Four serial queues of three | 62.537 | 16.371 |
| All 16 specialist | Two workers, two waves each | 36.058 | 19.041 |
| Same 16 | Four workers, one wave each | 48.016 | 13.038 |
| Same 16 | Four workers, four serial jobs each | 59.267 | 16.016 |

For the first four specialist requests, **both correct responses were declines**. The four singletons each recompute a 5.906 GB prefix. Their prefixes alone exceed twice the entire grouped job. The fixed prefix boundary isolates duplication even for singletons. An actual one-prompt caller may choose a different boundary. The first four are a subset of each full row. Never add them to the full totals.

## When does a shared link change the ranking?

Let each private client's maximum demand be `r` Mb/s. Assume simultaneous starts, unlimited server supply and continuous requests until each client drains its assigned bytes. With independent capacity to every client, the largest assignment determines the bottleneck. With one shared port and `k` clients remaining, give each `min(r, 1000/k)` Mb/s, recomputing the shares when a client finishes.

For client byte counts sorted in increasing order, subtract the previous count, starting with zero. Multiply each difference by `max(1, k*r/1000)` and sum. Dividing by the single grouped worker's bytes gives a dimensionless transfer cost ratio. A ratio below one favors distributing that work **under those assumptions**. At 1,000 Mb/s demand per client the sum equals aggregate bytes. At 250 Mb/s or less for four clients it equals the largest assignment. The intermediate regime charges the less saturated tail as short streams finish.

| Same 16 specialist requests | Independent ratio | Shared at 250 | 500 | 1,000 Mb/s per client |
|---|---:|---:|---:|---:|
| One grouped worker | 1.000 | 1.000 | 1.000 | 1.000 |
| Two grouped workers | 0.633 | 0.633 | 0.633 | 1.198 |
| Four grouped workers | 0.433 | 0.433 | 0.798 | 1.595 |
| Four serial workers | 0.532 | 0.532 | 0.987 | 1.969 |

For these assignments the lowest modeled cost switches from four grouped workers to two at **392 Mb/s** per client and to one at **825 Mb/s**. Four first lose to one directly at 627 Mb/s. These are retrospective integer-grid crossings among tested layouts. They are sensitive to demand, job mix and queue order. For the first four jobs alone the four-versus-one crossings are 429, 459 and 299 Mb/s respectively. Neither the PS4's client demand nor the NAS's payload capacity is known. Compute gaps, burst synchronization, NFS behavior, startup and concurrent use can change all these rankings.

## Which cache changes wire traffic?

Feed each exact miss sequence into a separate cold [4 KiB page replay](../engines/loyal/page_lab/replay.py). Each modeled page miss transfers one page. No read-ahead, cross-client deduplication, eviction by other files or RPC overhead is assumed.

| 16 specialist requests | Logical GB | Page GB, zero retention | Page GB, 32 MiB LRU per client | Compulsory page GB |
|---|---:|---:|---:|---:|
| One grouped | 30.098 | 30.235 | 30.202 | 7.092 |
| Two grouped | 36.058 | 36.222 | 36.170 | 13.926 |
| Four grouped | 48.016 | 48.234 | 48.145 | 27.168 |

Page rounding can cost more than this small cache saves. The [synthetic wave allowance](PUPS-SEEK.md) leaves 54.5 MiB before the hypothetical 32 MiB client cache. That leaves 22.5 MiB in the calculation. An actual Linux page cache competes with the rest of the system. Compulsory pages count every unique page once per cold client and assume unlimited retention. They are a lower bound for this page model only. No such allocation is proposed. With the 32 MiB LRU, the specialist four-versus-two crossing remains 392 Mb/s and two-versus-one moves to 826 Mb/s.

## Repeat or disprove

The [tests](../tests/test_loyal_uplink.py) check the committed report and both native controls without private traces. Full reproduction needs the original [pinned verifier metadata and rankings](PUPS-RESIDENCY.md) on isolated compute. The single-worker schedules must reproduce both recorded byte counts and the [ordered miss digests](../qualification/evidence/2026-12-21/loyal/page_lab/replay.json). Each worker uses the same fixed memory envelope. No model files or executable actions are required.

```sh
set -eu
out=$(mktemp -d /tmp/bonaire-uplink.XXXXXXXX)
runtime-test -- python3 -B -m unittest discover -s tests -p test_loyal_uplink.py -v
runtime-test -- python3 -B -m references.loyal_swarm.uplink "$PUPS/morning" > "$out/replay.json"
cmp "$out/replay.json" qualification/evidence/2026-12-21/loyal/swarm/uplink.json
```

For a future [admitted pilot](PUPS-ADMISSION.md), hold the 16 requests fixed and compare one, two and four grouped workers. Verify acceptance and rank digests first. Record NAS outbound bytes, client reads, unique expert IDs, actual warm and cold cache behavior, first valid result, last verified result and stops. A mismatch in logical fills challenges the cache replay. A mismatch in network bytes challenges the mapping from fills to transport. If clients are often idle, the continuous demand model is a poor guide. Compare against keeping [whole unrelated queues](PUPS-SWARM.md) on separate workers. Boot only as many workers as that comparison justifies.
