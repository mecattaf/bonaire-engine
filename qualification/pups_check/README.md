# Review one saved Pack of Pups preview receipt

Use these offline checks **after** an individually attended trial. Begin
with the [December 21 Jaguar preview](https://github.com/mecattaf/bonaire-engine/releases/tag/pups-linux-jaguar-preview-20261221).
The [layer](#the-separate-seven-chunk-comparison) and [grouped](#optional-grouped-comparison)
comparisons each need their own review and extracted preview.
The checkers never run a trial or connect to a console. An exit of zero means that
one saved output agrees with the expected format and numbers. It does not
verify the operator, console, firmware, boot history, model contents, lease,
thermal admission, hardware safety or readiness for another stage.

**Prepare the files before running anything.** Use the [current installation paths](../../docs/PUPS-ADMISSION.md#three-differences-from-the-usb-instructions).
Arrange a separate current-boot kernel log view and preserve the log around
every stage, including idle observation. [C7 reads](../../governor/governor.c#L156-L227)
leave `gpu_reset` false. Check for amdgpu timeouts and resets, OOM and
I/O faults independently. Stop on new faults, lost management, missing
log coverage or abnormal physical behavior. For an attended preview
stage plan the [observer and console stamps](#verify-the-recorded-time-window)
before starting it. The original `check.py` allows review of older partial
receipts without those stamps. Require `--require-coverage` for attended
measurements with `check.py`. The separate `layer.py` always requires coverage.

## Idle network counters at H0

Use the [saved H0 window](../../docs/PUPS-SKY2.md#review-a-saved-h0-idle-window) to inspect Ethernet interrupts, traffic and per-CPU work together. Keep the network observer separate from trial stamps and the H1 governor below. Neither analysis grants admission.

## Bounded idle record

For the [H1 observations](../run-cards/original-2013-headless.md#h1-sensor-and-physical-fan-observations)
save the verified host's `boot_id`, raw governor `stderr` and exit `status`
as described below. After the bounded governor exits completely, preserve
the final revoked lease as `lease` and the unmodified CSV as `telemetry.csv`.
Keep the originals intact. These five files make one private idle receipt.
Run on a trusted offline copy.

```sh
python3 -B qualification/pups_check/idle.py "${IDLE_RECEIPT:?}"
```

This checks status, layout, 301 samples at least a second apart spanning
at least 300 seconds, the 80 °C target, level zero and a final level-four
revocation on the recorded boot. The initial cooldown below 72 °C and the
strict 0–82 °C sample bounds are **extra Pups checks**. C7 itself can
remain at level zero briefly above the preview's temperature limit.

For these finite readings the checker also replays the [C7 rules](../../governor/governor.c#L86-L121)
that can leave level zero. It takes the hotter sensor at each sample,
including when the hotter channel changes. A run at or above 77 °C for
60 seconds triggers level one. A reading below 77 °C resets that timer.
Once 600 seconds have elapsed, an increase strictly over 1 °C/min also
triggers level one. C7 compares with the latest sample at least 60 seconds
old, dividing by actual elapsed time. The ordinary H1 window ends before
this rule becomes active. A delayed window can reach it.

The [CSV timestamp](../../governor/main.c#L124-L143) follows sensor collection
and the policy step. A replay disagreement stops the check for review.
Timing near a threshold can differ from C7's internal sample clock.
Even an agreeing replay cannot establish what happened between readings.

**Review gaps and the last lease separately.** The report gives the longest
interval and its preceding sample number (starting at 1), time beyond
the nominal 300 seconds, longest warm span, and the time from the final
CSV stamp to the revocation stamp. The two preview consumers
([storage](../../engines/loyal/storage/trial.c#L25-L42) and
[CPU](../../engines/loyal/pups/runtime.h#L52-L83)) reject leases older than
five seconds. The checker flags sample gaps and revocation lag strictly
over that age for comparison only. H1 has no such consumer or native
upper limit. Shorter gaps do not establish continuous coverage either.
Inspect interruptions, delayed revocation or unrelated same-boot files
against the original log and operator timeline. Never reuse H1's lease for H2.

Review sensor disagreement, constant channels, trends, minimum available
memory and physical observations including inlet, fan and exhaust even
on exit zero. The historical field `last_minute_change_c` measures the last
60 intervals. Read `last_60_intervals_ns` for their actual duration.
Unexplained readings, ongoing rise, loss of airflow or missing evidence
block further work. The checker cannot establish sensor refresh, lease
authenticity or thermal admission.

The [five-minute rehearsal](../evidence/2026-12-21/loyal/idle/README.md)
used fixed synthetic readings on Strix.

## Inputs

Use a fresh private directory for each run. Keep the trial's own output
separate from other sessions and preserve its original process status.
Do not pipe the trial through a filter or use a pipeline's final status as
the trial status. A refused trial may already have emitted valid JSON.

| File | Expected contents |
|---|---|
| `status` | Actual exit code in decimal on one line, including a final LF. Preserve a lost connection as a failure. |
| `stdout.jsonl` | Raw stdout, one complete JSON object per line with a final LF. |
| `stderr` | Raw stderr. A passing receipt has no diagnostics. |
| `boot_id` | Private Linux boot UUID from the verified trial session, lower case on one line with LF. |
| `observer.*` | Optional [observer files](../../docs/PUPS-PROBE.md) from the same run. If any are present, require all four files named below. |

Keep the full command, binary and model verification, start and stop times,
device identity, governor telemetry, independent operator observations and
fault review alongside the raw files. Follow the [admission procedure](../../docs/PUPS-ADMISSION.md).
These records still need human review. Keep raw receipts private.

From a trusted checkout on the NAS, select the single saved stage, set
`RESULT` to that directory and `TRIALS` to the exact preview's `trials`
directory. The example checks saved pages data only.

```sh
python3 -B qualification/pups_check/check.py pages "${RESULT:?}" --trials "${TRIALS:?}"
```

The checker pins both [release manifests](../evidence/2026-12-21/loyal/native/SHA256SUMS)
and rehashes the six small files including both binaries. It checks the
[model manifest](../evidence/2026-12-21/loyal/native/MODEL.sha256) itself.
The model files are outside the drop and are **not** read. Confirm actual
file provenance independently. Stored inputs can never prove what process
originally produced a transcript. Storage stdout includes a trace digest.
Model stdout omits the prompt digest, so retain the original argv and the
verified prompt digest from the run.

## Profiles

| Stage | Preview input | Exact comparison |
|---|---|---|
| `pages` | `implement.pages` | 96 requests, 768 verified records, 3,145,728 bytes |
| `bank` | `implement.bank` | 765 requests, 1,340 verified records, 1,139,921,920 bytes |
| `one` | `one.u32`, one prediction | 1 position, 320 distinct experts, 65,536 Engram bytes, top IDs 4211, 1822, 6093, 11290, 696 |
| `coding` | `coding.u32`, one prediction | 54 positions, 2,919 distinct experts, 1,867,776 Engram bytes, top IDs 292, 318, 65, 220, 2153 |

[Storage](../evidence/2026-12-21/loyal/storage/workload.json) requires
`posix random 1 nfs-root`. At depth one, the output field `batches`
counts individual reader submissions. `requests` counts grouped trace
entries. The distinction matters for both fixtures. NFS counters can
legitimately be zero on a warm read. They need not equal logical bytes.

[Model output](../evidence/2026-12-21/loyal/native/final-local.jsonl)
uses the default 64-token chunk, policy 2, depth 4 and no additional
options. Compare the five printed logits and token IDs exactly to the
Strix references. This is a conservative discrepancy check. Investigate
any difference before drawing conclusions about numerical quality.
The first-position fixture comes from the same preview's Strix single-ID
trial. Both references used synthetic telemetry. Lab headers, unknown keys,
additional predictions, nonfinite data and unexpected profiles fail.

## Optional observer

The [observer capture](../../docs/PUPS-PROBE.md) saves `observer.jsonl`,
`observer.status`, `observer.stderr` and `observer.sha256`. The expected
interface is eth0 with 30 intervals by default. Add `--intervals N` to
require an observer, including when N is 30. Specify the original interval
count before reviewing the file. The checker verifies the observer script
digest, baseline, interval sequence, common boot, negotiated read size for
storage, CPU and mount continuity, swapout, OOM kills and NFS read errors
or timeouts. Its check for a common boot uses the operator-saved boot ID.

### Verify the recorded time window

For the attended run require both console stamps. A trace from the same
boot can cover another workload. Wait until the observer has finished
its baseline, then record the start immediately before the single admitted
trial. Record the end immediately after saving its exit code. Keep the
observer running for at least one complete sample after that. Use the same
verified Linux target and its monotonic clock for all three records.

The following command prints one JSON record only. On the console, set
`STAGE` to the chosen stage. Use the verified H2 interpreter path. Preserve
the first stdout as `begin.jsonl` and the second as `end.jsonl` in the
same private receipt, with any command or SSH errors kept separate.

```sh
/home/tom/.local/bin/runtime-test -- /nix/store/rgnappqqc5vbq60gza5fflyk84sylwl6-python3-3.14.6/bin/python3 -I -B -S -c '
import json,sys,time
from pathlib import Path
boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
print(json.dumps(dict(stage=sys.argv[1],boot_id=boot,monotonic_ns=time.monotonic_ns())))
' "${STAGE:?}"
```

In the trusted offline checkout use the actual planned interval count.

```sh
python3 -B qualification/pups_check/check.py "${STAGE:?}" "${RESULT:?}" \
  --trials "${TRIALS:?}" --intervals "${INTERVALS:?}" --require-coverage
```

The checker matches boot and stage, checks the elapsed time against the
reported work, and requires the complete trial window between the end of
baseline collection and the **start** of final collection. Either stamp
alone fails. Older records with neither stamp still require manual review
and cannot pass the coverage option. A match cannot establish who recorded
the stamps, continuous thermal safety or exclusive use of the host. Mount IDs
are local to each runtime namespace. Network counts include other root
traffic. Always review idle interrupt storms and the independent thermal log.

The checker preserves nonzero trial exit codes, including 40. An invalid
receipt or failed observer also exits nonzero. Stop after any failure.
Never retry to replace evidence or treat a matching receipt as permission
to continue.

[Regression tests](../../tests/test_loyal_receipts.py) use simulated
successes plus [archived model](../evidence/2026-12-21/loyal/native/negative.json)
and [storage rejections](../evidence/2026-12-21/loyal/storage/checks.json).
No passing PS4 output has been claimed.

## The separate seven-chunk comparison

Read the [layer study](../../docs/PUPS-LAYER-PREFILL.md) before considering
the second drop. Keep the two [original](https://github.com/mecattaf/bonaire-engine/releases/tag/pups-linux-jaguar-preview-20261221)
and [layer](https://github.com/mecattaf/bonaire-engine/releases/tag/pups-layer-linux-jaguar-preview-20261222)
extractions distinct. The first includes a `trials` directory. The second
has its own manifest alongside `pups-layer-trial`. Neither includes model
weights. Verify the signed source, both archive hashes and each extracted
manifest. Separately verify `MODEL.sha256` against the prepared model root
on trusted storage before measurement. Record any cache warming it causes.
The input digests for `one` and `coding` agree across releases.

Use the original checker for the first four stages. Each subsequent
measurement needs a separate review, new directory, verified governor and
observer, both stamps and **one prediction**. A failed gate ends the test.
The table specifies how to label existing evidence. No command in this
section starts a workload.

| Stamps use STAGE | Recorded executable | Input | Offline checker |
|---|---|---|---|
| `one` or `coding` | December 21 `pups-trial` | Original | `check.py` with coverage required |
| `layer-one` or `layer-coding` | December 22 `pups-layer-trial` | Candidate | `layer.py one` or `layer.py coding` |
| `layer-443` | December 22 `pups-layer-trial` | Candidate `443.u32` | `layer.py 443` |
| `control-443` | December 21 `pups-trial` | Same candidate `443.u32` | `layer.py 443` plus `--control-trials` |

The last row is a proposed additional comparison after separate review.
The early one-chunk fixtures cannot demonstrate scheduling gains.
Use `CANDIDATE` for the separate directory containing `pups-layer-trial`
and `TRIALS` for the original directory containing `pups-trial`. In the
example choose one saved stage. Use that stage's original RESULT and
INTERVALS. Do not mix folders.

```sh
# For layer-443 only
python3 -B qualification/pups_check/layer.py 443 "${RESULT:?}" \
  --trials "${CANDIDATE:?}" --intervals "${INTERVALS:?}"
```

```sh
# For control-443 only
python3 -B qualification/pups_check/layer.py 443 "${RESULT:?}" \
  --trials "${CANDIDATE:?}" --control-trials "${TRIALS:?}" --intervals "${INTERVALS:?}"
```

The candidate must have 18,224 hits in 25,913 grouped requests. The ordinary
count depends on the startup slot count. The [replay](../evidence/2026-12-21/loyal/layer/baseline443.json)
covers 256 through 4,096 slots. Four [native cross-checks](../evidence/2026-12-21/loyal/layer/control443.json)
cover sampled capacities with inference. A separate [metadata comparison](../evidence/2026-12-21/loyal/layer/metadata443.json)
matched all 3,841 counts using the original C++ policy and a fixed trace.
Investigate any mismatch. A matching first prediction does not establish a completed call.
Never execute the output. A successful control reports `control_replay_match`
and keeps `layer_preview_match` false.

`system_window` reports system activity in complete sampling intervals
that enclose the trial. It excludes the cumulative baseline, ends at the
first collection that began at or after the end stamp, and reports the
time outside the trial on both sides. A collection itself takes time.
All traffic on the observed root contributes. Server read bytes, RX bytes,
expert requests, process RSS and sampled system MemAvailable are different
quantities. Preserve unrelated traffic, cache conditions, start temperatures
and time since boot with each result. A comparison is confounded if only
one arm got a warm cache or the available memory differed. Never clear
system caches or restart an interrupted test to produce a cleaner result.

## Optional grouped comparison

Only consider the [fixed group preview](../evidence/2026-12-21/loyal/morning/drop/README.md)
after reviewing H0–H2, the original storage and CPU stages and a matching
layer-only comparison. Preserve the same admission, lease, thermal and
kernel-log checks. Stop on any refusal or gap in observation. Each stage
requires separate approval, a fresh receipt, an observer window covering
both stamps and **one prediction**. Review `one` first, then `coding`. The
seven-chunk `443` comparison comes separately.

Use a third extraction with its own verified archive hash. Check the
[manifest](../evidence/2026-12-21/loyal/morning/drop/SHA256SUMS) and
separately check the model root against `MODEL.sha256`. Set `GROUP_TRIALS`
to the directory containing `pups-group-trial`. Both console stamps must
name the same stage. Supply only the input key to the offline checker.

| Both stamps | Input key | Group width in chunks | Reserve before slots |
|---|---|---:|---:|
| `group-one` | `one` | 1 | 3,466 MiB |
| `group-coding` | `coding` | 1 | 3,466 MiB |
| `group-443` | `443` | 7 | 3,550 MiB |

```sh
python3 -B qualification/pups_check/layer.py "${INPUT:?}" "${RESULT:?}" \
  --group --trials "${GROUP_TRIALS:?}" --intervals "${INTERVALS:?}"
```

`--group` selects the exact grouped manifest, scope and counters. It cannot
be combined with `--control-trials`. A successful grouped comparison sets
`group_preview_match` true and both older match flags false.
`derived_group_width` and `derived_reserve_bytes` describe the fixed
policy for this input. Neither measures available RAM nor proves admission.

At 443 positions the grouped preview combines repeated work before cache
lookup. Expect 7,689 requests with zero counted hits. The layer preview
instead reports 25,913 requests and 18,224 hits. Both predict the same
top five and read 6,540,940,032 logical expert bytes. A match on bytes
alone could accept the wrong schedule. Check provenance independently.
The private telemetry test link can emit the same scope as the guarded
binary. Keep the executable identity, actual invocation and sensor
evidence with the result. Never execute a predicted action.

## Paired and write-only GPU trials

The new checker is separate from the CPU protocols above. See the [build and mode guide](../../docs/PUPS-PAIR-GPU.md) and [measured limits](../../docs/PUPS-PAIR-RESULTS.md). Use `gpu.py --write128` to require write-only weight traffic for a scalar trial. The presence of the marker always triggers its extra memory and transfer checks. Use `paired.py` for either grouped build, including the initial single-position check. Pass the matching independent geometry fixture and explicitly select the actual mode. Example for the long paired comparison, using the same read-only fixtures for both arms

```sh
python3 -IB qualification/pups_check/paired.py "$CONTROL" --prompt 54 --outputs 64 \
  --mode batch --build tentative --trace "$TRACE" --coding64 "$REFERENCE"
python3 -IB qualification/pups_check/paired.py "$CANDIDATE" --prompt 54 --outputs 64 \
  --mode lookup --build tentative --trace "$TRACE" --coding64 "$REFERENCE"
```

Include the independent output arrival clock from the observer, with all rejected work charged. A positive checker result verifies the fields, first routes and predicted IDs against the pinned controls. Inspect score differences, thermal coverage, kernel deltas and boot identity separately. Keep every failure and avoid pooling short repeats with first-use continuations.
