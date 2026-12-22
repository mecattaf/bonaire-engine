# Pack of Pups v2 on Liverpool and Jaguar

An original CUH-1003A produced eight greedy predictions on Linux using the GPU. Every top-five token ID agreed in order with the reference across all eight outputs. The largest absolute deviation in the reported logits was 0.000121 rounded up. This short diagnostic used a 54-token coding prefix with seven timed feedback positions. It does not establish a sustained rate, long-context performance or service readiness.

## What runs where

[The session owner](../engines/loyal/bonaire/run.c) opens one Linux AMDGPU render device. The [existing graph](../engines/loyal/bonaire/graph.c) runs embeddings, conditional-memory projections, linear and full attention, routing, shared and selected experts, and the final vocabulary projection with seven pinned shader bundles. Each layer has a host boundary. Jaguar reads and verifies the selected records, manages residency and sparse attention indices, supplies Engram rows and selects the next token. No extra quantization is performed. Expert storage remains ternary. KV is FP16 and recurrent state is FP32.

The owner checks the device and memory ledger, validates the governor lease, calibrates GPU timestamps and probes GTT and VRAM checksums. The parallel loader verifies each page-padded physical piece against a [manifest](../engines/loyal/bonaire/upload_pins.h) generated only after verifying the original files. All 11 pieces then pass GPU checksum readback. An isolated timing pass measures distinct packed dispatches in the same address space. It uses synthetic expert inputs and real uploaded static matrices. The resulting estimates limit submissions and are local to the session. Model execution never consumes the calibration state. Timestamps on each retired submission measure command intervals. They omit host reads, preparation, inter-submit gaps and sampling.

## Attended diagnostic

Follow the [hardware and thermal checks](PUPS-ADMISSION.md) and review the actual boot map. The December 22 run was an explicitly requested diagnostic with an unresolved idle Ethernet interrupt load. Full platform qualification remains open. Use the existing continuous governor, valid temperature telemetry and fresh private receipts. Preserve the recovery path. Do not retry a thermal stop or release GPU resources while fences are outstanding.

Build the static flake output on compute. The installed binary is bin/pups-gpu and the kernel directory is share/bonaire. Use a verified prepared v2 tree containing source, bank, pages, emb and trials including MODEL.sha256. The trial consumes little-endian uint32 token IDs. It produces JSON lines and sends first-position route diagnostics to stderr. Keep both streams separate and save the exit code in status. With the paths below set to the installed files and current live lease, plan performs a query without submitting work.

```sh
~/.local/bin/runtime-test --allow-render /dev/dri/renderD128 -- "$BIN" plan
~/.local/bin/runtime-test --allow-render /dev/dri/renderD128 -- \
  "$BIN" trial "$PREPARED" "$KERNELS" "$LEASE" "$PREPARED/trials/one.u32" 1
```

Check the first result before using coding.u32 with eight outputs. The offline checker uses the pinned prompt and reference independently of the executable. It expects stdout, stderr and status in the run directory.

```sh
python3 -IB qualification/pups_check/gpu.py "$ONE" --prompt 1 --outputs 1
python3 -IB qualification/pups_check/gpu.py "$CODING" --prompt 54 --outputs 8
```

The optional repeat subcommand repeats the identical request once with cleared KV, recurrent, sparse-index and lexical state. It retains verified weights and cached records. Use --repeat when verifying the pair. Report warm repetitions separately from first requests. The allocation has a 16K context. Only short prompts have been exercised on this console.

## December 22 console results

[Selected hardware counters and trial digests](../qualification/evidence/2026-12-22/loyal/ps4-gpu.json) cover one original CUH-1003A on an existing Linux network root. The firmware exposed 17 active CUs. The test kept the fan target at 80 °C. The Jaguar side of each GPU trial used logical CPUs 2–7. The runner verified 2,382,045,184 bytes of static allocations. The first one-position test agreed on all 320 ordered route IDs and its top five. A libdrm notice concerned the missing marketing-name database. Admission checked numeric device identity.

The 54 inputs include the position that produces the first output. Seven more positions generate the remaining seven outputs. Setup ends at the ready record. Times below include waits during each measured phase. An initial run starts with empty application caches. The filesystem cache was uncontrolled.

| Trial | Setup | Prompt through first output | Next seven | Decode tokens/s | Sum of these phases |
|---|---:|---:|---:|---:|---:|
| Six-core CPU control | 26.45 s | 48.02 s | 10.11 s | 0.69 | 84.58 s |
| Initial GPU coding run, v5 | 33.29 s | 85.26 s | 7.70 s | 0.91 | 126.25 s |
| Revised GPU first request, v7 | 54.75 s | 79.94 s | 3.76 s | 1.86 | 138.45 s |
| Identical request in v7, including sequence reset | 0.088 s | 18.79 s | 5.65 s | 1.24 | 24.53 s |

The v7 changes combine a reusable fenced command buffer, fused reads and verification, and an expert placement policy. Each new expert enters host memory and a temporary GPU slot. Reuse can promote it to a persistent GPU slot. When full, replacement waits until the oldest candidate has gone untouched for 2,560 layer visits. Of 1,958 GPU slots, eight are temporary. The console admitted 2,048 host slots. The 3,023 distinct experts in this request fit across both tiers. The counters show zero GPU victim readbacks and zero new expert or Engram page fetches on repetition. All eight top fives and their printed logits were identical between v7 passes. The runner recomputed every token. It did not reuse a generated answer or KV history.

The seven v7 first-request steps averaged 537.5 ms each. The GPU intervals account for 73.3 ms, the expert bank for 348.0 ms and other work for about 116.3 ms. Bank time includes reading and authentication and can include pauses. Of 2,240 expert selections, 2,015 hit GPU memory, 121 hit host memory and 104 needed bank records. That is 88,471,552 logical bytes, compared with 327,680 bytes of Engram page reads. Physical network traffic requires separate accounting. At the observed GPU cost a 100 ms target leaves just 26.7 ms per step outside those GPU intervals.

### Why the repeat sometimes stalled

A previous start was refused at admission. A second attempt stopped before inference when the governor first requested level 1. The revised diagnostic pauses at level 1 and waits for level 0, with a 90-second limit per continuous hold. It refuses level 2 or above. The independent watcher keeps validating the lease, sensors and memory during the pause. The [native policy](../governor/README.md) at level 1 requests a 16-token prefill cap. Waiting for level 0 is an additional diagnostic precaution.

The v7 run peaked at 75 °C. Of 163 samples, 50 were level 1 under the rolling temperature rise rule. The earlier v5 run finished before that rule had accumulated ten minutes of history. Five middle steps of warm generation each took 151–161 ms. The two others took 1.37 and 3.50 s and aligned with level-1 intervals. There is no exact per-step timer for governor waits in v7. Use all seven steps for throughput. Timing, cache contents, governor history and software changes confound any attribution to one optimization. Shorter decode did not shorten the entire first request.

### Next comparisons

1. Measure elapsed time inside the runner's pause separately from GPU preparation, submissions, retirement and sparse reads. Retain wall time. Address the outstanding idle interrupt load before a sustained qualification.
2. Test distinct requests in one session and vary cache retention on longer routes. A very small host pool can evict new entries before their second use. Avoid extrapolating from the 2,048-slot trial to machines under memory pressure.
3. Compare verified local and network reads and measure network payload and verification time independently. No drive changes were made. Preserve the digest checks and the model's precision.
4. For recurring instructions, compare prompt batching against exact prefix reuse including recurrent state, indices, Engram history and KV. A plain KV snapshot cannot restore this model's full sequence state. Use separate accuracy checks on changed suffixes.

## Follow-up cache experiment, v8

**Lab-tested only.** The [measured v7 build](https://github.com/mecattaf/bonaire-engine/releases/tag/pups-gpu-linux-liverpool-preview-20261222) remains available. The next build adds per-position wall time with at least one participant blocked by the soft throttle. Concurrent waits count once. This can overlap bank time. Keep both numbers alongside total wall time. The admission rules and context allocation are unchanged.

For a multi-position trial or repeat, two optional trailing integers select the requested host pool (2048, 2304 or 2560) and retention in tokens (64, 96 or 128). Defaults remain 2048 and 64. Post-placement memory can reduce the active pool. Below 320 active host slots the engine uses direct GPU admission because the same layer cannot recur for another 39 layers. Review the actual slot count before comparing runs. Adding 256 host slots costs 207.7 MiB and can displace filesystem cache.

### Why test the longer prompt

The 164-token review trace includes seven subsequent feedback steps and visits 6,181 distinct experts. The implementation trace visits 5,989, with 5,201 in common. Independent C and Python replays counted the following events in the review task. Each cell gives expert file fills followed by GPU victim readbacks. These are counts from native Strix traces. Changing tasks in one session is simulated here. The runner's repeat mode still replays one identical request.

| Host slots | Retention | Fresh review | Review after implementation | Review after review |
|---:|---:|---:|---:|---:|
| 2,048 | 64 | 7,450 / 1,290 | 5,056 / 1,799 | 4,906 / 1,703 |
| 2,048 | 128 | 7,511 / 312 | 4,903 / 476 | 4,587 / 132 |
| 2,304 | 128 | 7,152 / 312 | 4,393 / 477 | 4,161 / 131 |
| 2,560 | 128 | 6,910 / 312 | 3,989 / 477 | 3,690 / 130 |

Replay order is position then layer. Sort the two integer indices before replaying a layer-major trace. Native review route SHA-256 is `54a220a2d1da059235e3603b78630f697133fdf9eead16f6da612ef8bae9d2b5`. Implementation is `8f707e501043322bb10835951f84c14c2c3214b34c7d33c3aac5cae9e2232f17`. The archived forward reference differs from native routes in seven of the review prompt's 6,560 expert sets. The first 40 ordered sets match. Treat these counts as hypotheses until actual PS4 counters and outputs are available.

### Run order after fresh admission

Use the short controls first. Compare 2048/64 and 2048/128 on the longer review before testing 2304/128. Keep separate receipts. Check the [input](../qualification/evidence/2026-12-21/loyal/review.json) as 164 little-endian uint32 IDs, SHA-256 `4adb378af2fa853b34f24d7f4ae2fa90a9d694249f0506daeb81c251feb460db`. The [reference continuation](../qualification/evidence/2026-12-22/loyal/review-reference.json) comes from native Strix inference. Example for one admitted run with separate stdout, stderr and status capture as above.

```sh
~/.local/bin/runtime-test --allow-render /dev/dri/renderD128 -- \
  taskset -c 2-7 "$BIN" repeat "$PREPARED" "$KERNELS" "$LEASE" "$REVIEW_INPUT" 8 2048 128
python3 -IB qualification/pups_check/gpu.py "$REVIEW_RUN" --prompt 164 --outputs 8 --repeat
```

Compare ordered top fives, numerical deviation, first-position routes, telemetry coverage, prompt, feedback, waits and cache traffic. The 164-token reference has only been checked offline. It provides no evidence of a console speedup or usable 16K context.

## V9 • use idle Jaguar lanes on small expert requests

**Lab evidence only.** [The original-console baseline](../qualification/evidence/2026-12-22/loyal/ps4-gpu.json) still stands. The revised runtime adds a session-local dispatch cache and an optional reader mode. Both preserve the graph, chosen experts, weight bytes, FP16 KV, FP32 state and the 16K allocation. The release includes a table of hashes and no weights.

### Where work serialized

During seven v7 feedback positions, 104 of 2,240 expert requests missed the application cache. The GPU had to wait for the routed weights at the affected layers. The four-lane [reader pool](../engines/loyal/readers.c) assigns one job per missing record. It only wakes helpers if it receives more than one job. The [native replay](../qualification/evidence/2026-12-22/loyal/batches.json) sorted the lab traces into position then layer order and reproduced the console's aggregate cache counters. Batch sizes below are reconstructed from those routes. V7 did not record individual missing expert IDs on hardware.

| Coding phase | One expert | Two | Three | Four |
|---|---:|---:|---:|---:|
| Prompt | 655 | 366 | 188 | 242 |
| Next seven positions | 71 | 15 | 1 | 0 |

That leaves 70% of possible reader slots empty in the feedback batches. This is a count of available jobs, independent of CPU utilization. A 95.36% hit rate still required 88,471,552 logical bytes. If every miss crossed a 1 Gbit/s link with no overlap, the payload alone would take 101.1 ms per token at ideal line rate. Filesystem cache hits can reduce wire traffic. The same seven positions took only 327,680 logical bytes of Engram reads. Count the two sources separately.

The opt-in path assigns four 212,672-byte pieces of a single record to four lanes, or eight pieces for a pair. Three or four records use the original whole-record path. The [generator](../engines/loyal/storage/quarter_pins.py) first authenticates the existing slot manifest and all 10,240 full records against that manifest. The program pins the resulting 1,310,720-byte table by SHA-256. At runtime each quarter is verified against its exact slot and offset, in place in unpublished staging. The owner drains every callback before publishing a batch. Failure clears the destination and poisons the handle. No extra reader pool or weight file is needed.

### Lab comparison

[Demand IDs](../qualification/evidence/2026-12-22/loyal/feedback.ids) and [raw timings](../qualification/evidence/2026-12-22/loyal/feedback.jsonl) cover the real v2 bank on Strix with four POSIX workers and local buffered reads. One pair warmed the files, followed by ABBA BAAB. Across four measured passes per option the median cumulative time in the 87 batches fell from 202.36 to 69.01 ms (2.93×). Every pass matched all 88,471,552 output bytes. The new path also avoids one intermediate copy on split batches. Aggregate read service time increased as more small reads were issued. This experiment measured neither PS4 NFS behavior nor end-to-end generation. A different backing store can change which path wins.

The [dispatch cache](../engines/loyal/bonaire/profile.c) uses 317,184 host bytes. Preflight and execution each visit 1,416 calls on a headed token. Previously both packed, resolved and digested each calibration identity. Both still check all bindings and packed bytes. With an exact match the new code reuses the already verified calibration entry and its bound. Any change falls back to the original lookup. On a mock graph after the first position, 2,761–2,791 of 2,832 lookups hit across the 12 tested later positions. This leaves 40 layer routing decisions, final retirement and the full output distribution intact.

### Reproduce and compare

Build with testing enabled on compute. With the verified v2 bank and the external replay executable, the following commands reproduce the table and exercise the real payload. Use a fresh output path. The [batch generator](../qualification/pups_check/bank_trace.py) also regenerates feedback.ids from the pinned native coding.routes.

```sh
python3 -IB engines/loyal/storage/quarter_pins.py "$PREPARED/bank" "$TABLE"
~/.local/bin/runtime-test -- "$REPLAY" "$PREPARED/bank" "$TABLE" \
  qualification/evidence/2026-12-22/loyal/feedback.ids
```

For separate attended trials after fresh admission, use the same v9 binary with `trial ... coding.u32 8 2048 64` and then with the table path as the final argument. Keep taskset, telemetry, network measurement and output review identical. Compare cold runs with the same cache policy. Do not select a winner from a zero-miss repeat. Preserve the controls and stop conditions above. The status checker requires the correct number of quarter jobs and verifies per-step time bounds. The two worker time counters sum concurrent operations, so they can exceed elapsed time. Keep end-to-end throughput inclusive of holds.

## Sequential PS4 reader comparison

The [December 22 receipts](../qualification/evidence/2026-12-22/loyal/ps4-reader.json) come from one original CUH-1003A on a single Linux boot with 17 active compute units. The same 54 input tokens produced one prediction during the prompt and seven feedback steps. Every rate below counts those seven steps only. The firmware fan target stayed at 80 °C. These are short attended measurements with an unresolved idle interrupt load.

The v9 trials changed only the reader option for the first pass. Whole records ran first. The second trial also repeated the request with fresh sequence state. Both began with empty application caches and used 2,048 host slots, 1,950 persistent GPU slots and eight temporary GPU slots. The filesystem cache was uncontrolled.

| v9 mode | Setup or reset | Prompt with first output | Seven more | Tokens/s | Expert bank | NFS data read during feedback |
|---|---:|---:|---:|---:|---:|---:|
| Whole | 32.95 s | 61.64 s | 3.751 s | 1.87 | 2.551 s | 69.37 MB |
| Split | 35.80 s | 46.94 s | 2.467 s | 2.84 | 1.245 s | 69.55 MB |
| Split repeat | 0.090 s | 7.39 s | 1.053 s | 6.65 | 0 s | 68 bytes |

The two first passes fetched 104 previously unseen experts across 87 batches. The reader used 404 quarter jobs for 71 singleton and 15 doubleton batches. The one triple stayed whole. Dividing the sum of worker read and verification times by bank wall time gives 1.20 active workers on average for whole records and 3.43 for split. This suggests parallel work explains much of the gain. No holds were recorded during feedback. Both runs matched all 320 first-position router IDs in order and the full ordered top five on eight outputs. Each repeat recomputed the entire model.

The NAS received output via a line-buffered SSH stream. A local observer on the PS4 read the fifth byte counter from the root NFS entry in /proc/self/mountstats on every output line. Differences between observations following positions 53 and 60 measure mount-wide server read payload, including background activity. They omit protocol overhead. Those byte counts differ from the 88,471,552 logical bytes of expert records plus 327,680 bytes of Engram pages requested by the program in each first pass.

The native coding trace contains 2,919 unique experts during the prompt. Seven feedback steps used 1,029 distinct experts and 104 had never occurred in that prompt. A demand cache of any size starts with those first touches. [Cross-request replay](PUPS-PLACEMENT.md) found that preserving entries between two different requested jobs helped prompt reads. Preloading a full cache at cold startup increased total reads in all four comparisons.

## V11 • paired projections, direct staging and local governor files

**The first request slowed to 2.52 tokens/s. The exact repeat rose to 9.68 tokens/s.** The [same receipt](../qualification/evidence/2026-12-22/loyal/ps4-reader.json) records the first prediction as paired_one and the pair as paired. All 320 ordered routes at position zero and the ordered top five for every output matched. Maximum absolute error on reported logits was 0.000121 rounded up. First and repeated top-five logits matched at print precision. This is a joint comparison with uncontrolled filesystem cache state. Individual causal gains cannot be assigned to these changes.

* Following the [Garlic comparison](PUPS-GARLIC-KERNELS.md), combine 71 pairs of adjacent matrices into longer grids using the existing kernels. One headed position now has 1,345 dispatches. Calibration still measures each new packed signature. Retain all 41 waits in this short sequence.
* Reuse the ordered resource list on the [reserved buffer path](../device/README.md), retain both lease checks per submission and keep the independent governor. On the NFS-root test machine, use a fresh private directory in the existing local tmpfs under /run, outside /run/user, for the live lease and telemetry. Both wrapped processes must see the same directory. Check its filesystem on the device. Archive telemetry on the NAS when finished. Do not copy a lease or restart a governor to get around a hold.
* Authenticate directly in private staging or unused host slots. Write complete aligned cache lines to the GPU mappings on Jaguar. Preserve order and every scale. Keep five scores locally while checking each vocabulary logit for finiteness. Lower IDs still win ties.

| V11 split | Setup or reset | Prompt with first output | Seven more | Tokens/s | Server read payload during feedback |
|---|---:|---:|---:|---:|---:|
| First | 28.14 s | 59.28 s | 2.781 s | 2.52 | 57.11 MB |
| Repeat | 0.095 s | 4.95 s | 0.723 s | 9.68 | 0 bytes |

Seven steps took 397.33 ms each on average first and 103.35 ms on repeat. Bank time increased from 1.245 seconds in v9 split to 1.977 in v11 split despite lower payload. Summed worker read time rose from 2.274 to 4.565 seconds. There were no feedback holds. The full input stage, including file embedding, Engram gathering, RoPE and publication, averaged 9.47 ms first and 0.060 ms on repeat. Eliminating that entire measured input stage with all else fixed gives 2.58 tokens/s on the first pass. The GPU still computes the gated Engram contribution.

The repeated seven steps spent 50.06 ms total in host routing, 36.86 ms in preflight, 8.10 ms selecting outputs and 585.47 ms in boundary submission and retirement. That last number includes roughly 509.41 ms in GPU intervals and 17.54 ms in 574 reads of the local lease. Do not add these nested numbers together. The 1,950 permanent GPU entries served 2,015 of 2,240 requests, and all 225 remaining selections required local host copies. There was no reuse of prior text, KV or recurrent state. This favorable case says little about an unfamiliar continuation.

The program still operates from an NFS root. A repeat with zero new server read payload during feedback does not demonstrate autonomous operation. The console verified its GPU work locally. The Linux filesystem, expert bank and Engram files were hosted on the NAS. See [the disk map](PUPS-SATA.md).

## December 22 follow-up build v12

The GPU runner now queues one exact input while the current position executes.
During a known prompt the input includes the next embedding and the Engram
rows for that position. During generation the identity becomes available
only after sampling. A host worker can then overlap the read with planning.
It cannot know the next 40 routed expert selections. Unconsumed work is
drained on reset or shutdown. Counters and token history advance on acceptance.
A mismatched token, position or digest fails the sequence.

The emitter reuses validated argument bytes for the executor's own cost
estimator. A mid-call drain can invoke policy callbacks, so the emitter
resolves arguments again and rejects changed bindings there. Generic cost
profiles retain the original path.

The receipt checker reports prefetch service time and exposed input wait
separately. Work can overlap the previous position. Wait is already part
of input time. Neither time should be added to wall time.

Strix passed the static Jaguar build, both 37-test CTest runs, the real-data
mock sequence test and digest/short-read rejection, 13 GPU checker tests,
three batch tests and seven replay tests. No physical GPU execution was
measured with v12. The previous console numbers above belong to v11.
These changes do not make a network-mounted filesystem local.
