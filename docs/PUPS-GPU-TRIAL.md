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
