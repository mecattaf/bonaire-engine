# Review one saved Pack of Pups preview receipt

Use this offline checker **after** an individually attended trial of the
[December 21 Jaguar preview](https://github.com/mecattaf/bonaire-engine/releases/tag/pups-linux-jaguar-preview-20261221).
It never runs a trial or connects to a console. An exit of zero means that
one saved output agrees with the expected format and numbers. It does not
verify the operator, console, firmware, boot history, model contents, lease,
thermal admission, hardware safety or readiness for another stage.

## Bounded idle record

After the [H1 observations](../run-cards/original-2013-headless.md#h1-sensor-and-physical-fan-observations)
and complete exit of the bounded governor, keep its original files intact.
Copy the final revoked lease as `lease`, the unmodified CSV as `telemetry.csv`
and the governor's `status`, `stderr` and `boot_id` as described below
into a separate private receipt directory. Run on a trusted offline copy.

```sh
python3 -B qualification/pups_check/idle.py "${IDLE_RECEIPT:?}"
```

This checks the recorded status, exact field layout, 301 samples, spacing,
span, observed 80 °C target, initial cooldown below 72 °C, both sensors below
82 °C, level zero, and a final level-four revocation on the recorded boot.
It reports the longest gap, last 60 intervals, sensor offset, change,
constant channels and minimum available memory. **Review them by eye.**
Long gaps, unexplained readings, ongoing rise, loss of management or airflow
and new faults require investigation even with a zero exit. Keep the inlet
and physical observations with the raw trace. The checker cannot establish
sensor refresh, lease authenticity, continuous coverage or thermal admission.
Never reuse the H1 lease for H2.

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
