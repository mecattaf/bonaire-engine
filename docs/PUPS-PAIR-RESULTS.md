# Pack of Pups on the original PS4, 22 December 2026

**The PS4 ran the complete GPU graph. Ten tokens per second was a short repeat with every requested expert already in memory.** The same build delivered 3.09 on the first pass of that coding task and 0.77 on a review task. Use the actual workload and first-use rate for planning.

These are attended diagnostics on one CUH-1003A with Linux 6.15.4, the original Liverpool GPU and Jaguar CPU. The model revision, ternary experts, input table, tokenizer, FP16 KV and FP32 recurrent state were held fixed. The console still used the network filesystem for the model and root. The Ethernet interrupt issue was present. No internal disk was mounted for inference. These results cannot establish local hard drive performance or a production service. The [GPU trial protocol](PUPS-GPU-TRIAL.md), [implementation](PUPS-PAIR-GPU.md), [donor matrix](PUPS-GARLIC-TRANSFER.md) and [machine-readable results](../qualification/evidence/2026-12-22/loyal/ps4-paired.json) give the supporting detail.

## Explain the range before comparing revisions

Throughput below uses independently timestamped first and last output records. The last prompt step produces output one, leaving seven timed steps for eight outputs or 63 for 64. The table excludes initial model load, calibration and prompt time. Each process starts with an empty application cache. Operating system caches were uncontrolled. A replay stays in the same process. Each number is one observation with pauses included.

| Build and workload | Output count | Expert reads during feedback | Cooling hold, s | Tokens/s |
|---|---:|---:|---:|---:|
| v12 coding | 8 | 104 | 0 | 3.09 |
| v12 identical coding repeat, sequence reset | 8 | 0 | 0 | 10.03 |
| v12 longer coding | 64 | 1,461 | 0 | 2.34 |
| v12 review | 8 | 340 | 0 | 0.77 |
| v13 review, write-only GPU cache | 8 | 361 | 0 | 0.79 |
| v15 paired coding prompt | 8 | 104 | 1.40 | 1.90 |
| v15 deliberate wrong guess | 8 | 191 | 1.20 | 1.21 |
| v16 coding with checkpoint save | 8 | 104 | 0 | 3.11 |
| v16 identical suffix after restore | 8 | 0 | 1.30 | 3.48 |
| v17 coding, prompt lookup | 64 | 1,504 | 16.73 | 1.38 |
| v17 coding, no guesses | 64 | 1,462 | 18.34 | 1.37 |
| v17 coding, checkpoint saved | 64 | 1,462 | 15.93 | 1.46 |
| v17 same continuation after restore | 64 | 0 | 11.13 | 3.42 |
| v17 review, paired prompt and scalar feedback | 8 | 362 | 0 | 1.29 |

The short coding prompt contained 54 token IDs and the review prompt contained 164. They differ in content as well as length. On the v13 review the runner made 7,011 GPU submissions. Across the seven feedback positions it recorded 0.51 seconds of GPU execution intervals, 7.67 seconds of expert service and 8.84 seconds of elapsed time. The bank requested 307.1 MB of logical expert records versus 0.43 MB of Engram pages. Linux reported 244.5 MB read from the NFS server across the mount during this window. The different counters describe different layers. The file cache can satisfy reads and unrelated processes can use the mount. The device reads, admission and verification work are real even when weights stay unchanged.

The write-only policy removed 312 GPU weight readbacks over the whole review. During feedback it needed 21 additional expert fills, so the end-to-end gain was small. Each fill is 850,688 bytes. Achieving ten tokens per second at the v13 logical miss rate would require 439 MB/s of new records if every miss reached storage. Even the raw line rate of the 1 Gbit/s connection is only 125 MB/s. A local rotating disk would replace network traffic with seeks and transfers. Only a separate local test can establish its performance.

On the final review the PS4 reproduced every printed top-five ID and score from v12 and v13. The new build reduced GPU submissions from 7,011 to 3,690 and GPU prompt time from 10.77 to 9.86 seconds versus v13. Prompt time through the first output fell from 159.86 to 146.25 seconds including 28.46 seconds of cooling holds in the final run. All seven feedback steps used scalar decoding. GPU time stayed at 0.51 seconds, and expert service fell from 7.67 to 4.39 seconds even though the number of records rose from 361 to 362. The 1.29 tokens/s observation reflects that service-time difference. These trials cannot attribute it to a compute optimization or guarantee repeatability.

## What the two-position work changed

On v17 the calibrated projection timings suggest about 1.32× throughput for the 141 shared prompt projections and 1.48× for the vocabulary head. These ratios compare a pair probe against twice the corresponding scalar probe, using the larger of two GPU samples for each shape.

The paired prompt reused weights across two inputs and preserved both router decisions. The first 26 pairs in v15 required 2,080 GPU submissions. The larger command buffer in v16 reduced that to 1,066. Actual aggregate GPU intervals for the complete 54-token prompt fell from 3.537 seconds on v12 to 3.255 on v15 and 3.250 on v17 without drafts. The v15 prompt still took 66.81 seconds versus 49.65 seconds on v12. Expert service and thermal variation dominated. Halving submissions does not halve the work within them.

The v17 lookup run offered three successors. It rejected two and committed a real pair at position 76. That pair used 42 submissions and 130.77 ms of GPU time versus 82 and 145.35 ms for the corresponding two positions in the control. Both required 58 expert fills. The combined wall interval was 1.139 seconds versus 1.099 in the control. Across all 63 feedback outputs, guessing increased GPU time from 4.577 to 4.684 seconds and required 42 extra fills. The two runs differed by 1.60 seconds of cooling holds. Their 0.01 token/s gap does not establish a speedup. Prefer draft-free feedback for this workload.

All 64 ordered top-five lists and printed scores matched the previous scalar PS4 continuation in both arms. The largest score difference against the separate native reference was 0.090374, also present on the previous scalar GPU run. Only first-position router IDs were observed directly. Their order matched all 320 reference choices. Logging five scores cannot show equality of every logit.

## Prompt reuse and what it proves

The v16 trial saved a checkpoint after input 53 of 54. The memory transaction took 1.254 ms to save and 1.244 ms to restore. The next output took 114 ms from restore through the last prompt step according to the runner. Recomputing the final prompt position reproduced the entire first logit vector byte for byte. All eight top-five rankings and score bits survived the replay. The first seven feedback positions after restore missed no experts. This is an in-process checkpoint with the same model, same token IDs and same sampling policy. It avoids prefill work. Different continuations may immediately introduce expert misses.

The v17 64-output checkpoint trial kept 2,048 host expert slots. The cold run requested 1,462 expert records and 3.41 MB of Engram pages during feedback. Replaying from position 53 eliminated both kinds of reads across all 63 subsequent steps. The first result took 113 ms including restore in the runner. Every emitted ID and reported score matched. The GPU still required 5,467 uploads from the host pool, which held verified copies. The mount recorded 6.08 MB of server reads across the whole system. These aggregate counters cannot identify the files responsible.

From a ready runner, the first 64 IDs took 101.18 seconds including prefill. The identical 64-ID replay took 18.54 seconds including restore. Both the shared prefix and the already-loaded continuation weights contributed. Model initialization added 40.16 seconds before the first pass.

Elapsed feedback time fell from 43.26 to 18.43 seconds in that process. The replay spent 11.13 seconds paused and 4.58 seconds inside GPU intervals. The remaining unpaused work implies about 8.63 tokens/s during active periods, calculated as 63 divided by (18.43 − 11.13). **The observed rate was 3.42.** Pauses protect the console and are part of the service time. Keep that distinction when comparing the short 10.03 repeat.

This suggests a useful application for repeated requests with the same long setup. Reuse an exact, validated prefix for prompt cost savings. Expect the cost of the new suffix to depend on its own expert routes. A replay of the same answer cannot establish how much of a genuinely new answer will stay resident. The current build is a diagnostic for that mechanism.

## Measurement boundaries

The new runner has no CPU inference fallback. On the physical machine the process held AMDGPU render descriptors, GPU engine activity advanced and the end-of-pipe timestamps advanced at retired boundaries. The GPU clock was calibrated per run around 100 MHz. A GPU interval covers more than just shader instructions. Host counters include active work and waiting. CPU and GPU intervals should not be added as if they were disjoint.

An early paired trial stopped during calibration after 2,967 accepted keys. Its failed probe omitted detailed timings, so the precise cause is unknown. A later control recorded 1.30 seconds of pre-submit governor sleep on one dispatch with a 3.736 ms maximum adjusted wall time. The previous timing method included that sleep and would have refused this dispatch. The revised method retains the 500 ms stream ceiling and measures the full GPU interval. The final version captures active cooling intervals across worker and group boundaries. Independent timestamps around each output also capture inter-group gaps.

Given the long-running monitor, a sustained positive temperature slope can trigger level one even below the absolute limit. The trial runner waits at that level. Sensor coverage, lease validity, the original fan setting, the hard-stop policy and single-job execution remained enforced. Across 3,006 readings during this wave the peak was 75.75 °C. Only levels zero and one occurred before shutdown of the monitor. There were no new GPU faults or reset notifications. Results do not qualify unattended service, changed cooling settings, new hardware or the nominal 16,384-token capacity.

The optional build was checked separately using the Nix static package and the CMake test configuration. The physical binaries were staged static musl builds. Their digests in the receipt identify what ran. The Nix output binaries are separate build artifacts. The [reviewer](../qualification/pups_check/paired.py) verifies the emitted protocol against independent shape traces and references. It does not authenticate logs, reconstruct unobserved expert identities or establish console admission.
