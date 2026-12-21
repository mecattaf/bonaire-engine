# Pack of Pups on one original PS4

**The first attended target is a Linux storage check followed by one CPU prediction.** Two guarded static binaries are prepared for those jobs. Keep the known boot path, NAS and existing Ethernet. The [factory disk](PUPS-SATA.md) was visible through a separate USB bridge and remains untouched. Follow the [cold-start and shutdown procedure](PUPS-ON-DEMAND.md). The console has not run this checkpoint.

## What fits

The [LoyalAI v2 model](https://huggingface.co/LoyalAI/Pack-of-Pups/tree/0fd0bfd5114e9bb85a1423a2908c6eac22ccdc66) needs 16.05 decimal GB on disk. Selecting eight experts per layer means 320 records of 850,688 bytes for a single token across all layers, or 272.22 MB. Each layer has its own 256 candidates. A future selection can require any of them. The 3.4 GB active-set claim cannot predict PS4 process memory, cache misses or throughput.

* The [CPU experiment](../engines/loyal/pups/trial.cpp) charges 3,008 MiB for fixed arrays, state and workspace and leaves 432 MiB for the system before allocating 256–4,096 slots from observed MemAvailable. Strix used a synthetic 5,905,580,032 bytes available and 2,701 slots. The [actual peak](../qualification/evidence/2026-12-21/loyal/native/final.json) was about 4.83 GiB including cache. The convolution ring avoids 62 MiB of retained vector capacity after a 64-token chunk.
* The [GPU plan](../engines/loyal/bonaire/arena.c) is separate. At 1,958 slots it [allocated](../qualification/evidence/2026-12-21/loyal/native/mock.jsonl) 3,512,209,408 bytes of GTT and 939,524,096 bytes of VRAM in a device double. The HIP test used 3,400 additional host slots. Count GTT within system memory. The actual console must admit its own allocations.
* Ten attention layers use 320 MiB of FP16 keys and values at 16K. The [sparse index](PUPS-INDEX.md) keeps FP32 key history. Thirty recurrent layers keep FP32 state. Engram fetches authenticated lexical rows from the 4.43 GB derived file. Model trits, ratio bits, signs, scales and router choices stay intact. The [layout round trip](LOYAL.md#pack-of-pups-measurements) is exact. Different arithmetic orders can still alter close decisions.

## Measured on Strix

All role comparisons used the same six compute lanes, depth four, 64-token chunks and four independent cold application caches. There were 596 prompt positions plus 192 greedy feedback positions. No file-cache flush or CPU isolation. Timing sums exclude model startup.

| CPU run | Prompt fills | Prompt seconds | Decode fills | Decode seconds |
|---|---:|---:|---:|---:|
| [Earlier LRU](../qualification/evidence/2026-12-21/loyal/native/measured.json) | 39,203 | 63.04 | 9,302 | 61.28 |
| [Final binary, LRU mode in lab](../qualification/evidence/2026-12-21/loyal/native/lru-final.json) | 39,203 | 37.32 | 9,302 | 30.17 |
| [Final admission policy](../qualification/evidence/2026-12-21/loyal/native/final.json) | 28,168 | 30.64 | 9,280 | 29.86 |

The final policy saves 11,035 prompt fills or 9.39 GB of logical reads. Timings are individual passes with different background load. The final two rows isolate the policy in the same lab binary. Both matched the original 256-way rank permutations at every layer and position, all 196 reported top-five lists and their printed scores. This checks changes against our CPU path. It cannot certify independent donor parity.

[Admission](../engines/loyal/pups/experts.h) ranks already selected experts by recent repeated use within each layer during prefill. Low-scoring arrivals run directly from verified scratch. A global LRU takes over at generation. This builds on the [scan resistance idea](https://github.com/IbrahimSiddiqui007/moe-cache/blob/685fcb3f0f5d76ef81fba19478a4d38ae660e014/src/mc_lru_rule.h) without predicting a future route. In host-only replay, [2,701](../qualification/evidence/2026-12-21/loyal/native/study-2701.json), [4,096](../qualification/evidence/2026-12-21/loyal/native/study-4096.json) and [5,400](../qualification/evidence/2026-12-21/loyal/native/study-5400.json) slots required 41.12, 26.74 and 17.78 MB per feedback position. The last budget is sensitivity analysis only. At 41.12 MB, a completely uncached stream would consume at least 329 ms per position on an otherwise idle gigabit link. Actual wire traffic depends on client cache hits and NFS behavior.

### Linux changes

* [Jaguar SIMD](PUPS-DONORS-CPU.md) accelerated packed expert projections and signed rotations. [Persistent workers](../engines/loyal/pups/linux_pool.h) use private [futex waits](https://man7.org/linux/man-pages/man2/futex.2.html) with a generation counter and a single outstanding batch per reader. This overlaps authenticated misses with the shared expert and resident experts. Two [paired passes](../qualification/evidence/2026-12-21/loyal/native/workers.json) took 3.31–3.49 seconds for 19 feedback steps versus 4.07–4.28 seconds with condition variables and fresh per-batch threads. All 2,920 ordered routes matched each time.
* [Maple-style input reuse and GPU placement](PUPS-FORK-AUDIT.md) came from the fork audit. Actual CPU input reads fell to 450 for 788 IDs. The 384-entry table verifies the digest even on hits. The separate Engram path consumed 46.64 MB over these four jobs. Its dedicated lane begins before the first block and drains before injection.
* [Native AIO](PUPS-AIO.md) overlaps direct reads and verification without io_uring. Only the optional `aio-overlap` argument enables it for experts. Engram keeps buffered POSIX reads. In [six final NAS trials](../qualification/evidence/2026-12-21/loyal/native/nfs-final.json), buffered warm prompt passes took 2.95–2.96 s, AIO with buffered pages 11.53 s and direct POSIX for both 12.43–13.49 s. Identical route and output traces. The modes change caching as well as submission. Keep buffered reads by default. An [earlier first network pass](../qualification/evidence/2026-12-21/loyal/native/network.jsonl) took over 42 s. Strix NFSv4.2 negotiated 1 MiB reads. The [recorded PS4 root](PUPS-STORAGE.md) used 4 KiB.
* [Optional worker placement](PUPS-SKY2.md) samples per-core softirq time during admitted startup. Only `avoid-softirq` narrows the allowed mask of the six compute lanes. No IRQ, scheduler class, driver or network settings change. An idle interrupt storm blocks admission.

### GPU boundary

The [native scheduler](PUPS-EXECUTOR.md) now connects BNE calls, fence retirement and host routing. The [16K lab check](../qualification/evidence/2026-12-21/loyal/native/recall-native.json) used HIP source counterparts on Strix and recovered 728491 after a repeated filler prompt. This single recall case used 7.10 GB of logical expert reads and 5.31 MB of Engram reads. [Logit comparisons](PUPS-DONORS-GPU.md) and [the new policy comparison](../qualification/evidence/2026-12-21/loyal/native/transfer-native.json) cover different controls. The latter preserves all logit bytes across placements. No PM4 went to Strix. Console instruction behavior, a measured per-shape cost profile, visibility, admission provider, thermal behavior and independent numeric qualification remain open.

## Reproduction on compute

Use a fresh scratch directory with the original 149 files in `source/`. Run from the repository root with absolute paths. Set CC, CXX and OBJDUMP to the Jaguar-compatible musl toolchain. The tested compiler was GCC 16.2.0. Keep heavy jobs on the compute host inside runtime isolation.

```sh
export PYTHONPATH="$PWD${PYTHONPATH:+:$PYTHONPATH}"
ev="$PWD/qualification/evidence/2026-12-21/loyal"
runtime-test -- python3 -m engines.loyal.prepare "$work/source" "$work/bank"
runtime-test -- python3 -m engines.loyal.inputs "$work/source" "$work/emb"
runtime-test -- python3 -m engines.loyal.engram "$work/source" "$work/pages"
runtime-test -- python3 -m engines.loyal.storage.pages "$work/pages"
mkdir "$work/native"
build="$PWD/engines/loyal/pups/build.sh"
(cd "$work/native" && runtime-test -- bash "$build" "$work/source")
runtime-test -- python3 -m engines.loyal.pups.lab "$work/native/test-pups" "$work/source" "$work" "$ev" "$work/admit"
runtime-test -- python3 -m engines.loyal.pups.replay "$work/admit" 2701
cp "$work/admit/one.u32" "$work/admit/coding.u32" "$work/native/"
negative="$PWD/engines/loyal/pups/negative.py"
(cd "$work/native" && runtime-test -- python3 "$negative")
```

Use a new output directory and `--policy lru` to reproduce the control. The lab executable has synthetic telemetry. Never transfer it, test-runtime or their fixtures to the console. The [ISA audit](../qualification/evidence/2026-12-21/loyal/native/pups-audit.json) covers the separate static `pups-trial`. Two independent build directories produced [the same digest](../qualification/evidence/2026-12-21/loyal/native/SHA256SUMS).

## Attended trial

Follow the [run card](../qualification/run-cards/original-2013-headless.md) before any workload. Respect the earlier cooldown latch. Require both sensors below 72 °C before resuming, factory target 80 °C, no idle interrupt storm and the original fresh boot-bound level-zero governor. Never replace or renew it to bypass a stop. Begin with the [storage probe](PUPS-STORAGE.md). No model writes or mount changes are required.

From a verified prepared directory with `trials/`, after independent admission, the smallest CPU check is `./trials/pups-trial source . "$LEASE" trials/one.u32 1`. The inputs are little-endian uint32 token IDs. Each step reports the five highest-scoring IDs and scores. The first step includes the whole prompt. Later steps feed back the previous winner. The sum of prompt length and feedback positions cannot exceed 16,384. This is a fixed-input probe with up to 64 predictions, without chat serving or tokenization.

[Negative checks](../qualification/evidence/2026-12-21/loyal/native/negative.json) include a forced mid-run hot sensor, absent lease, corrupt input and oversized context. Loss of admission ends the run with status 40. Stop on any failure. A hard-mounted NFS read may outlast the deadline. The monitor cannot interrupt a blocked kernel read. Compute lanes independently check the last valid lease timestamp and withhold further results after expiry.
